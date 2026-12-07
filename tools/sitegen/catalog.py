"""Tool catalogue: content/_catalog -> tool, category, command and flag pages.

Data
  content/_catalog/categories.json   reference categories, in nav order
  content/_catalog/tools/<id>.json   one curated tool each (schema: TOOL_KEYS below)
  content/_catalog/placeholders.json meaning of each <placeholder> used in commands
  content/_kali_inventory.json       packages in Kali's tool menus (tools/kali_inventory.py)

Every flag and every <placeholder> in a command must be explained: by the
command's own `explain` map, by the tool's flag reference, or (placeholders)
by placeholders.json. A command that leaves one unexplained fails the build.
"""
import json
import os
import re

from . import highlight, policy
from .errors import BuildError
from .markdown import slugify

TOOL_KEYS = {"id", "name", "category", "class", "purpose", "platforms", "docs", "repo", "install", "aliases",
             "case_sensitive", "limitations", "defensive", "verification", "flags", "commands", "packages",
             "executables", "man", "related", "overview", "workflow", "troubleshooting", "io"}
REQUIRED = ("id", "name", "category", "class", "purpose", "platforms", "docs", "limitations", "defensive",
            "verification")
FLAG_KEYS = {"syntax", "matches", "description", "arg", "default", "values", "version", "example", "group"}
COMMAND_KEYS = {"id", "title", "level", "lang", "code", "class", "purpose", "explain", "output", "when",
                "mistakes", "prerequisites", "scope", "docs", "status"}
