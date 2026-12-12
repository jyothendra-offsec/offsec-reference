# Pages — dependency trees

Five page templates total (see `routes.md`). Each is server-rendered with
`site`, `page`, `href()`, `assets` (fingerprinted CSS/JS/font URLs) and a few
page-specific extras passed in from `tools/sitegen/__init__.py:build()`.
CSS/JS are bundled once per build (not per page) — see the bundle order in
`tools/sitegen/assets.py` (`CSS` / `JS` lists); every page below loads the
*same* single `assets.css` / `assets.js` bundle, so "dependencies" here mean
"which parts of that shared bundle this page actually uses", not separate
per-page files.

## `index.html` (Home page)
Entry: `theme/templates/home.html`
Dependencies:
- `theme/templates/base.html` (extends)
  - `theme/templates/partials/header.html`
  - `theme/templates/partials/footer.html`
  - (no sidebar on the home page — `base.html` renders `page.wide`/home layout without it)
- `theme/templates/partials/icons.html` (`icon()` macro — arrow-right, search icons)
- CSS: `tokens.css`, `base.css`, `layout.css`, `components.css`, `home.css`
- JS: `core.js` (theme/store helpers), `search.js` (home search box), `nav.js` (header nav only — sidebar code is a no-op here)
- Data passed in: `recent` (git-history-derived "recently updated" list), `doc_count`, `site.categories`, `site.tools` (for the tool-catalogue promo card), `site.featured`

## A topic page, e.g. `tools/nmap.html` or `information-gathering/network-scanning.html` (doc.html)
Entry: `theme/templates/doc.html`
Dependencies:
- `theme/templates/base.html` (extends)
  - `theme/templates/partials/header.html`
  - `theme/templates/partials/sidebar.html` (full category nav, current page highlighted)
  - `theme/templates/partials/footer.html`
- `theme/templates/partials/icons.html` (`icon()` macro — shield/flag/clock/chevron/external)
- CSS: `tokens.css`, `base.css`, `layout.css`, `components.css`, `prose.css`, `code.css`, `catalog.css` (only exercised when `page.tool_meta` is set), `search.css` (dialog, hidden until opened)
- JS: `core.js`, `nav.js` (sidebar collapse/current-group reveal), `toc.js` (scrollspy for the right-hand "On this page" rail), `copy.js` (code-block copy button), `tables.js` (sortable flag-reference table), `overflow.js` (horizontal-scroll affordance on wide tables/code), `search.js`
- Rendered sections (in order): breadcrumbs → title/description/badges (`doc-meta`: class badge, status badge, review-count badge, "last verified" line) → optional TOC/tool-meta aside → body (`page.html`, the rendered Markdown) → prev/next page nav
- For a **tool** page specifically, body also includes: overview, command list (each a `code.css` terminal block with per-command verification badge), input/output table, workflow, troubleshooting, limitations, detection & defence, related tools, resources, then the full flag-reference table (`catalog.css`)

## `search.html`
Entry: `theme/templates/search.html` (13 lines — mostly a shell; the actual UI is `partials/search-dialog.html`'s markup plus `search.js` driving it against a prebuilt JSON index, `assets.search_index`)
Dependencies: `base.html`, header, footer, `search-dialog.html` partial, `search.css`, `search.js`, `core.js`

## `404.html`
Entry: `theme/templates/404.html` (13 lines, static copy + a link home). `base.html`, header, footer only.

## `redirect.html`
Entry: `theme/templates/redirect.html` (20 lines: meta-refresh + a manual link, for pages moved via `content/_redirects.json`). `base.html`, header, footer only.
