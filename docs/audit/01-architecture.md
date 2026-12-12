# Repository architecture report

- **Audited commit:** `7ff3ffe` (`main`, "ci: publish the site to GitHub Pages")
- **Date:** 2026-12-07
- **Method:** every tracked file was read in full; the Python tests (45) and the
  browser tests (19) were run before any change and all passed. Numbers below
  were measured, not estimated.

## What the repository is

A Markdown knowledge base under `content/` and a small Python static-site
generator under `tools/sitegen/` that turns it into a documentation site
published to GitHub Pages by `.github/workflows/pages.yml`.

| Area | Files | Lines | Notes |
|---|---:|---:|---|
| Generator (`tools/build.py`, `tools/sitegen/*.py`) | 9 | 886 | markdown-it-py, Pygments, Jinja2 |
| Templates (`theme/templates/**`) | 10 | 295 | Jinja2, autoescaped |
| Stylesheets (`theme/assets/css/*.css`) | 9 | 1,462 | custom properties in `tokens.css` |
| Scripts (`theme/assets/js/*.js`) | 6 | 1,107 | no framework, DOM APIs only |
| Content (`content/**/*.md`, `_site.json`) | 61 | 2,285 | 57 documentation pages + home |
| Python tests (`tests/*.py`) | 4 | 759 | `unittest` |
| Browser tests (`tests/e2e/run.js`) | 1 | 439 | Playwright + axe-core |
| CI (`.github/workflows/pages.yml`) | 1 | 69 | test, build, deploy to Pages |

## Build pipeline

```text
content/_site.json ─┐
content/**/*.md ────┼─> content.load()  ── manifest + front matter validation
                    │        │
                    │        v
                    │   markdown.render()  ── CommonMark, html disabled, GitHub ids,
                    │        │                  callouts, Pygments, link checking
                    │        v
                    │   gitinfo.file_dates()  ── "Updated" dates from git log
                    │        │
theme/templates ────┴─> Jinja2 render ─> site/*.html (relative URLs)
theme/assets ─────────> assets.write_assets() ─> fingerprinted site.css / site.js
                          search.build_index() ─> search-index.<hash>.js
```

### Modules

| Module | Responsibility | Assessment |
|---|---|---|
| `content.py` | Loads `_site.json` (nav, featured, sources) and every page; validates ids, front-matter keys, nav coverage, related links. | Sound. Strict validation stops the build on any inconsistency. Follows symlinks (see security report). |
| `frontmatter.py` | Strict YAML subset parser. | Sound; rejects anything ambiguous instead of guessing. |
| `markdown.py` | markdown-it-py with `html: False`; callouts from GitHub alert syntax; heading ids; link rewriting and checking; fenced code with a required language; search sections. | Sound. Raw HTML disabled, link schemes restricted to http(s)/mailto, images rejected. |
| `search.py` | Writes `window.OSR_SEARCH_INDEX={...}` so search works from `file://`. | Sound. Index covers page tops and h2/h3 sections, including code. |
| `assets.py` | Concatenates CSS/JS in a fixed order and fingerprints them. | Sound. |
| `gitinfo.py` | Page dates and build commit via `git` subprocess (argument list, no shell). | Sound. |
| `__init__.py` | Orchestrates the build, breadcrumbs, prev/next, home "recently updated". | `shutil.rmtree(out_dir)` deletes whatever `--out` names (see security report). |

### Front-matter schema (current)

`title`, `description` (required); `status` (`unverified` only); `origin`;
`related` (page ids); `sources` (keys into `_site.json`); `layout: home`
(home page only). No classification, no references other than tool sources,
no per-page record of where content came from beyond the free-text `origin`.

### Templates and front end

`base.html` (skip link, header, sidebar, main, footer, search dialog, live
region), `doc.html` (breadcrumbs, title, lead, status badges, table of
contents, body, section page list, related pages, tool sources, prev/next),
`home.html` (hero, search, category cards, featured rows, getting started),
`search.html`, `404.html`. JavaScript adds: collapsible sidebar groups and a
mobile drawer (`nav.js`), table-of-contents folding and section tracking
(`toc.js`), copy buttons (`copy.js`), keyboard reachability of scrolling
boxes (`overflow.js`), and search with a dialog, home-page box and results
page (`search.js`). All dynamic DOM is built with `textContent`/DOM methods.

## Strengths worth keeping

1. The generator is small, readable, and strict: broken links, anchors, missing
   nav entries, skipped heading levels and untagged code fences fail the build.
2. Output uses relative URLs and classic scripts, so it works from any static
   host and from disk.
3. Accessibility was designed in: landmarks, skip link, focus management,
   live regions, reduced motion, forced colours, axe-core in CI.
4. No third-party runtime resources: no CDN fonts, scripts or analytics.
5. Tests already cover links, anchors, reproducibility, contrast and layout.

## Limitations relevant to this overhaul

1. **No content classification** and no page structure contract, so the Phase 4
   and Phase 7 requirements have nowhere to live.
2. **No machine-readable provenance.** `origin:` is free text; nothing links a
   page to a source document section, so PDF traceability cannot be tested.
3. **No data-driven pages.** A tool reference with ~100 entries would have to be
   hand-written Markdown; a data file rendered by templates is safer and
   searchable.
4. **No redirects.** Reorganising content would break published URLs.
5. **Dark theme only.**
6. **Copy buttons on every block**, including offensive one-liners.

## Decision

Keep the generator and extend it (classification, provenance, structure
checks, tool data, redirects, theme switch). Replacing it with MkDocs or
Docusaurus is not justified: the current code is small, tested, has no
known defects, and its strictness is exactly what the traceability and safety
requirements need.
