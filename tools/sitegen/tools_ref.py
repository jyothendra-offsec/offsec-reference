"""Security tool reference: content/_tools.json -> generated tool pages.

Each tool category becomes one page (tools/<category>.html) with one level-2
section per tool, plus an index page (tools/index.html) listing every tool.
Pages link to a tool with `[Name](tool:<id>)`; the build checks the id and
lists those pages under the tool ("Covered in").
"""
import json
import re

from . import policy
from .errors import BuildError
from .markdown import slugify

TOOL_KEYS = {"id", "name", "category", "class", "purpose", "platforms", "docs", "repo", "install",
             "options", "examples", "limitations", "defensive", "aliases", "case_sensitive", "checked"}
REQUIRED = ("id", "name", "category", "class", "purpose", "platforms", "docs", "limitations", "defensive", "checked")
PLATFORMS = {"Linux", "Windows", "macOS", "Web", "Any"}
LANGS = {"bash", "powershell", "cmd", "text"}
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TOOL_ID = re.compile(r"^[a-z0-9]+(?:[-_][a-z0-9]+)*$")  # heading anchors keep underscores


class Tools:
    def __init__(self, categories, tools):
        self.categories = categories  # list of dicts, in order
        self.tools = tools  # id -> dict, in file order
        self.anchor = {}  # id -> (page id, anchor)
        for t in tools.values():
            self.anchor[t["id"]] = ("tools/" + t["category"], t["id"])

    def in_category(self, cid):
        return [t for t in self.tools.values() if t["category"] == cid]


def _fail(path, msg):
    raise BuildError(f"{path}: {msg}")


def load(path, references):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return Tools([], {})
    except json.JSONDecodeError as exc:
        _fail(path, f"invalid JSON ({exc})")
    cats = data.get("categories")
    if not isinstance(cats, list) or not cats:
        _fail(path, "'categories' must be a non-empty list")
    cat_ids = set()
    for c in cats:
        if set(c) != {"id", "title", "description"} or not SLUG.match(c["id"]) or c["id"] == "index":
            _fail(path, f"category {c!r} needs exactly id, title, description (id a slug, not 'index')")
        if c["id"] in cat_ids:
            _fail(path, f"duplicate category {c['id']!r}")
        cat_ids.add(c["id"])
    tools = {}
    for t in data.get("tools", []):
        where = f"tool {t.get('id', '?')!r}"
        unknown = set(t) - TOOL_KEYS
        if unknown:
            _fail(path, f"{where}: unknown key(s) {sorted(unknown)}")
        for key in REQUIRED:
            if not t.get(key):
                _fail(path, f"{where}: {key!r} is required")
        if not TOOL_ID.match(t["id"]) or t["id"] in tools:
            _fail(path, f"{where}: id must be a unique slug")
        if slugify(t["name"]) != t["id"]:
            _fail(path, f"{where}: id must be the heading anchor of the name ({slugify(t['name'])!r})")
        if t["category"] not in cat_ids:
            _fail(path, f"{where}: unknown category {t['category']!r}")
        if t["class"] not in policy.CLASSES:
            _fail(path, f"{where}: unknown class {t['class']!r}")
        if not set(t["platforms"]) <= PLATFORMS:
            _fail(path, f"{where}: platforms must be from {sorted(PLATFORMS)}")
        for key in ("docs", "repo", "install"):
            if key in t and not str(t[key]).startswith("https://"):
                _fail(path, f"{where}: {key} must be an https URL")
        for opt in t.get("options", []):
            if not (isinstance(opt, list) and len(opt) == 2 and all(isinstance(x, str) and x for x in opt)):
                _fail(path, f"{where}: options are [option, meaning] pairs")
        for ex in t.get("examples", []):
            cls = ex.get("class", t["class"])
            if set(ex) - {"code", "lang", "class", "note"} or not ex.get("code") or ex.get("lang") not in LANGS:
                _fail(path, f"{where}: examples need code and a lang from {sorted(LANGS)}")
            if cls not in policy.CLASSES or not policy.code_allowed(cls):
                _fail(path, f"{where}: example class {cls!r} may not hold commands (content policy)")
            if policy.sensitivity(cls) > policy.sensitivity(t["class"]):
                _fail(path, f"{where}: an example is more sensitive than the tool's class")
        tools[t["id"]] = t
    return Tools(cats, tools)


