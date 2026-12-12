# Layouts — OffSec Reference

Server-rendered Jinja2 templates (Python `tools/sitegen`, Jinja2 engine). No client framework; every page is static HTML plus a handful of small vanilla-JS enhancers (`theme/assets/js/*.js`: nav drawer/collapse, search, table-of-contents scrollspy, copy-to-clipboard, overflow-scroll affordance, sortable tables). These five partials, plus `base.html`, appear on every page via `{% extends "base.html" %}` and `{% include %}` / macro import.

## `theme/templates/base.html`
Root HTML shell: head, meta, asset links, header/sidebar/footer includes, main content block.

```html
<!doctype html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{{ csp }}">
<meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ page_title }}</title>
<meta name="description" content="{{ meta_description }}">
<meta name="color-scheme" content="dark light">
<meta name="theme-color" content="#0b1220">
<link rel="icon" href="{{ href(assets.favicon) }}" type="image/svg+xml">
<link rel="stylesheet" href="{{ href(assets.css) }}">
<script>{{ theme_script | safe }}</script>
<script src="{{ href(assets.js) }}" defer data-root="{{ root }}" data-search-index="{{ href(assets.search_index) }}"></script>
<script src="{{ href(assets.icons) }}" defer></script>
</head>
<body class="layout-{{ layout }}">
<a class="skip-link" href="#osr-main">Skip to content</a>
{% include "partials/header.html" %}
<div class="shell">
{% include "partials/sidebar.html" %}
<main id="osr-main" class="main" tabindex="-1">
{% block main %}{% endblock %}
</main>
</div>
{% include "partials/footer.html" %}
{% include "partials/search-dialog.html" %}
<div id="osr-live" class="visually-hidden" aria-live="polite" aria-atomic="true"></div>
</body>
</html>
```

## `theme/templates/partials/header.html`
Top site header: logo, primary nav links (Reference / Learning paths / Tools), search trigger, mobile nav toggle.

```html
{% from "partials/icons.html" import icon %}
<header class="site-header">
<div class="header-inner">
<button type="button" class="icon-button nav-open" id="osr-nav-toggle" aria-controls="osr-sidebar" aria-expanded="false" aria-label="Menu" hidden>{{ icon("menu", 18) }}</button>
<a class="brand" href="{{ href('index.html') }}"{% if layout == "home" %} aria-current="page"{% endif %}>
<svg class="brand-mark" viewBox="0 0 20 20" width="20" height="20" aria-hidden="true" focusable="false"><rect x="0.75" y="0.75" width="18.5" height="18.5" rx="4" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M5.5 7 8.5 10 5.5 13M10.5 13.25h4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
<span class="brand-name">OffSec Reference</span>
</a>
<nav class="header-links" aria-label="Primary">
<a href="{{ href('index.html') }}#osr-home-categories">Reference</a>
<a href="{{ href(site.pages['learning/index']) }}">Learning paths</a>
<a href="{{ href(site.pages['catalog/tools']) }}">Tools</a>
</nav>
<div class="header-actions">
<button type="button" class="search-trigger" aria-haspopup="dialog" aria-controls="osr-search" aria-keyshortcuts="/ Control+K Meta+K" hidden>
{{ icon("search") }}<span class="search-trigger-label">Search</span><kbd class="search-trigger-key" aria-hidden="true">/</kbd>
</button>
</div>
</div>
</header>
```

## `theme/templates/partials/sidebar.html`
Left sidebar: collapsible category groups with per-category icon, nav links, current-page highlight. Rendered on every doc page (not the home page).

```html
{% from "partials/icons.html" import icon %}
<div class="sidebar" id="osr-sidebar">
<div class="sidebar-head">
<span class="sidebar-label">Contents</span>
<button type="button" class="icon-button sidebar-close" data-nav-close aria-label="Close menu" hidden>{{ icon("close", 18) }}</button>
</div>
<nav class="nav" aria-label="Documentation">
{# Only 8 glyphs are bundled (see theme/assets/vendor/lucide.min.js); reuse them by theme. #}
{% set category_icons = {
  'start': 'book-open', 'information-gathering': 'search', 'network': 'network',
  'linux-privilege-escalation': 'terminal', 'windows-privilege-escalation': 'key-round',
  'active-directory': 'network', 'tunneling-and-pivoting': 'network', 'post-exploitation': 'shield',
  'windows': 'server', 'cloud': 'server', 'detection': 'shield', 'learning': 'award',
  'catalog': 'terminal', 'web': 'key-round', 'tools': 'terminal',
  'web-security': 'search', 'initial-access': 'key-round', 'defense-evasion': 'shield',
  'credentials': 'key-round', 'linux-security': 'terminal', 'windows-security': 'server',
  'privilege-escalation': 'terminal', 'database-security': 'server',
  'exercises': 'book-open', 'reporting': 'book-open', 'about': 'book-open'
} %}
{% for cat in site.categories %}
{% set is_current = page is not none and page.category is not none and page.category.id == cat.id %}
<div class="nav-group"{% if is_current %} data-current{% endif %}>
<p class="nav-group-title" data-section-icon="{{ category_icons.get(cat.id, 'book-open') }}" id="osr-nav-{{ cat.id }}">{{ cat.title }}</p>
<ul class="nav-list" id="osr-nav-list-{{ cat.id }}" aria-labelledby="osr-nav-{{ cat.id }}">
{% for p in cat.pages if not p.nav_hidden %}
<li><a class="nav-link" href="{{ href(p) }}"{% if page is not none and p.id == page.id %} aria-current="page"{% endif %}>{{ p.nav_title }}</a></li>
{% endfor %}
</ul>
</div>
{% endfor %}
</nav>
</div>
<div class="nav-backdrop" data-nav-close hidden></div>
```