LEVELS = ["beginner", "intermediate", "advanced"]
# A command marked verified must say all of this.
VERIFIED_COMMAND_FIELDS = ("purpose", "output", "when", "mistakes", "prerequisites", "scope", "docs")
PLATFORMS = {"Linux", "Windows", "macOS", "Web", "Any"}
LANGS = {"bash", "powershell", "cmd", "text"}
# Verification states. "verified" requires a date, the version checked and what it was checked against.
STATUSES = {
    "verified": "Verified",
    "needs-review": "Needs review",
    "version-dependent": "Version-dependent",
    "docs-unavailable": "Documentation unavailable",
}
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TOOL_ID = re.compile(r"^[a-z0-9]+(?:[-_][a-z0-9]+)*$")
# Section headings of a tool page; command titles may not reuse them.
RESERVED_HEADINGS = {"overview", "commands", "flag-reference", "input-and-output", "workflow", "troubleshooting",
                     "limitations", "detection-and-defence", "related-tools", "resources"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Catalog:
    def __init__(self, categories, tools, placeholders, inventory):
        self.categories = categories      # list of {id, title, description}
        self.tools = tools                # id -> tool dict, sorted by name
        self.placeholders = placeholders  # "<name>" -> meaning
        self.inventory = inventory        # {"menus": [...], "packages": [...]} or empty
        self.anchor = {tid: ("tools/" + tid, None) for tid in tools}
        self.by_package = {}
        for t in tools.values():
            for pkg in t.get("packages", []):
                self.by_package.setdefault(pkg, []).append(t)

    def in_category(self, cid):
        return [t for t in self.tools.values() if t["category"] == cid]

    def menu_title(self, mid):
        return next((m["title"] for m in self.inventory.get("menus", []) if m["id"] == mid), mid)


def _read(path, required=True):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        if required:
            raise BuildError(f"{path}: missing") from None
        return None
    except json.JSONDecodeError as exc:
        raise BuildError(f"{path}: invalid JSON ({exc})") from None


def _https(value):
    return isinstance(value, str) and value.startswith("https://")


def flag_lookup(tool, token):
    """The flag entry of `tool` that documents `token` (for example -p, --script=x, -T4), or None."""
    base = token.split("=", 1)[0]
    for f in tool.get("flags", []):
        if token in f["matches"] or base in f["matches"]:
            return f
    # Attached values: -T4 documented as -T<0-5>, -p22 as -p <ports>.
    for f in tool.get("flags", []):
        for m in f["matches"]:
            if m.startswith("-") and not m.startswith("--") and len(m) == 2 and base.startswith(m) \
                    and re.search(re.escape(m) + r"<", f["syntax"]):
                return f
    return None


def explain_tokens(tool, cmd, placeholders):
    """[(token, role, meaning or None)] for every flag and placeholder in the command, in order, once each."""
    out, seen = [], set()
    for cls, text in highlight.tokens(cmd["code"], cmd["lang"]):
        if cls not in ("t-flag", "t-ph") or text in seen:
            continue
        seen.add(text)
        meaning = cmd.get("explain", {}).get(text)
        if meaning is None and cls == "t-flag":
            f = flag_lookup(tool, text)
            meaning = f["description"] if f else None
        if meaning is None and cls == "t-ph":
            meaning = placeholders.get(text)
        out.append((text, "flag" if cls == "t-flag" else "placeholder", meaning))
    return out


def _check_tool(t, path, cat_ids, placeholders):
    where = f"{path}"
    unknown = set(t) - TOOL_KEYS
    if unknown:
        raise BuildError(f"{where}: unknown key(s) {sorted(unknown)}")
    for key in REQUIRED:
        if not t.get(key):
            raise BuildError(f"{where}: {key!r} is required")
    if not TOOL_ID.match(t["id"]) or os.path.basename(path) != t["id"] + ".json":
        raise BuildError(f"{where}: id must be a slug and match the file name")
    if slugify(t["name"]) != t["id"]:
        raise BuildError(f"{where}: id must be the slug of the name ({slugify(t['name'])!r})")
    if t["category"] not in cat_ids:
        raise BuildError(f"{where}: unknown category {t['category']!r}")
    if t["class"] not in policy.CLASSES:
        raise BuildError(f"{where}: unknown class {t['class']!r}")
    if not set(t["platforms"]) <= PLATFORMS:
        raise BuildError(f"{where}: platforms must be from {sorted(PLATFORMS)}")
    for key in ("docs", "repo", "install"):
        if key in t and not _https(t[key]):
            raise BuildError(f"{where}: {key} must be an https URL")
    v = t["verification"]
    if set(v) - {"status", "checked", "date", "version", "sources"} or v.get("status") not in STATUSES:
        raise BuildError(f"{where}: verification needs a status from {sorted(STATUSES)}")
    if v["status"] == "verified" and not (v.get("date") and DATE.match(v["date"]) and v.get("version")
                                          and v.get("checked")):
        raise BuildError(f"{where}: a verified tool needs the date, version and what it was checked against")
    for f in t.get("flags", []):
        if set(f) - FLAG_KEYS or not f.get("syntax") or not f.get("description") \
                or not isinstance(f.get("matches"), list):
            raise BuildError(f"{where}: flag entries need syntax, matches and description ({f.get('syntax')!r})")
    ids = set()
    for c in t.get("commands", []):
        cwhere = f"{where}: command {c.get('id')!r}"
        if set(c) - COMMAND_KEYS:
            raise BuildError(f"{cwhere}: unknown key(s) {sorted(set(c) - COMMAND_KEYS)}")
        for key in ("id", "title", "level", "lang", "code"):
            if not c.get(key):
                raise BuildError(f"{cwhere}: {key!r} is required")
        if c["id"] != slugify(c["title"]) or c["id"] in ids or c["id"] in RESERVED_HEADINGS:
            raise BuildError(f"{cwhere}: id must be the slug of the title ({slugify(c['title'])!r}), "
                             "unique within the tool and not the slug of a page section")
        ids.add(c["id"])
        if c["level"] not in LEVELS or c["lang"] not in LANGS:
            raise BuildError(f"{cwhere}: level must be one of {LEVELS}, lang one of {sorted(LANGS)}")
        cls = c.get("class", t["class"])
        if cls not in policy.CLASSES or not policy.code_allowed(cls):
            raise BuildError(f"{cwhere}: class {cls!r} may not hold commands (content policy)")
        if policy.sensitivity(cls) > policy.sensitivity(t["class"]):
            raise BuildError(f"{cwhere}: more sensitive than the tool's class")
        if c.get("status", "needs-review") not in STATUSES:
            raise BuildError(f"{cwhere}: status must be one of {sorted(STATUSES)}")
        if c.get("status") == "verified":
            missing_fields = [k for k in VERIFIED_COMMAND_FIELDS if not c.get(k)]
            if missing_fields or t["verification"]["status"] != "verified":
                raise BuildError(f"{cwhere}: a verified command needs {', '.join(VERIFIED_COMMAND_FIELDS)} and a "
                                 f"verified tool (missing: {', '.join(missing_fields) or 'tool verification'})")
        if "docs" in c and not _https(c["docs"]):
            raise BuildError(f"{cwhere}: docs must be an https URL")
        missing = [tok for tok, _, meaning in explain_tokens(t, c, placeholders) if not meaning]
        if missing:
            raise BuildError(f"{cwhere}: explain every flag and placeholder; missing: {', '.join(missing)} "
                             "(add them to the command's 'explain', the tool's 'flags' or placeholders.json)")
        unused = [k for k in c.get("explain", {}) if k not in c["code"]]
        if unused:
            raise BuildError(f"{cwhere}: 'explain' names text that is not in the command: {sorted(unused)}")


def load(content_dir, references=None):
    base = os.path.join(content_dir, "_catalog")
    if not os.path.isdir(base):
        return Catalog([], {}, {}, {})
    cats = _read(os.path.join(base, "categories.json"))["categories"]
    cat_ids = set()
    for c in cats:
        if set(c) != {"id", "title", "description"} or not SLUG.match(c["id"]) or c["id"] in cat_ids:
            raise BuildError(f"{base}/categories.json: category {c!r} needs a unique slug id, title, description")
        cat_ids.add(c["id"])
    placeholders = _read(os.path.join(base, "placeholders.json"), required=False) or {}
    for key, meaning in placeholders.items():
        if not re.fullmatch(r"<[^<>]+>", key) or not meaning:
            raise BuildError(f"{base}/placeholders.json: {key!r} must look like <name> and have a meaning")
    tools = {}
    tool_dir = os.path.join(base, "tools")
    for name in sorted(os.listdir(tool_dir)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(tool_dir, name)
        t = _read(path)
        _check_tool(t, f"content/_catalog/tools/{name}", cat_ids, placeholders)
        tools[t["id"]] = t
    for t in tools.values():
        for rid in t.get("related", []):
            if rid not in tools:
                raise BuildError(f"content/_catalog/tools/{t['id']}.json: related tool {rid!r} does not exist")
    for c in cats:
        if not any(t["category"] == c["id"] for t in tools.values()):
            raise BuildError(f"{base}/categories.json: category {c['id']!r} has no tools")
    inventory = _read(os.path.join(content_dir, "_kali_inventory.json"), required=False) or {}
    tools = dict(sorted(tools.items(), key=lambda kv: kv[1]["name"].lower()))
    return Catalog(cats, tools, placeholders, inventory)


# ---------------------------------------------------------------- pages
RESERVED_IDS = {"index", "categories", "commands", "flags", "category", "kali"}
LEVEL_LABEL = {"beginner": "Beginner", "intermediate": "Intermediate", "advanced": "Advanced"}


def status_of(tool):
    return tool["verification"]["status"]


def pages(cat, nav_id, page_cls):
    """Page objects for the generated nav entry; bodies are written by `fill`."""
    if not cat.tools:
        raise BuildError(f"_site.json: nav entry {nav_id!r} is generated from content/_catalog, which has no tools")
    clash = RESERVED_IDS & set(cat.tools)
    if clash:
        raise BuildError(f"content/_catalog: tool ids {sorted(clash)} clash with generated page names")
    src = "content/_catalog"
    all_cls = policy.most_sensitive([t["class"] for t in cat.tools.values()])
    n_cmd = sum(len(t.get("commands", [])) for t in cat.tools.values())
    n_flag = sum(len(t.get("flags", [])) for t in cat.tools.values())
    n_pkg = len(cat.inventory.get("packages", []))

    def page(pid, title, description, cls, **extra):
        p = page_cls(pid, src, src, {"title": title, "description": description, "class": cls,
                                     "type": "reference"}, "", generated=True)
        for k, v in extra.items():
            setattr(p, k, v)
        return p

    out = [
        page("tools/index", "All tools",
             f"{len(cat.tools)} documented tools and {n_pkg} packages from Kali Linux's tool menus, "
             "with filters for category, Kali menu and verification status.", all_cls, wide=True),
        page("tools/categories", "Categories",
             "Tools grouped by what they are used for, and by the menus Kali Linux puts them in.", all_cls),
        page("tools/commands", "Commands",
             f"All {n_cmd} documented commands, with their level, tool and verification status.", all_cls,
             wide=True),
        page("tools/flags", "Flag reference",
             f"{n_flag} documented options of {sum(1 for t in cat.tools.values() if t.get('flags'))} tools in "
             "one searchable table.", all_cls, wide=True),
    ]
    for c in cat.categories:
        members = cat.in_category(c["id"])
        out.append(page("tools/category/" + c["id"], c["title"], c["description"],
                        policy.most_sensitive([t["class"] for t in members]), nav_hidden=True,
                        parent_id="tools/categories", wide=True))
    for m in cat.inventory.get("menus", []):
        out.append(page("tools/kali/" + m["id"], "Kali menu: " + m["title"],
                        f"Packages that Kali Linux's {m['id']} metapackage installs, with links to the "
                        "documented tools among them.", all_cls, nav_hidden=True, parent_id="tools/categories",
                        wide=True))
    for t in cat.tools.values():
        out.append(page("tools/" + t["id"], t["name"], t["purpose"], t["class"], nav_hidden=True,
                        parent_id="tools/category/" + t["category"], tool=t))
    return out


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def _code(text):
    """Inline code span that survives any backticks inside."""
    text = str(text)
    ticks = "`"
    while ticks in text:
        ticks += "`"
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{ticks}{pad}{text}{pad}{ticks}"


def _display(url):
    return re.sub(r"^https://", "", url).rstrip("/")


def _link(url, text=None):
    return f"[{text or _display(url)}]({url})"


def _status_label(key):
    return STATUSES[key]


def _pkg_link(pkg):
    """Where to read about a Kali package that has no page of its own here."""
    if pkg.get("metadata_source", "") and pkg["metadata_source"].startswith("https://gitlab.com/kalilinux/"):
        return pkg["kali_tools_page"]
    return pkg.get("homepage") or None


def fill(cat, site_pages, backlinks):
    """Write the Markdown body of every generated page."""
    cats = {c["id"]: c for c in cat.categories}
    menus = {m["id"]: m["title"] for m in cat.inventory.get("menus", [])}
    pkgs = cat.inventory.get("packages", [])
    pkg_menus = {p["package"]: p["menus"] for p in pkgs}

    def tool_menus(t):
        found = []
        for name in t.get("packages", []):
            for m in pkg_menus.get(name, []):
                if m not in found:
                    found.append(m)
        return found

    def rel(from_id, to_id):
        a = from_id.split("/")[:-1]
        b = to_id.split("/")
        i = 0
        while i < len(a) and i < len(b) - 1 and a[i] == b[i]:
            i += 1
        return "/".join([".."] * (len(a) - i) + b[i:]) + ".md"

    # All tools -----------------------------------------------------------
    rows = ["| Tool | Description | Category | Kali menus | Status |", "|---|---|---|---|---|"]
    for t in cat.tools.values():
        menu_names = ", ".join(menus[m] for m in tool_menus(t)) or "—"
        rows.append(f"| [{_cell(t['name'])}]({t['id']}.md) | {_cell(t['purpose'])} "
                    f"| {_cell(cats[t['category']]['title'])} | {menu_names} | {_status_label(status_of(t))} |")
    for p in pkgs:
        if p["package"] in cat.by_package:
            continue
        link = _pkg_link(p)
        name = f"[{_cell(p['package'])}]({link})" if link else _cell(p["package"])
        rows.append(f"| {name} | {_cell(p['summary'] or 'No package description available.')} | — "
                    f"| {', '.join(menus[m] for m in p['menus'])} | Package only |")
    site_pages["tools/index"].body = "\n".join([
        "## Catalogue", "", *rows, "",
        "## About this catalogue", "",
        f"Two kinds of entry share this table. **Documented tools** ({len(cat.tools)}) have a page of their own "
        "with purpose, commands, a flag reference, limitations and defensive notes, each marked with its "
        "verification status. **Kali packages** are every package that Kali Linux's tool-menu metapackages "
        "install; their row shows the package's own Debian description and links to the package's page. "
        "Package rows are listed so the catalogue is complete, not because each has been documented here.",
        "",
        "> [!NOTE]",
        f"> Package data was read on {cat.inventory.get('generated', 'an unknown date')} from the "
        f"[kali-meta source package]({cat.inventory.get('source', 'https://gitlab.com/kalilinux/packages/kali-meta')}) "
        "and each package's `debian/control` file by `tools/kali_inventory.py`. Kali adds and drops packages "
        "between releases; run the script again to refresh it.",
        "",
        "Verification status: **Verified** means the options were checked against the tool's own help output "
        "or manual for the version shown on its page; **Needs review** means the entry was written from the "
        "documentation linked on the page but not re-checked against a running copy; **Version-dependent** "
        "means behaviour differs between supported versions; **Documentation unavailable** means no "
        "authoritative documentation could be found; **Package only** marks a Kali package that has no page here.",
        "",
        ""])

    # Categories ----------------------------------------------------------
    lines = ["## By purpose", "",
             "Categories of this reference, chosen by what a tool is used for. Each documented tool is in one.", ""]
    for c in cat.categories:
        lines.append(f"- [{c['title']}](category/{c['id']}.md): {c['description']} "
                     f"({len(cat.in_category(c['id']))} tools)")
    lines += ["", "## Kali Linux menus", "",
              "The menus of Kali Linux, as defined by its `kali-tools-*` metapackages. A package can be in "
              "several menus. The last five follow the functions of the NIST Cybersecurity Framework.", ""]
    for m in cat.inventory.get("menus", []):
        n = sum(1 for p in pkgs if m["id"] in p["menus"])
        lines.append(f"- [{m['title']}](kali/{m['id']}.md): {n} packages")
    site_pages["tools/categories"].body = "\n".join(lines + [""])

    for c in cat.categories:
        members = cat.in_category(c["id"])
        rows = ["| Tool | Platforms | Commands | Status | Purpose |", "|---|---|---|---|---|"]
        for t in members:
            rows.append(f"| [{_cell(t['name'])}](../{t['id']}.md) | {', '.join(t['platforms'])} "
                        f"| {len(t.get('commands', []))} | {_status_label(status_of(t))} | {_cell(t['purpose'])} |")
        site_pages["tools/category/" + c["id"]].body = "\n".join(["## Tools", "", *rows, ""])

    for m in cat.inventory.get("menus", []):
        rows = ["| Package | Documented here | Description |", "|---|---|---|"]
        for p in pkgs:
            if m["id"] not in p["menus"]:
                continue
            documented = ", ".join(f"[{_cell(t['name'])}](../{t['id']}.md)" for t in cat.by_package.get(p["package"], []))
            link = _pkg_link(p)
            name = f"[{_cell(p['package'])}]({link})" if link else _cell(p["package"])
            rows.append(f"| {name} | {documented or '—'} | {_cell(p['summary'] or 'No package description available.')} |")
        site_pages["tools/kali/" + m["id"]].body = "\n".join([
            "## Packages", "",
            f"Read from the `{m['id']}` entry of the kali-meta source package. Package names link to the "
            "package's Kali tools page when Kali maintains the package itself, otherwise to the project's "
            "home page.", "", *rows, ""])

    # Commands ------------------------------------------------------------
    rows = ["| Command | Purpose | Tool | Level | Status |", "|---|---|---|---|---|"]
    for t in cat.tools.values():
        for c in t.get("commands", []):
            rows.append(f"| [{_cell(c['title'])}]({t['id']}.md#{c['id']}) | {_cell(c.get('purpose', '—'))} "
                        f"| {_cell(t['name'])} | {LEVEL_LABEL[c['level']]} "
                        f"| {_status_label(c.get('status', 'needs-review'))} |")
    site_pages["tools/commands"].body = "\n".join([
        "## All commands", "",
        "Each command opens on its tool's page with every flag and placeholder explained. Commands are "
        "shown only for administration, defensive and read-only assessment use.", "", *rows, ""])

    # Flags -----------------------------------------------------------------
    rows = ["| Flag | Tool | Argument | Meaning |", "|---|---|---|---|"]
    for t in cat.tools.values():
        for f in t.get("flags", []):
            rows.append(f"| {_code(_cell(f['syntax']))} | [{_cell(t['name'])}]({t['id']}.md#flag-reference) "
                        f"| {_code(_cell(f['arg'])) if f.get('arg') else '—'} | {_cell(f['description'])} |")
    site_pages["tools/flags"].body = "\n".join([
        "## All flags", "",
        "Options as their tools document them. Short and long spellings of the same option share a row. "
        "Check the version notes on the tool's page before relying on an option.", "", *rows, ""])

    # Tool pages ------------------------------------------------------------
    for t in cat.tools.values():
        pid = "tools/" + t["id"]
        v = t["verification"]
        parts = ["## Overview", "", t["purpose"], ""]
        if t.get("overview"):
            parts += [t["overview"], ""]
        covered = sorted(backlinks.get(t["id"], []), key=lambda p: p.title)
        if covered:
            parts += ["Covered in: " + ", ".join(f"[{p.title}]({rel(pid, p.id)})" for p in covered) + ".", ""]
        if t.get("commands"):
            parts += ["## Commands", ""]
            for c in t["commands"]:
                parts += [f"### {c['title']}", "", f"```osr-command {t['id']}/{c['id']}", c["code"], "```", ""]
        if t.get("flags"):
            grouped = any(f.get("group") for f in t["flags"])
            parts += ["## Flag reference", ""]
            if status_of(t) == "verified":
                parts += [f"Checked against {v['checked']}, version {v['version']}.", ""]
            parts += ["| Flag | Argument | Meaning |" + (" Group |" if grouped else ""),
                      "|---|---|---|" + ("---|" if grouped else "")]
            for f in t["flags"]:
                extra = []
                if f.get("values"):
                    extra.append(f"Values: {_cell(f['values'])}.")
                if f.get("default"):
                    extra.append(f"Default: {_cell(f['default'])}.")
                if f.get("example"):
                    extra.append(f"Example: {_code(_cell(f['example']))}.")
                if f.get("version"):
                    extra.append(f"Version: {_cell(f['version'])}.")
                parts.append(f"| {_code(_cell(f['syntax']))} | {_code(_cell(f['arg'])) if f.get('arg') else '—'} "
                             f"| {_cell(f['description'])}{' ' + ' '.join(extra) if extra else ''} |"
                             + (f" {_cell(f.get('group', '—'))} |" if grouped else ""))
            parts.append("")
        if t.get("io"):
            parts += ["## Input and output", "", t["io"], ""]
        if t.get("workflow"):
            parts += ["## Workflow", "", *[f"{i}. {s}" for i, s in enumerate(t["workflow"], 1)], ""]
        if t.get("troubleshooting"):
            parts += ["## Troubleshooting", "", "| Symptom | Cause and fix |", "|---|---|"]
            parts += [f"| {_cell(a)} | {_cell(b)} |" for a, b in t["troubleshooting"]]
            parts.append("")
        parts += ["## Limitations", "", t["limitations"], "", "## Detection and defence", "", t["defensive"], ""]
        related = [cat.tools[r] for r in t.get("related", [])]
        peers = [x for x in cat.in_category(t["category"]) if x is not t and x not in related][:8]
        if related or peers:
            parts += ["## Related tools", ""]
            parts += [f"- [{x['name']}]({x['id']}.md): {x['purpose']}" for x in related + peers]
            parts.append("")
        parts += ["## Resources", "", f"- Documentation: {_link(t['docs'])}"]
        if t.get("repo"):
            parts.append(f"- Source code: {_link(t['repo'])}")
        if t.get("install"):
            parts.append(f"- Installation: {_link(t['install'])}")
        for m in t.get("man", []):
            parts.append(f"- Manual page: {_link(m)}")
        for name in t.get("packages", []):
            p = next((p for p in pkgs if p["package"] == name), None)
            if p and _pkg_link(p) and _pkg_link(p).startswith("https://www.kali.org/"):
                parts.append(f"- Kali package `{name}`: {_link(_pkg_link(p))}")
        parts += ["", f"Checked against: {v['checked']}" + (f" (version {v['version']}" + (f", {v['date']}" if v.get("date") else "") + ")" if v.get("version") else "") + ".", ""]
        site_pages[pid].body = "\n".join(parts)
        site_pages[pid].tool_meta = {
            "category": cats[t["category"]]["title"],
            "category_url": "tools/category/" + t["category"],
            "platforms": ", ".join(t["platforms"]),
            "packages": t.get("packages", []),
            "executables": t.get("executables", []),
            "menus": [menus[m] for m in tool_menus(t)],
            "status": status_of(t),
            "status_label": _status_label(status_of(t)),
            "version": v.get("version"),
            "date": v.get("date"),
            "checked": v["checked"],
            "docs": t["docs"],
            "repo": t.get("repo"),
            "commands": len(t.get("commands", [])),
            "flags": len(t.get("flags", [])),
        }
