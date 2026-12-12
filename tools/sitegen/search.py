"""Search index: typed records for tools, commands, flags, Kali packages and page sections.

Written as a small script (`window.OSR_SEARCH_INDEX = {...}`) rather than JSON
so it loads from file:// as well as from a web server. The browser fetches it
only when someone starts searching.

    pages:   [url, title, group]                     (url is site-relative, or https:// for packages)
    records: [page, anchor, title, text, kind, extra]

kind is one of "page" (a page top or section), "tool" (extra: hidden keywords),
"command" (extra: the command), "flag" (extra: the tool's name) or "package"
(extra: Kali menus).
"""
import json
import re

from .catalog import explain_tokens


def _text(*parts):
    return re.sub(r"\s+", " ", " ".join(p for p in parts if p)).strip()


def build_index(site):
    pages, records = [], []
    catalog = site.tools
    for page in site.ordered():
        pi = len(pages)
        tool = page.tool
        group = page.category.title if page.category else ""
        pages.append([page.url, page.title, "Tools" if tool else group])
        if tool:
            # extra: searchable keywords that are not shown (aliases, packages, executables, category).
            records.append([pi, "", tool["name"], tool["purpose"], "tool", _text(
                " ".join(tool.get("aliases", [])), " ".join(tool.get("packages", [])),
                " ".join(tool.get("executables", [])), page.tool_meta["category"] if page.tool_meta else "")])
            for c in tool.get("commands", []):
                explained = " ".join(f"{tok} {meaning}" for tok, _, meaning in
                                     explain_tokens(tool, c, catalog.placeholders))
                records.append([pi, c["id"], c["title"], _text(c.get("purpose"), c["code"], explained,
                                                                c.get("when")), "command", c["code"]])
            for f in tool.get("flags", []):
                records.append([pi, "flag-reference", f["syntax"], _text(f["description"], " ".join(f["matches"])),
                                "flag", tool["name"]])
            for s in page.sections:
                if s["id"]:
                    records.append([pi, s["id"], s["title"], s["text"], "page", ""])
            continue
        if page.generated:
            # Listing pages mostly repeat what the tool records already hold, but each
            # heading in their own TOC still needs a record of its own to be findable.
            records.append([pi, "", page.title, page.description, "page", ""])
            for s in page.sections:
                if s["id"]:
                    records.append([pi, s["id"], s["title"], s["text"], "page", ""])
            continue
        for section in page.sections:
            # The page-top record has no heading of its own; it is found under the page title.
            text = section["text"]
            if not section["id"]:
                # Front-matter keywords are searchable from the page-top record.
                terms = [page.meta.get("domain", "")]
                for field in ("platform", "tools", "certifications", "attack", "shell"):
                    terms.extend(page.meta.get(field, []))
                text = " ".join([text, *filter(None, terms)])
            records.append([pi, section["id"], section["title"] or page.title, text, "page", ""])
    menus = {m["id"]: m["title"] for m in catalog.inventory.get("menus", [])} if catalog else {}
    for p in (catalog.inventory.get("packages", []) if catalog else []):
        if p["package"] in catalog.by_package:
            continue
        url = p["kali_tools_page"] if (p.get("metadata_source") or "").startswith("https://gitlab.com/kalilinux/") \
            else p.get("homepage")
        if not url or not url.startswith("https://"):
            continue
        pi = len(pages)
        pages.append([url, p["package"], "Kali packages"])
        records.append([pi, "", p["package"], _text(p.get("summary"), (p.get("description") or "")[:240]), "package",
                        ", ".join(menus.get(m, m) for m in p["menus"])])
    payload = json.dumps({"pages": pages, "records": records}, ensure_ascii=False, separators=(",", ":"))
    return "window.OSR_SEARCH_INDEX=" + payload + ";\n"