def pages(tools, nav_id, page_cls):
    """Page objects (bodies filled later by `fill`) for the generated category."""
    if not tools.tools:
        raise BuildError(f"_site.json: nav entry {nav_id!r} is generated from content/_tools.json, which has no tools")
    out = []
    index_cls = policy.most_sensitive([t["class"] for t in tools.tools.values()])
    out.append(page_cls("tools/index", "content/_tools.json", "content/_tools.json", {
        "title": "Security tools",
        "description": f"All {len(tools.tools)} tools named in the reference: purpose, platform, "
                       "official documentation and source, important options and defensive relevance.",
        "class": index_cls, "type": "reference"}, "", generated=True))
    for c in tools.categories:
        members = tools.in_category(c["id"])
        if not members:
            raise BuildError(f"content/_tools.json: category {c['id']!r} has no tools")
        out.append(page_cls("tools/" + c["id"], "content/_tools.json", "content/_tools.json", {
            "title": c["title"], "description": c["description"],
            "class": policy.most_sensitive([t["class"] for t in members]), "type": "reference"},
            "", generated=True))
    return out


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def _display(url):
    return re.sub(r"^https://", "", url).rstrip("/")


def _fence(lang, cls, code):
    return f"```{lang} class={cls}\n{code.rstrip()}\n```"


def fill(tools, site_pages, backlinks):
    """Write the Markdown body of every generated tool page."""
    cats = {c["id"]: c for c in tools.categories}
    index = site_pages["tools/index"]
    rows = ["| Tool | Category | Platforms | Class | Purpose |", "|---|---|---|---|---|"]
    for t in tools.tools.values():
        rows.append(f"| [{_cell(t['name'])}]({t['category']}.md#{t['id']}) | [{_cell(cats[t['category']]['title'])}]"
                    f"({t['category']}.md) | {', '.join(t['platforms'])} | {policy.short(t['class'])} | {_cell(t['purpose'])} |")
    index.body = "\n".join([
        "## How to read this reference", "",
        "Every tool named in the source notes or in the pages has an entry. Each entry gives the purpose, the "
        "platforms, the official documentation and source, the options this reference relies on, and what a "
        "defender sees when the tool is used. Usage examples are shown only for administration, defensive and "
        "read-only assessment use; tools that exist to steal credentials, bypass controls or run payloads are "
        "described without commands, as set out in the [content policy](../content-policy.md).",
        "",
        "> [!NOTE]",
        "> Options are listed only when they are documented by the tool's authors; the *Checked against* line "
        "of each entry names the document used. Tools change between versions, so confirm against the "
        "version you run.",
        "",
        "## Categories", "",
        *[f"- [{c['title']}]({c['id']}.md): {c['description']} ({len(tools.in_category(c['id']))} tools)"
          for c in tools.categories],
        "",
        "## All tools", "",
        *rows, ""])
    for c in tools.categories:
        page = site_pages["tools/" + c["id"]]
        parts = []
        for t in tools.in_category(c["id"]):
            parts += [f"## {t['name']}", "", t["purpose"], "",
                      "| Property | Value |", "|---|---|",
                      f"| Class | {policy.number(t['class'])}. {policy.label(t['class'])} |",
                      f"| Platforms | {', '.join(t['platforms'])} |",
                      f"| Documentation | [{_display(t['docs'])}]({t['docs']}) |"]
            if t.get("repo"):
                parts.append(f"| Source | [{_display(t['repo'])}]({t['repo']}) |")
            if t.get("install"):
                parts.append(f"| Installation | [{_display(t['install'])}]({t['install']}) |")
            parts.append(f"| Checked against | {_cell(t['checked'])} |")
            parts.append("")
            if t.get("options"):
                parts += ["**Important options**", "", "| Option | Meaning |", "|---|---|"]
                parts += [f"| `{_cell(o)}` | {_cell(m)} |" for o, m in t["options"]]
                parts.append("")
            if t.get("examples"):
                parts += ["**Safe usage**", ""]
                for ex in t["examples"]:
                    parts += [_fence(ex["lang"], ex.get("class", t["class"]), ex["code"]), ""]
                    if ex.get("note"):
                        parts += [ex["note"], ""]
            parts += [f"**Limitations.** {t['limitations']}", "", f"**Defensive relevance.** {t['defensive']}", ""]
            covered = sorted(backlinks.get(t["id"], []), key=lambda p: p.title)
            if covered:
                links = ", ".join(f"[{p.title}](../{p.id}.md)" for p in covered)
                parts += [f"**Covered in:** {links}", ""]
        page.body = "\n".join(parts)
