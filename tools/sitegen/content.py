"""Load content/: the site manifest (_site.json) and every Markdown page.

All cross-checks between the manifest and the files happen here, so a typo in
a page id, a related link or a source key stops the build with a clear message.
"""
from datetime import date
import json
import os
import re
from dataclasses import dataclass, field

from . import catalog, frontmatter, policy
from .errors import BuildError

PAGE_KEYS = {"title", "description", "status", "origin", "related", "references", "layout", "class", "type"}
# Page ids become URLs and Git paths: lowercase words joined by hyphens, in folders.
PAGE_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)*$")
STATUSES = {"unverified", "needs-review", "verified", "deprecated"}
LIST_FIELDS = ("platform", "shell", "tools", "certifications", "attack")
PAGE_KEYS.update((*LIST_FIELDS, "domain", "difficulty", "last_verified", "evidence", "environment"))
# Only mappings with a maintained local reference are accepted.
ATTACK = {
    "T1059": "detection/attack-defense",
    "T1078": "detection/attack-defense",
    "T1098": "detection/account-changes",
    "T1021": "detection/attack-defense",
    "T1543.003": "detection/attack-defense",
}



@dataclass
class Category:
    id: str
    title: str
    page_ids: list
    pages: list = field(default_factory=list)
    index: "Page" = None
    generated: str = None  # "tools": pages made from content/_catalog

    @property
    def topics(self):
        """Pages other than the category's own overview page."""
        return [p for p in self.pages if p is not self.index]


@dataclass
class Page:
    id: str
    src: str
    rel_src: str
    meta: dict
    body: str
    category: Category = None
    # Filled by the Markdown renderer.
    html: str = ""
    headings: list = field(default_factory=list)
    sections: list = field(default_factory=list)
    ids: set = field(default_factory=set)
    review_count: int = 0
    # Filled by the build.
    updated: str = None
    prev: "Page" = None
    next: "Page" = None
    related: list = field(default_factory=list)
    references: list = field(default_factory=list)
    provenance: list = field(default_factory=list)
    tool_links: set = field(default_factory=set)
    code_classes: set = field(default_factory=set)
    generated: bool = False
    # Generated catalogue pages: hidden from the sidebar, shown under a parent page, tool data.
    nav_hidden: bool = False
    parent_id: str = None
    tool: dict = None
    tool_meta: dict = None
    wide: bool = False

    @property
    def title(self):
        return self.meta["title"]

    @property
    def description(self):
        return self.meta["description"]

    @property
    def status(self):
        return self.meta.get("status")

    @property
    def cls(self):
        return self.meta.get("class")

    @property
    def cls_number(self):
        return policy.number(self.cls) if self.cls else None

    @property
    def cls_label(self):
        return policy.label(self.cls) if self.cls else None

    @property
    def type(self):
        if self.id == "index":
            return "home"
        if "type" in self.meta:
            return self.meta["type"]
        return "overview" if self.id.endswith("/index") else "topic"

    @property
    def is_home(self):
        return self.id == "index"

    @property
    def is_category_index(self):
        return self.category is not None and self.category.index is self

    @property
    def nav_title(self):
        if self.generated:
            return self.title
        return "Overview" if self.is_category_index else self.title

    @property
    def url(self):
        """Path of the generated HTML file, relative to the site root."""
        return self.id + ".html"

    @property
    def toc(self):
        return [h for h in self.headings if h["level"] in (2, 3)]


@dataclass
class Site:
    title: str
    repo_url: str
    categories: list
    featured: list
    references: dict
    pages: dict  # id -> Page, in navigation order (home last)
    resources: list = field(default_factory=list)
    tools: object = None
    redirects: dict = field(default_factory=dict)

    @property
    def home(self):
        return self.pages["index"]

    def ordered(self):
        """Documentation pages in reading order (the home page excluded)."""
        return [p for c in self.categories for p in c.pages]


def _require(cond, message):
    if not cond:
        raise BuildError(message)


def _read_json(path, required=True):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        if required:
            raise BuildError(f"{path}: missing") from None
        return None
    except json.JSONDecodeError as exc:
        raise BuildError(f"{path}: invalid JSON ({exc})") from None


