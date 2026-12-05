"""offsec-reference static site generator.

    build(root, out_dir) -> Site

Reads content/ and theme/ under `root`, writes the site to `out_dir`.
Raises BuildError for any content problem (broken link, unknown language id,
missing page in the nav, ...), so a broken site is never written silently.
"""
import datetime
import os
import shutil

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from . import assets, content, gitinfo, markdown, search
from .errors import BuildError

__all__ = ["build", "BuildError"]


def _human_date(iso):
    if not iso:
        return ""
    d = datetime.date.fromisoformat(iso[:10])
    return f"{d.day} {d.strftime('%b')} {d.year}"


def _display_url(url):
    for prefix in ("https://", "http://"):
        if url.startswith(prefix):
            url = url[len(prefix):]
    return url.rstrip("/")


def _jinja(theme_dir):
    env = Environment(
        loader=FileSystemLoader(os.path.join(theme_dir, "templates")),
        autoescape=select_autoescape(["html"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["human_date"] = _human_date
    env.filters["display_url"] = _display_url
    return env


def _crumbs(site, page):
    crumbs = [{"title": "Home", "url": "index.html"}]
    cat = page.category
    if cat is not None:
        if cat.index is not None and cat.index is not page:
            crumbs.append({"title": cat.title, "url": cat.index.url})
        elif cat.index is None:
            crumbs.append({"title": cat.title, "url": None})
    crumbs.append({"title": page.nav_title if page.is_category_index else page.title, "url": None})
    if page.is_category_index:
        crumbs[-1]["title"] = cat.title
    return crumbs


def _link_pages(site):
    ordered = site.ordered()
    for i, page in enumerate(ordered):
        page.prev = ordered[i - 1] if i > 0 else None
        page.next = ordered[i + 1] if i + 1 < len(ordered) else None
    for page in site.pages.values():
        page.related = [site.pages[rid] for rid in page.meta.get("related", [])]
        page.sources = [site.sources[key] for key in page.meta.get("sources", [])]


def _recent(site, limit=6):
    """Most recently changed pages, or [] when Git gives fewer than two distinct dates."""
    dated = [p for p in site.ordered() if p.updated]
    if len({p.updated for p in dated}) < 2:
        return []
    order = {p.id: i for i, p in enumerate(site.ordered())}
    return sorted(dated, key=lambda p: (p.updated, -order[p.id]), reverse=True)[:limit]


def build(root, out_dir, base_path="/"):
    content_dir = os.path.join(root, "content")
    theme_dir = os.path.join(root, "theme")
    site = content.load(content_dir)

    # Markdown, then cross-page anchor checks (all ids are known only afterwards).
    checks = []
    for page in site.pages.values():
        checks.extend((page, *c) for c in markdown.render(page, site.pages))
    for page, target_id, fragment, line in checks:
        if fragment not in site.pages[target_id].ids:
            raise BuildError(f"{page.rel_src}:{line}: link to missing anchor #{fragment} "
                             f"on content/{target_id}.md")

    dates = gitinfo.file_dates(root)
    for page in site.pages.values():
        page.updated = dates.get(page.rel_src)
    _link_pages(site)

    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    urls = assets.write_assets(theme_dir, out_dir, search.build_index(site))
    env = _jinja(theme_dir)
    build_info = gitinfo.build_info(root)
    topic_categories = [c for c in site.categories if c.index is not None]

    def render(template, url, layout, page=None, title=None, description=None, absolute=False, **extra):
        def href(target):
            target_url = target.url if isinstance(target, content.Page) else target
            if absolute:
                return base_path.rstrip("/") + "/" + target_url
            return markdown.rel_url(url, target_url)

        depth = url.count("/")
        html = env.get_template(template).render(
            site=site, page=page, layout=layout, href=href, assets=urls, build=build_info,
            root="../" * depth if not absolute else base_path.rstrip("/") + "/",
            page_title=title, meta_description=description,
            crumbs=_crumbs(site, page) if page is not None and not page.is_home else [],
            topic_categories=topic_categories, **extra)
        path = os.path.join(out_dir, url)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)

    home = site.home
    render("home.html", "index.html", "home", home, title=f"{site.title} — offensive security command reference",
           description=home.description, recent=_recent(site),
           doc_count=sum(len(c.pages) for c in topic_categories))
    for page in site.ordered():
        parts = [page.title] + ([page.category.title] if page.category and not page.is_category_index else [])
        render("doc.html", page.url, "doc", page, title=" · ".join(parts + [site.title]),
               description=page.description)
    render("search.html", "search.html", "search", None, title=f"Search · {site.title}",
           description=f"Search every title, heading and command in {site.title}.")
    render("404.html", "404.html", "notfound", None, title=f"Page not found · {site.title}",
           description="Page not found.", absolute=True)
    return site
