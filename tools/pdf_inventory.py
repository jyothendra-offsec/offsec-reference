#!/usr/bin/env python3
"""Inventory of the source PDFs and their traceability to the site.

Two commands:

    python tools/pdf_inventory.py extract SOURCE_ID PDF_PATH
        Reads a tagged PDF (needs pdfplumber, see requirements-dev.txt) and
        writes sources/SOURCE_ID.json: every heading with its number, level,
        title and page range, plus per-section counts of code blocks, tables,
        figures and links, the command names used in code blocks, tool
        mentions, and flags for lab data (IP addresses, hashes, flags).
        The manifest holds no body text.

    python tools/pdf_inventory.py report [--check]
        Builds docs/PDF-INVENTORY.md from sources/*.json and
        sources/traceability.json (standard library only). With --check it
        exits 1 when the committed file is out of date.

The PDFs themselves are not committed (see docs/PDF-INVENTORY.md for why);
keep local copies under sources/pdf/, which .gitignore excludes.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = os.path.join(ROOT, "sources")
TOOLS_FILE = os.path.join(ROOT, "content", "_tools.json")
REPORT = os.path.join(ROOT, "docs", "PDF-INVENTORY.md")

HEADINGS = {f"H{i}": i for i in range(1, 7)}
NUMBER = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+(.*)$")
NUMBER_ONLY = re.compile(r"^(\d+(?:\.\d+)*)\.?$")
PROMPT = re.compile(r"^(?:\S+@\S+:\S*[$#]|[$#>]|PS [^>]*>|PS>|C:\\[^>]*>|meterpreter >|msf\d? [^>]*>|SQL[^>]*>|mysql>|\*Evil-WinRM\*[^>]*>)\s*")
IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
HASH32 = re.compile(r"\b[0-9a-fA-F]{32}\b")
FLAG_FILE = re.compile(r"\b(?:proof|local)\.txt\b", re.I)

# Headings that are visible on the page but missing from the PDF's structure
# tree, found by comparing numbered heading lines with the tagged headings
# (see docs/PDF-INVENTORY.md). Each is placed before the first block, on or
# after `page`, whose text starts with `before`. "inferred" marks a boundary
# chosen from the content because the source printed the heading out of place.
CORRECTIONS = {
    "oscp-notes": [
        {"number": "19.2.3", "title": "Site Navigation and Source code Inspection", "page": 297,
         "before": "Inspect Source Code for", "note": "heading text collapsed into the paragraph above on p297"},
        {"number": "19.2.4", "title": "User Enumeration and Credential Gathering", "page": 298,
         "before": "Enumerate:", "note": "heading text collapsed into the paragraph on p297; boundary inferred"},
        {"number": "19.2.5", "title": "CMS and Version Detection", "page": 298,
         "before": "Identify CMS or version", "note": "heading text collapsed into the paragraph on p297; boundary inferred"},
        {"number": "19.2.6", "title": "Technology-Specific Checks", "page": 299,
         "before": "Drupal", "note": "heading text collapsed into the paragraph on p297; boundary inferred"},
        {"number": "19.2.7", "title": "Enumerate Upload Capabilities", "page": 302,
         "before": "Identify allowed file extensions", "note": "heading text collapsed into the paragraph on p297; boundary inferred"},
        {"number": "19.2.8", "title": "Application Logic and Security Analysis", "page": 302,
         "before": "Apply logical reasoning", "note": "heading text collapsed into the paragraph on p297; boundary inferred"},
        {"number": "19.2.9", "title": "Directory and File Enumeration", "page": 302,
         "before": "401 OR 403", "note": "heading text collapsed into the paragraph on p297; boundary inferred"},
        {"number": "19.2.10", "title": "Parameter Testing and SQL Injection", "page": 303,
         "before": "19.2.10", "note": "visible heading not tagged"},
        {"number": "19.2.11", "title": "Authentication and Login Forms", "page": 303,
         "before": "19.2.11", "note": "visible heading not tagged"},
        {"number": "19.3", "title": "Privilege Escalation", "page": 304,
         "before": "19.3 Privilege", "note": "visible heading not tagged"},
        {"number": "19.3.1", "title": "Linux", "page": 304, "before": "19.3.1 Linux", "note": "visible heading not tagged"},
        {"number": "19.3.1.1", "title": "Principles to Becoming Root", "page": 304,
         "before": "19.3.1.1", "note": "visible heading not tagged"},
        {"number": "19.3.1.2", "title": "General Enumeration", "page": 304,
         "before": "19.3.1.2", "note": "visible heading not tagged"},
        {"number": "19.3.1.3", "title": "Configurations Files", "page": 305,
         "before": "19.3.1.3", "note": "visible heading not tagged"},
    ],
}


# --------------------------------------------------------------------------
# extract
# --------------------------------------------------------------------------
def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _struct_roots(pdf):
    """The document's structure tree as plain dicts, read with pdfminer.

    pdfplumber's per-page ``page.structure_tree`` prunes an element to the page
    named by its /Pg entry, and its document-level tree drops the /Pg of a
    marked-content reference, so the rows of a table or the lines of a code
    block that continue on the next page were lost or misplaced (13.7 % of the
    glyphs of one source and 45.6 % of the other). This walk keeps every
    reference with the page it is on and keeps children in document order;
    a marked-content id becomes a ``{"type": "MCR"}`` leaf.
    """
    from pdfminer.pdftypes import PDFObjRef, resolve1
    from pdfminer.psparser import PSLiteral
    from pdfminer.utils import decode_text

    pages = {p.page_obj.pageid: i for i, p in enumerate(pdf.pages, start=1)}
    root = resolve1(pdf.doc.catalog.get("StructTreeRoot"))
    if not root:
        return []
    role_map = resolve1(root.get("RoleMap")) or {}

    def tag(obj):
        s = resolve1(obj.get("S"))
        n = s.name if isinstance(s, PSLiteral) else ""
        n = n.decode("latin-1") if isinstance(n, bytes) else n
        mapped = resolve1(role_map.get(n)) if n in role_map else None
        return mapped.name if isinstance(mapped, PSLiteral) else n

    def page_of(obj, inherited):
        pg = obj.get("Pg")
        return pages.get(pg.objid, inherited) if isinstance(pg, PDFObjRef) else inherited

    seen = set()

    def conv(ref, page):
        if isinstance(ref, PDFObjRef):
            if ref.objid in seen:
                return None
            seen.add(ref.objid)
        obj = resolve1(ref)
        if not isinstance(obj, dict):
            return None
        page = page_of(obj, page)
        alt = resolve1(obj.get("Alt"))
        node = {"type": tag(obj), "page": page, "alt_text": decode_text(alt) if isinstance(alt, bytes) else alt,
                "mcids": [], "children": []}
        kids = resolve1(obj.get("K")) if "K" in obj else []
        if not isinstance(kids, list):
            kids = [obj["K"]]
        for kid in kids:
            k = resolve1(kid)
            if isinstance(k, int):
                node["children"].append({"type": "MCR", "mcids": [(page, k)], "children": []})
            elif isinstance(k, dict) and "MCID" in k and "Stm" in k:
                continue  # marked content inside a form XObject, not the page's content stream
            elif isinstance(k, dict) and "MCID" in k:
                node["children"].append({"type": "MCR", "mcids": [(page_of(k, page), resolve1(k["MCID"]))],
                                         "children": []})
            elif isinstance(k, dict) and "Obj" in k:
                continue  # object reference (annotation or XObject): no text
            else:
                child = conv(kid, page)
                if child is not None:
                    node["children"].append(child)
        return node

    kids = resolve1(root.get("K"))
    if not isinstance(kids, list):
        kids = [root["K"]]
    return [n for n in (conv(k, None) for k in kids) if n is not None]


def _mcids(el):
    out = list(el.get("mcids") or [])
    for ch in el.get("children") or []:
        out.extend(_mcids(ch))
    return out


def _chars(el, by):
    return [c for m in _mcids(el) for c in by.get(m, [])]


def _join(chars, keep_lines=False):
    parts, prev = [], None
    for c in chars:
        if prev is not None:
            if c["page_number"] != prev["page_number"] or abs(c["top"] - prev["top"]) > max(prev["height"], c["height"]) * 0.6:
                parts.append("\n" if keep_lines else " ")
            elif c["x0"] - prev["x1"] > c["size"] * 0.25 and parts and not parts[-1].endswith(" "):
                parts.append(" ")
        parts.append(c["text"])
        prev = c
    text = "".join(parts)
    return "\n".join(l.rstrip() for l in text.split("\n")) if keep_lines else " ".join(text.split())


def _is_footer(c):
    return c["fontname"].endswith("LiberationSans") and c["top"] > 740


def _doc_blocks(pdf):
    """Reading-order blocks of the whole document from its structure tree.

    A block that runs across a page break keeps all its glyphs; its position
    (page, top) is where it starts. Returns (blocks, unclaimed) where
    ``unclaimed`` counts glyphs that carry a marked-content id no structure
    element refers to; they are recovered by position like untagged glyphs.
    """
    by = collections.defaultdict(list)
    images = {}
    untagged = collections.defaultdict(list)
    for no, page in enumerate(pdf.pages, start=1):
        for c in page.chars:
            if c.get("mcid") is not None:
                by[(no, c["mcid"])].append(c)
            elif not _is_footer(c):
                untagged[no].append(c)
        for im in page.images:
            if im.get("mcid") is not None:
                images.setdefault((no, im["mcid"]), im["top"])
    out, claimed = [], set()

    def add(kind, el, nested=False, **extra):
        keys = [m for m in _mcids(el) if m not in claimed]
        chars = [] if nested else [c for m in keys for c in by.get(m, [])]
        if not nested:
            claimed.update(keys)
        if chars:
            first = chars[0]["page_number"]
            top = min(c["top"] for c in chars if c["page_number"] == first)
        else:  # an image-only figure: place it by its image
            refs = [m for m in _mcids(el) if m[0] is not None]
            first = refs[0][0] if refs else el.get("page")
            top = min((images[m] for m in refs if m in images and m[0] == first), default=None)
        out.append({"page": first, "type": kind, "top": top, "chars": chars, **extra})

    def figures_in(el):
        for ch in el.get("children") or []:
            if ch.get("type") == "Figure":
                yield ch
            else:
                yield from figures_in(ch)

    def walk(el):
        t = el.get("type")
        if t in HEADINGS:
            add("H", el, level=HEADINGS[t])
        elif t in ("P", "L"):
            add("P" if t == "P" else "L", el)
            for fig in figures_in(el):
                add("FIGURE", fig, nested=True)
        elif t == "Code":
            add("CODE", el)
        elif t == "Table":
            rows = []

            def rows_of(node):
                for ch in node.get("children") or []:
                    if ch.get("type") == "TR":
                        rows.append([_join(_chars(cell, by)) for cell in ch.get("children") or []
                                     if cell.get("type") in ("TH", "TD")])
                    else:
                        rows_of(ch)
            rows_of(el)
            add("TABLE", el, rows=rows)
        elif t == "Figure":
            add("FIGURE", el)
        else:
            for ch in el.get("children") or []:
                walk(ch)

    for el in _struct_roots(pdf):
        walk(el)
    out = [b for b in out if b["page"] is not None]
    unclaimed = 0
    for key, chars in by.items():
        if key not in claimed:
            unclaimed += len(chars)
            untagged[key[0]].extend(c for c in chars if not _is_footer(c))
    # Glyphs without a (claimed) marked-content id: keep them as text runs so
    # headings and paragraph tails are not lost.
    for no in sorted(untagged):
        runs = collections.OrderedDict()
        for c in sorted(untagged[no], key=lambda c: (round(c["top"]), c["x0"])):
            runs.setdefault(round(c["top"]), []).append(c)
        for top, chars in runs.items():
            out.append({"page": no, "type": "ORPHAN", "top": top, "chars": chars})
    return out, unclaimed


def _split_at(blocks, page_no, y):
    """Split text blocks that run across height y of page_no, so a heading can go between."""
    out = []

    def before(c):
        return c["page_number"] < page_no or (c["page_number"] == page_no and c["top"] < y - 1)

    for b in blocks:
        chars = b["chars"]
        above = [c for c in chars if before(c)]
        below = [c for c in chars if not before(c)]
        if b["type"] in ("P", "L", "ORPHAN") and above and below:
            out.append({**b, "chars": above})
            out.append({**b, "chars": below, "page": below[0]["page_number"],
                        "top": min(c["top"] for c in below if c["page_number"] == below[0]["page_number"])})
        else:
            out.append(b)
    return out


def _heading_text(block, orphans):
    chars = block["chars"]
    if chars:
        biggest = max(c["size"] for c in chars)
        chars = [c for c in chars if c["size"] >= biggest - 0.5]  # drop link lists nested in a heading
    text = _join(chars)
    if NUMBER_ONLY.match(text) and block["top"] is not None:
        for o in orphans:
            if o["page"] == block["page"] and abs(o["top"] - block["top"]) <= 3:
                text = text + " " + _join(o["chars"])
                o["used"] = True
    return text


def _clean_title(text):
    # Drop emoji and pictographs; keep letters, digits and punctuation.
    text = "".join(ch for ch in text if not (0x2190 <= ord(ch) <= 0x2BFF or ord(ch) >= 0x1F000
                                             or ch in "\ufe0f\u200d"))
    return " ".join(text.split())


def _command_words(code):
    words = collections.Counter()
    for line in code.split("\n"):
        line = PROMPT.sub("", line.strip())
        if not line or line.startswith(("#", "//", "--", "REM ", "'", "<!--", "/*", "*")):
            continue
        tokens = line.split()
        while tokens and tokens[0] in ("sudo", "proxychains", "proxychains4", "&", "."):
            tokens = tokens[1:]
        if tokens:
            word = tokens[0].strip("\"'`;(")
            if re.fullmatch(r"[A-Za-z][\w.+-]{1,40}", word):
                words[word] += 1
    return words


def _load_tools():
    if not os.path.exists(TOOLS_FILE):
        return []
    with open(TOOLS_FILE, encoding="utf-8") as f:
        data = json.load(f)
    tools = []
    for tool in data["tools"]:
        names = [tool["name"]] + tool.get("aliases", [])
        pattern = r"(?<![\w-])(?:" + "|".join(re.escape(n) for n in names) + r")(?![\w-])"
        tools.append((tool["id"], re.compile(pattern, 0 if tool.get("case_sensitive") else re.I)))
    return tools


def extract(source_id, pdf_path, dump_text=None):
    import pdfplumber  # imported here so `report` needs only the standard library

    links = []
    with pdfplumber.open(pdf_path) as pdf:
        meta = pdf.metadata or {}
        page_count = len(pdf.pages)
        blocks, unclaimed = _doc_blocks(pdf)
        fixes = CORRECTIONS.get(source_id, [])
        corrections = []
        for fix in fixes:
            no = fix["page"]
            page = pdf.pages[no - 1]
            y = next((l["top"] for l in page.extract_text_lines() if l["text"].strip().startswith(fix["before"])), None)
            if y is None:
                raise SystemExit(f"correction {fix['number']}: {fix['before']!r} not found on page {no}")
            blocks = _split_at(blocks, no, y)
            blocks.append({"page": no, "type": "H", "top": y - 0.01, "chars": [], "level": 0,
                           "fixed": f"{fix['number']} {fix['title']}"})
            corrections.append({"number": fix["number"], "page": no, "note": fix["note"]})
        for no, page in enumerate(pdf.pages, start=1):
            for h in page.hyperlinks:
                if h.get("uri"):
                    links.append({"page": no, "top": h["top"], "uri": h["uri"]})

    orphans = [b for b in blocks if b["type"] == "ORPHAN"]
    stats = collections.Counter(b["type"] for b in blocks)
    glyphs_total = sum(len(b["chars"]) for b in blocks)
    glyphs_orphan = sum(len(b["chars"]) for b in orphans)

    # Sections in reading order; the document title (first H1) is the root.
    sections, current, numbered, doc_title, dumped = [], None, None, "", []
    synthetic = []  # counters for unnumbered documents
    ordered = sorted(blocks, key=lambda b: (b["page"], b["top"] if b["top"] is not None else 0))
    tools = _load_tools()
    for b in ordered:
        if b["type"] == "H":
            raw = b.get("fixed") or _heading_text(b, orphans)
            if b["level"] == 1 and not sections:
                doc_title = raw
                continue
            m = NUMBER.match(raw) or NUMBER_ONLY.match(raw)
            if numbered is None:
                numbered = bool(m)
            if numbered and m:
                number = m.group(1)
                title = _clean_title(m.group(2) if m.lastindex and m.lastindex >= 2 else "")
                level = number.count(".") + 1
            else:
                level = max(1, b["level"] - 1)
                del synthetic[level:]
                while len(synthetic) < level:
                    synthetic.append(0)
                synthetic[level - 1] += 1
                number = ".".join(str(n) for n in synthetic)
                title = _clean_title(raw)
            current = {"number": number, "level": level, "title": title or "(untitled)",
                       "page_start": b["page"], "page_end": b["page"], "top": b["top"] or 0,
                       "code_blocks": 0, "tables": 0, "figures": 0, "links": [], "commands": collections.Counter(),
                       "tools": collections.Counter(), "table_headers": [], "lab_data": collections.Counter(),
                       "words": 0}
            sections.append(current)
            continue
        if current is None:
            continue
        text = _join(b["chars"], keep_lines=b["type"] == "CODE")
        if dump_text is not None:
            dumped.append({"section": current["number"], "page": b["page"], "type": b["type"],
                           "text": _join(b["chars"], keep_lines=b["type"] in ("CODE", "L")),
                           **({"rows": b["rows"]} if b["type"] == "TABLE" else {})})
        current["page_end"] = max(current["page_end"], b["chars"][-1]["page_number"] if b["chars"] else b["page"])
        current["words"] += len(text.split())
        if b["type"] == "CODE":
            current["code_blocks"] += 1
            current["commands"].update(_command_words(text))
        elif b["type"] == "TABLE":
            current["tables"] += 1
            if b["rows"]:
                current["table_headers"].append(b["rows"][0])
            text = " ".join(" ".join(r) for r in b["rows"])
        elif b["type"] == "FIGURE":
            current["figures"] += 1
        for tool_id, pattern in tools:
            n = len(pattern.findall(text))
            if n:
                current["tools"][tool_id] += n
        private = [ip for ip in IPV4.findall(text) if all(0 <= int(x) <= 255 for x in ip.split("."))]
        if private:
            current["lab_data"]["ipv4"] += len(private)
        if HASH32.search(text):
            current["lab_data"]["hex32"] += len(HASH32.findall(text))
        if FLAG_FILE.search(text):
            current["lab_data"]["flag_files"] += 1

    # Links belong to the last heading above them.
    def owner(page, top):
        found = None
        for s in sections:
            if (s["page_start"], s["top"]) <= (page, top):
                found = s
            else:
                break
        return found

    for link in links:
        s = owner(link["page"], link["top"])
        uri = link["uri"]
        host = re.sub(r"^[a-z]+://", "", uri).split("/")[0].split(":")[0]
        if s is not None and not IPV4.fullmatch(host) and host not in ("localhost", ""):
            if uri not in s["links"]:
                s["links"].append(uri)

    # Section end page includes subsections.
    for i, s in enumerate(sections):
        end = s["page_end"]
        for later in sections[i + 1:]:
            if later["level"] <= s["level"]:
                break
            end = max(end, later["page_end"])
        s["page_end_all"] = end

    out_sections = []
    for s in sections:
        out_sections.append({
            "id": f"{source_id}:{s['number']}",
            "number": s["number"],
            "level": s["level"],
            "title": s["title"],
            "pages": [s["page_start"], s["page_end_all"]],
            "own_words": s["words"],
            "code_blocks": s["code_blocks"],
            "tables": s["tables"],
            "table_headers": s["table_headers"],
            "figures": s["figures"],
            "links": s["links"],
            "commands": dict(sorted(s["commands"].items(), key=lambda kv: (-kv[1], kv[0]))[:12]),
            "tools": dict(sorted(s["tools"].items())),
            "lab_data": dict(s["lab_data"]),
        })

    manifest = {
        "id": source_id,
        "file": os.path.basename(pdf_path),
        "sha256": _sha256(pdf_path),
        "bytes": os.path.getsize(pdf_path),
        "pages": page_count,
        "title": meta.get("Title", ""),
        "producer": meta.get("Producer", ""),
        "creator": meta.get("Creator", ""),
        "created": meta.get("CreationDate", ""),
        "document_title": _clean_title(doc_title),
        "extraction": {
            "method": "document-level PDF structure tree (tagged PDF) read with pdfplumber, so "
                      "blocks that continue across a page break keep all their glyphs; glyphs "
                      "without a marked-content id, or with one no element claims, recovered by "
                      "position",
            "blocks": {k: v for k, v in sorted(stats.items())},
            "glyphs": glyphs_total,
            "glyphs_recovered_by_position": glyphs_orphan,
            "glyphs_unclaimed_by_structure": unclaimed,
            "image_objects": sum(1 for b in blocks if b["type"] == "FIGURE"),
            "unique_links": len({l["uri"] for l in links}),
        },
        "corrections": corrections,
        "sections": out_sections,
    }
    os.makedirs(SOURCES, exist_ok=True)
    path = os.path.join(SOURCES, f"{source_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"wrote {os.path.relpath(path, ROOT)}: {len(out_sections)} sections, {page_count} pages")
    if dump_text is not None:
        with open(dump_text, "w", encoding="utf-8") as f:
            for d in dumped:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        print(f"wrote {dump_text}: {len(dumped)} blocks (local review copy; contains source text, do not commit)")


# --------------------------------------------------------------------------
# traceability (shared with the tests)
# --------------------------------------------------------------------------
TREATMENTS = {
    "migrated": "Rewritten in original words; commands kept where the policy allows",
    "concept": "Converted to concept, detection and mitigation; operational detail not reproduced",
    "merged": "Duplicate of material covered elsewhere; covered by the destination",
    "excluded": "Not migrated; see reason",
}


def load_manifests():
    manifests = {}
    for name in sorted(os.listdir(SOURCES)):
        if name.endswith(".json") and name != "traceability.json":
            with open(os.path.join(SOURCES, name), encoding="utf-8") as f:
                data = json.load(f)
            manifests[data["id"]] = data
    return manifests


def load_traceability():
    with open(os.path.join(SOURCES, "traceability.json"), encoding="utf-8") as f:
        return json.load(f)


def resolve(manifest, mapping):
    """Map every section id to (entry, inherited_from) using the nearest mapped ancestor."""
    numbers = {s["number"] for s in manifest["sections"]}
    out = {}
    for s in manifest["sections"]:
        number = s["number"]
        probe = number
        while True:
            key = f"{manifest['id']}:{probe}"
            if key in mapping:
                out[s["id"]] = (mapping[key], None if probe == number else key)
                break
            if "." not in probe:
                out[s["id"]] = (None, None)
                break
            probe = probe.rsplit(".", 1)[0]
            # skip numbers that do not exist as headings (gaps in the source numbering)
            if probe not in numbers and f"{manifest['id']}:{probe}" not in mapping:
                continue
    return out


# --------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------
def _md(text):
    return str(text).replace("|", "\\|")


def _pages(p):
    return f"{p[0]}" if p[0] == p[1] else f"{p[0]}–{p[1]}"


def build_report():
    manifests = load_manifests()
    trace = load_traceability()
    mapping = trace["sections"]
    lines = [
        "# PDF inventory and traceability",
        "",
        "<!-- Generated by `python tools/pdf_inventory.py report` from sources/*.json and",
        "     sources/traceability.json. Do not edit by hand. -->",
        "",
        trace["about"],
        "",
        "## Source documents",
        "",
        "| | " + " | ".join(m["id"] for m in manifests.values()) + " |",
        "|---|" + "---|" * len(manifests),
    ]
    rows = [
        ("Original filename", lambda m: f"`{m['file']}`"),
        ("Title", lambda m: m["title"]),
        ("Author", lambda m: trace["documents"][m["id"]]["author"]),
        ("Study context", lambda m: trace["documents"][m["id"]]["context"]),
        ("Pages", lambda m: m["pages"]),
        ("Size", lambda m: f"{m['bytes'] / 1e6:.1f} MB"),
        ("SHA-256", lambda m: f"`{m['sha256']}`"),
        ("Produced by", lambda m: f"{m['producer']} ({m['created'][2:10] if m['created'] else 'no date'})"),
        ("Headings", lambda m: len(m["sections"])),
        ("Code blocks", lambda m: sum(s["code_blocks"] for s in m["sections"])),
        ("Tables", lambda m: sum(s["tables"] for s in m["sections"])),
        ("Figures (images)", lambda m: m["extraction"]["image_objects"]),
        ("Unique links", lambda m: m["extraction"]["unique_links"]),
        ("Glyphs recovered by position", lambda m: f"{m['extraction']['glyphs_recovered_by_position']:,} of {m['extraction']['glyphs']:,}"),
    ]
    for label, fn in rows:
        lines.append(f"| {label} | " + " | ".join(_md(fn(m)) for m in manifests.values()) + " |")
    lines += ["", trace["method"], ""]

    totals = collections.Counter()
    for m in manifests.values():
        resolved = resolve(m, mapping)
        lines += [f"## {m['title'] or m['id']}", ""]
        for note in trace["documents"][m["id"]].get("notes", []):
            lines.append(f"- {note}")
        lines.append("")
        chapters = [s for s in m["sections"] if s["level"] == 1]
        lines += ["### Chapters", "", "| # | Chapter | Pages | Sections | Code | Tables | Figures | Destination |",
                  "|---|---|---|---:|---:|---:|---:|---|"]
        for c in chapters:
            subs = [s for s in m["sections"] if s["number"] == c["number"] or s["number"].startswith(c["number"] + ".")]
            entry, _ = resolved[c["id"]]
            dest = entry["dest"] if entry and entry.get("dest") else (entry or {}).get("treatment", "—")
            lines.append(f"| {c['number']} | {_md(c['title'])} | {_pages(c['pages'])} | {len(subs)} | "
                         f"{sum(s['code_blocks'] for s in subs)} | {sum(s['tables'] for s in subs)} | "
                         f"{sum(s['figures'] for s in subs)} | {_md(dest)} |")
        lines += ["", "### All sections", "",
                  "Treatment: **M** migrated, **C** concept only, **D** merged duplicate, **X** excluded. "
                  "An *inherited* row is covered by its parent's destination.", "",
                  "| § | Title | Pages | Code | Tab | Fig | Lab data | Destination | T | Note |",
                  "|---|---|---|---:|---:|---:|---|---|---|---|"]
        for s in m["sections"]:
            entry, inherited = resolved[s["id"]]
            if entry is None:
                dest, t, note = "**UNMAPPED**", "?", ""
                totals["unmapped"] += 1
            else:
                dest = entry.get("dest", "")
                t = {"migrated": "M", "concept": "C", "merged": "D", "excluded": "X"}[entry["treatment"]]
                note = entry.get("reason", "") if not inherited else f"inherited from {inherited.split(':')[1]}"
                totals[entry["treatment"]] += 1
            lab = ", ".join(f"{k} {v}" for k, v in sorted(s["lab_data"].items()))
            indent = "&nbsp;" * 2 * (s["level"] - 1)
            lines.append(f"| {s['number']} | {indent}{_md(s['title'])} | {_pages(s['pages'])} | {s['code_blocks']} | "
                         f"{s['tables']} | {s['figures']} | {lab} | {_md(dest)} | {t} | {_md(note)} |")
        lines.append("")
        tool_totals = collections.Counter()
        for s in m["sections"]:
            tool_totals.update(s["tools"])
        lines += ["### Tools mentioned", "",
                  f"{len(tool_totals)} tools from the [tool reference](../content/_tools.json) are mentioned "
                  "(count = mentions in text and code):", "",
                  ", ".join(f"`{t}` {n}" for t, n in sorted(tool_totals.items())) or "none", ""]
        all_links = sorted({u for s in m["sections"] for u in s["links"]})
        lines += ["### External links", "", f"{len(all_links)} unique links (lab and private-address links omitted):", ""]
        lines += [f"- <{u}>" for u in all_links]
        lines.append("")
    lines += ["## Totals", "", "| Treatment | Sections |", "|---|---:|"]
    for key in ("migrated", "concept", "merged", "excluded", "unmapped"):
        lines.append(f"| {key} | {totals.get(key, 0)} |")
    lines.append("")
    return "\n".join(lines)


def report(check=False):
    text = build_report()
    if check:
        with open(REPORT, encoding="utf-8") as f:
            if f.read() != text:
                print("docs/PDF-INVENTORY.md is out of date: run python tools/pdf_inventory.py report")
                return 1
        return 0
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"wrote {os.path.relpath(REPORT, ROOT)}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    ex = sub.add_parser("extract", help="write sources/SOURCE_ID.json from a tagged PDF")
    ex.add_argument("source_id")
    ex.add_argument("pdf")
    ex.add_argument("--dump-text", metavar="PATH",
                    help="also write the section-tagged text of every block to PATH (JSON lines) for "
                         "review; it holds source text, so keep it out of the repository (sources/pdf/)")
    rp = sub.add_parser("report", help="write docs/PDF-INVENTORY.md")
    rp.add_argument("--check", action="store_true", help="fail if the committed report is out of date")
    args = parser.parse_args()
    if args.command == "extract":
        extract(args.source_id, args.pdf, args.dump_text)
        return 0
    return report(args.check)


if __name__ == "__main__":
    sys.exit(main())