def _load_manifest(path):
    data = _read_json(path)
    _require(isinstance(data.get("title"), str) and data["title"], f"{path}: 'title' is required")
    _require(isinstance(data.get("nav"), list) and data["nav"], f"{path}: 'nav' must be a non-empty list")
    categories, seen = [], set()
    for entry in data["nav"]:
        cid, title, pages = entry.get("id"), entry.get("title"), entry.get("pages")
        _require(isinstance(cid, str) and isinstance(title, str), f"{path}: nav entries need 'id' and 'title'")
        _require(cid not in seen, f"{path}: duplicate nav id {cid!r}")
        seen.add(cid)
        if entry.get("generated") is not None:
            _require(entry["generated"] == "tools" and pages is None,
                     f"{path}: nav entry {cid!r}: 'generated' must be \"tools\" and the entry has no 'pages'")
            categories.append(Category(cid, title, [], generated="tools"))
            continue
        _require(isinstance(pages, list) and pages and all(isinstance(p, str) for p in pages),
                 f"{path}: nav entry {cid!r} needs a non-empty 'pages' list")
        categories.append(Category(cid, title, pages))
    return data, categories


def _load_references(path):
    refs = _read_json(path)
    _require(isinstance(refs, dict), f"{path}: expected an object of reference entries")
    for key, ref in refs.items():
        _require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key), f"{path}: bad reference key {key!r}")
        _require(isinstance(ref, dict) and ref.get("title") and str(ref.get("url", "")).startswith("https://"),
                 f"{path}: reference {key!r} needs a title and an https url")
        unknown = set(ref) - {"title", "url", "publisher"}
        _require(not unknown, f"{path}: reference {key!r} has unknown key(s) {sorted(unknown)}")
    return refs


def _validate_meta(page, references):
    where = page.rel_src
    unknown = set(page.meta) - PAGE_KEYS
    _require(not unknown, f"{where}: unknown front matter key(s): {', '.join(sorted(unknown))}")
    for key in ("title", "description"):
        _require(isinstance(page.meta.get(key), str) and page.meta[key].strip(), f"{where}: '{key}' is required")
    for key in LIST_FIELDS:
        if key in page.meta:
            items = page.meta[key]
            _require(isinstance(items, list) and items and all(isinstance(v, str) and v.strip() for v in items),
                     f"{where}: {key} needs a non-empty list of strings")
    for technique in page.meta.get("attack", []):
        _require(technique in ATTACK, f"{where}: unknown ATT&CK mapping {technique}")
    for key in ("domain", "environment", "evidence"):
        if key in page.meta:
            _require(isinstance(page.meta[key], str) and page.meta[key].strip(), f"{where}: empty {key}")
    if "difficulty" in page.meta:
        _require(page.meta["difficulty"] in ("foundational", "intermediate", "advanced"),
                 f"{where}: invalid difficulty")
    status = page.meta.get("status")
    if status is not None:
        _require(isinstance(status, str) and status in STATUSES, f"{where}: invalid status {status!r}")
    if "last_verified" in page.meta:
        value = page.meta["last_verified"]
        try:
            valid = date.fromisoformat(value).isoformat() == value
        except (TypeError, ValueError):
            valid = False
        _require(valid, f"{where}: last_verified requires an ISO calendar date")
    if status == "verified":
        for key in ("last_verified", "environment", "evidence", "references"):
            _require(page.meta.get(key), f"{where}: verified status requires {key}")
    if "layout" in page.meta:
        _require(page.id == "index" and page.meta["layout"] == "home",
                 f"{where}: 'layout: home' is only valid in content/index.md")
    if page.id == "index":
        _require("class" not in page.meta and "type" not in page.meta,
                 f"{where}: the home page takes no 'class' or 'type'")
    else:
        if "type" in page.meta:
            _require(page.meta["type"] in policy.PAGE_TYPES,
                     f"{where}: type must be one of {sorted(policy.PAGE_TYPES)}")
        if page.type == "guide":
            # Guides document the project itself; they hold no technical entries.
            _require("class" not in page.meta, f"{where}: guide pages take no 'class'")
        else:
            _require(page.meta.get("class") in policy.CLASSES,
                     f"{where}: 'class' is required, one of {', '.join(policy.CLASSES)}")
    for key in ("related", "references"):
        value = page.meta.get(key, [])
        _require(isinstance(value, list), f"{where}: '{key}' must be a list")
    for key in page.meta.get("references", []):
        _require(key in references, f"{where}: unknown reference {key!r} (define it in content/_references.json)")
    if page.type == "topic":
        _require(page.meta.get("references"), f"{where}: topic pages need at least one entry in 'references'")
        _require(page.meta.get("related"), f"{where}: topic pages need at least one entry in 'related'")