## `theme/templates/partials/footer.html`
Site footer: brand name, scope/authorization notice, secondary link list.

```html
<footer class="site-footer">
<div class="footer-inner">
<div class="footer-about">
<p class="footer-title">OffSec Reference</p>
<p class="footer-note">For authorized testing, labs and study only. Read the <a href="{{ href(site.pages['getting-started']) }}">scope statement</a> before using any command.</p>
</div>
<nav class="footer-nav" aria-label="Footer">
<ul>
<li><a href="{{ href(site.pages['getting-started']) }}">Getting started</a></li>
{% if 'contributing' in site.pages %}<li><a href="{{ href(site.pages['contributing']) }}">Contributing</a></li>{% endif %}
<li><a href="{{ href(site.pages['learning/index']) }}">Learning paths</a></li>
<li><a href="{{ href(site.pages['catalog/tools']) }}">Tools</a></li>
<li><a href="{{ href('search.html') }}">Search</a></li>
{% if site.repo_url %}<li><a href="{{ site.repo_url }}">Source repository</a></li>{% endif %}
</ul>
</nav>
{% if build %}
<p class="build-info">Built from commit <code>{{ build.commit }}</code> of {{ build.date | human_date }}{% if build.dirty %}, with uncommitted changes{% endif %}.</p>
{% endif %}
</div>
</footer>
```

## `theme/templates/partials/search-dialog.html`
Command-palette style search overlay/dialog markup (JS-driven, see theme/assets/js/search.js).

```html
{% from "partials/icons.html" import icon %}
<dialog class="search-dialog" id="osr-search" aria-label="Search the reference">
<div class="search-panel">
<div class="search-field">
{{ icon("search", 18) }}
<label class="visually-hidden" for="osr-search-input">Search titles, headings and commands</label>
<input class="search-input" id="osr-search-input" type="search" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="osr-search-results" aria-describedby="osr-search-keys" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Search commands, tools, techniques" enterkeyhint="go">
<button type="button" class="search-close" data-search-close>Esc<span class="visually-hidden"> — close search</span></button>
</div>
<div class="search-body">
<p class="search-status" data-search-status></p>
<div class="search-results" id="osr-search-results" role="listbox" aria-label="Search results"></div>
</div>
<p class="visually-hidden" data-search-live aria-live="polite" aria-atomic="true"></p>
<p class="search-keys" id="osr-search-keys"><kbd>↑</kbd> <kbd>↓</kbd> to move, <kbd>Enter</kbd> to open, <kbd>Esc</kbd> to close</p>
</div>
</dialog>
```

## `theme/templates/partials/icons.html`
Jinja macro `icon(name, size)` emitting hand-authored inline SVGs for a small fixed icon set (menu, close, search, chevron, arrows, external, clock, flag, shield, sun, moon, filter, book). Distinct from the Lucide-based category icons used in sidebar.html/home.html.

```html
{# Inline SVG icons. Decorative: always aria-hidden; the control carries the name. #}
{% macro icon(name, size=16) -%}
<svg class="icon icon-{{ name }}" viewBox="0 0 16 16" width="{{ size }}" height="{{ size }}" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
{%- if name == "menu" %}<path d="M2.5 4h11M2.5 8h11M2.5 12h11"/>
{%- elif name == "close" %}<path d="M3.5 3.5l9 9M12.5 3.5l-9 9"/>
{%- elif name == "search" %}<circle cx="7" cy="7" r="4.25"/><path d="M10.25 10.25 13.5 13.5"/>
{%- elif name == "chevron" %}<path d="M6 3.75 10.25 8 6 12.25"/>
{%- elif name == "arrow-left" %}<path d="M13 8H3.5M7.25 4 3.25 8l4 4"/>
{%- elif name == "arrow-right" %}<path d="M3 8h9.5M8.75 4l4 4-4 4"/>
{%- elif name == "external" %}<path d="M9.5 2.75h3.75V6.5M13 3 7.5 8.5"/><path d="M11.5 9.5v3.25a.5.5 0 0 1-.5.5H3.25a.5.5 0 0 1-.5-.5V5a.5.5 0 0 1 .5-.5H6.5"/>
{%- elif name == "clock" %}<circle cx="8" cy="8" r="5.75"/><path d="M8 5v3.25l2 1.25"/>
{%- elif name == "flag" %}<path d="M3.5 14V2.75M3.5 3h8l-1.75 3 1.75 3h-8"/>
{%- elif name == "shield" %}<path d="M8 1.75 13.25 3.75v4c0 3.1-2.2 5.4-5.25 6.5C4.95 13.15 2.75 10.85 2.75 7.75v-4z"/>
{%- elif name == "sun" %}<circle cx="8" cy="8" r="2.75"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.06 1.06M11.54 11.54l1.06 1.06M3.4 12.6l1.06-1.06M11.54 4.46l1.06-1.06"/>
{%- elif name == "moon" %}<path d="M13.25 9.5A5.5 5.5 0 0 1 6.5 2.75a5.5 5.5 0 1 0 6.75 6.75z"/>
{%- elif name == "filter" %}<path d="M2.5 3.5h11L9.25 8.5v4l-2.5 1.25V8.5z"/>
{%- elif name == "book" %}<path d="M2.75 3.25h3.5A1.75 1.75 0 0 1 8 5v8a1.5 1.5 0 0 0-1.5-1.5H2.75zM13.25 3.25h-3.5A1.75 1.75 0 0 0 8 5v8a1.5 1.5 0 0 1 1.5-1.5h3.75z"/>
{%- endif %}</svg>
{%- endmacro %}
```