def load(content_dir):
    manifest_path = os.path.join(content_dir, "_site.json")
    data, categories = _load_manifest(manifest_path)
    references = _load_references(os.path.join(content_dir, "_references.json"))
    tools = catalog.load(content_dir, references)
    redirects = _read_json(os.path.join(content_dir, "_redirects.json"), required=False) or {}

    pages = {}
    for dirpath, dirnames, filenames in os.walk(content_dir):
        dirnames.sort()
        for name in dirnames + filenames:
            # A link could pull files from outside content/ into the public site.
            _require(not os.path.islink(os.path.join(dirpath, name)),
                     f"{os.path.relpath(os.path.join(dirpath, name), content_dir)}: symbolic links are not allowed in content/")
        for name in sorted(filenames):
            if not name.endswith(".md"):
                continue
            src = os.path.join(dirpath, name)
            rel = os.path.relpath(src, content_dir).replace(os.sep, "/")
            pid = rel[:-3]
            _require(PAGE_ID.match(pid), f"content/{rel}: file and folder names must be lowercase "
                     "words joined by hyphens (for example 'file-transfer.md')")
            with open(src, encoding="utf-8") as f:
                meta, body = frontmatter.split(f.read(), "content/" + rel)
            page = Page(pid, src, "content/" + rel, meta, body)
            _validate_meta(page, references)
            pages[pid] = page

    for cat in categories:
        if cat.generated == "tools":
            for page in catalog.pages(tools, cat.id, Page):
                _require(page.id not in pages, f"content/{page.id}.md clashes with a generated tool page")
                pages[page.id] = page
                cat.page_ids.append(page.id)

    _require("index" in pages, "content/index.md (the home page) is missing")

    placed = {}
    for cat in categories:
        for pid in cat.page_ids:
            _require(pid in pages, f"_site.json: nav entry {cat.id!r} lists {pid!r}, but content/{pid}.md does not exist")
            _require(pid != "index", "_site.json: the home page must not be listed in nav")
            _require(pid not in placed, f"_site.json: {pid!r} is listed twice (in {placed.get(pid)!r} and {cat.id!r})")
            placed[pid] = cat.id
            page = pages[pid]
            page.category = cat
            cat.pages.append(page)
            if pid.endswith("/index"):
                _require(pid == cat.page_ids[0], f"_site.json: {pid!r} must be the first page of {cat.id!r}")
                cat.index = page
    orphans = sorted(set(pages) - set(placed) - {"index"})
    _require(not orphans, "pages missing from _site.json nav: " + ", ".join(orphans))

    for pid in data.get("featured", []):
        _require(pid in placed, f"_site.json: featured page {pid!r} is not in nav")

    for old, new in redirects.items():
        _require(PAGE_ID.match(old) and old not in pages, f"_redirects.json: {old!r} must be a free page id")
        _require(new.partition("#")[0] in placed, f"_redirects.json: {old!r} points to unknown page {new!r}")

    for pid in data.get("resources", []):
        _require(pid in references, f"_site.json: resource {pid!r} is not in _references.json")

    for page in pages.values():
        for technique in page.meta.get("attack", []):
            _require(ATTACK[technique] in pages, f"{page.rel_src}: missing mapping page for {technique}")
        for rid in page.meta.get("related", []):
            _require(rid in pages and rid != "index", f"{page.rel_src}: related page {rid!r} does not exist")
            _require(rid != page.id, f"{page.rel_src}: a page cannot be related to itself")

    ordered = {p.id: p for c in categories for p in c.pages}
    ordered["index"] = pages["index"]
    return Site(
        title=data["title"],
        repo_url=data.get("repo_url", ""),
        categories=categories,
        featured=[ordered[pid] for pid in data.get("featured", [])],
        references=references,
        pages=ordered,
        resources=[references[k] for k in data.get("resources", [])],
        tools=tools,
        redirects=redirects,
    )
