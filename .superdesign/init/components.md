# Components — OffSec Reference

No component framework (no React/Vue/web components) — every component below is a CSS class contract applied to server-rendered HTML from Jinja templates. `components.css` loads globally; `code.css`, `catalog.css`, `search.css` are feature-specific bundles (see `tools/sitegen/assets.py` `CSS` list for load order — tokens.css first, then base/layout/components, then the feature sheets, print.css last).

## Representative markup (from theme/templates/doc.html)
```html
<ul class="doc-meta">
<li><a class="badge badge-class badge-class-sensitive" href="...">{{ icon("shield", 14) }}Sensitive</a></li>
<li><a class="badge badge-unverified" href="...">Unverified</a></li>
<li><a class="badge badge-review" href="#osr-review-1">{{ icon("flag", 14) }}2 notes need review</a></li>
</ul>
<section class="tool-meta" aria-labelledby="osr-tool-meta">
<h2 class="tool-meta-title" id="osr-tool-meta">Tool details</h2>
<dl>...<span class="badge badge-status badge-status-verified">Verified</span>...</dl>
</section>
```

## `theme/assets/css/components.css`
General components: badges, buttons, callouts (note/tip/important/warning/caution), breadcrumbs, TOC, prev/next page nav, prompt lists.

```css
/* ---------- Breadcrumbs ---------- */
.breadcrumbs ol {
  display: flex;
  flex-wrap: wrap;
  margin: 0 0 var(--space-4);
  padding: 0;
  list-style: none;
  color: var(--color-text-subtle);
  font-size: var(--text-sm);
}
.breadcrumbs li { display: inline-flex; align-items: center; min-width: 0; }
.breadcrumbs a { color: var(--color-text-muted); text-decoration: none; }
.breadcrumbs a:hover { color: var(--color-heading); text-decoration: underline; }
.crumb-sep { margin: 0 var(--space-2); color: var(--color-border-strong); }
.breadcrumbs [aria-current="page"] { color: var(--color-text-subtle); }

/* ---------- Page header ---------- */
.doc-header { margin-bottom: var(--space-6); }
.doc-header h1 {
  font-size: var(--text-2xl);
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
}
.doc-lead {
  max-width: 44rem;
  margin-top: var(--space-3);
  color: var(--color-text-muted);
  font-size: var(--text-lg);
  line-height: var(--leading-snug);
}
.doc-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-3);
  margin-top: var(--space-4);
  padding: 0;
  list-style: none;
  color: var(--color-text-subtle);
  font-size: var(--text-sm);
}
.doc-updated { display: inline-flex; align-items: center; gap: 0.375rem; }

@media (min-width: 768px) {
  .doc-header h1 { font-size: var(--text-3xl); }
}

/* ---------- Badges ---------- */
.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.125rem 0.625rem;
  border: 1px solid var(--color-border-strong);
  border-radius: 999px;
  background: var(--color-surface);
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  line-height: 1.5;
  text-decoration: none;
}
a.badge:hover { border-color: var(--color-text-subtle); color: var(--color-heading); }
.badge-unverified::before {
  content: "";
  width: 0.4375rem;
  height: 0.4375rem;
  border: 1.5px solid currentColor;
  border-radius: 50%;
}
.badge-review { background: var(--color-warning-bg); border-color: var(--color-warning-border); color: var(--color-warning); }
a.badge-review:hover { border-color: var(--color-warning); color: var(--color-warning); }

/* ---------- Table of contents ---------- */
.doc-toc { margin-bottom: var(--space-6); }
.toc {
  padding: var(--space-3) var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  background: var(--color-surface);
}
.toc-title {
  color: var(--color-text-subtle);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
/* Folded table of contents: the button covers the panel's whole top row, so
   the tap target is the full width and 2.5rem tall (WCAG 2.5.8 asks for 24px). */
.toc-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: calc(100% + 2 * var(--space-4));
  min-height: 2.5rem;
  margin: calc(var(--space-3) * -1) calc(var(--space-4) * -1);
  padding: 0 var(--space-4);
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  letter-spacing: inherit;
  text-transform: inherit;
}
.toc-toggle .icon { transition: transform var(--duration-fast) var(--ease); }
.toc-toggle[aria-expanded="true"] { margin-bottom: 0; }  /* keep it clear of the first link */
.toc-toggle[aria-expanded="true"] .icon { transform: rotate(90deg); }
.toc-list {
  margin: var(--space-2) 0 0;
  padding: 0;
  list-style: none;
  font-size: var(--text-sm);
  line-height: var(--leading-snug);
}
.toc-item a {
  display: block;
  padding: 0.25rem 0 0.25rem var(--space-3);
  border-left: 2px solid var(--color-border);
  color: var(--color-text-muted);
  text-decoration: none;
}
.toc-item a:hover { color: var(--color-heading); }
.toc-level-3 a { padding-left: var(--space-6); font-size: 0.8125rem; }
.toc-item a.is-active {
  border-left-color: var(--color-accent);
  color: var(--color-accent-strong);
}

@media (min-width: 1280px) {
  .doc-toc { margin-bottom: 0; }
  .toc { padding: 0; border: 0; background: none; }
}

/* ---------- Callouts (GitHub alert syntax) ---------- */
.callout {
  --callout-color: var(--color-note);
  --callout-bg: var(--color-note-bg);
  --callout-border: var(--color-note-border);
  margin: var(--space-5) 0;
  padding: var(--space-3) var(--space-4);
  border: 1px solid var(--callout-border);
  border-left: 3px solid var(--callout-color);
  border-radius: var(--radius);
  background: var(--callout-bg);
}
.callout > :last-child { margin-bottom: 0; }
.callout-title {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin: 0 0 var(--space-1);
  color: var(--callout-color);
  font-size: var(--text-sm);
  font-weight: var(--weight-semibold);
  letter-spacing: 0.01em;
}
.callout-tip { --callout-color: var(--color-tip); --callout-bg: var(--color-tip-bg); --callout-border: var(--color-tip-border); }
.callout-important { --callout-color: var(--color-important); --callout-bg: var(--color-important-bg); --callout-border: var(--color-important-border); }
.callout-warning,
.callout-review { --callout-color: var(--color-warning); --callout-bg: var(--color-warning-bg); --callout-border: var(--color-warning-border); }
.callout-caution { --callout-color: var(--color-caution); --callout-bg: var(--color-caution-bg); --callout-border: var(--color-caution-border); }

/* ---------- Lists of pages and links ---------- */
.doc-footer { margin-top: var(--space-12); }
.doc-section + .doc-section { margin-top: var(--space-10); }
.doc-section > h2 {
  margin-bottom: var(--space-4);
  font-size: var(--text-lg);
}

.page-list {
  display: grid;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
.page-list-link {
  display: block;
  padding: var(--space-3) var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  background: var(--color-surface);
  text-decoration: none;
  transition: border-color var(--duration-fast) var(--ease), background var(--duration-fast) var(--ease);
}
.page-list-link:hover { border-color: var(--color-accent-border); background: var(--color-surface-2); }
.page-list-title { display: block; color: var(--color-heading); font-weight: var(--weight-semibold); }
.page-list-link:hover .page-list-title { color: var(--color-accent-strong); }
.page-list-desc { display: block; margin-top: 0.125rem; color: var(--color-text-muted); font-size: var(--text-sm); line-height: var(--leading-snug); }

.link-list { margin: 0; padding: 0; list-style: none; }
.link-list li { padding: 0.3125rem 0; overflow-wrap: anywhere; }
.link-list-meta { color: var(--color-text-subtle); font-size: var(--text-sm); }

.text-link {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  font-weight: var(--weight-medium);
  text-decoration: none;
}
.text-link:hover { text-decoration: underline; }

/* ---------- Previous / next ---------- */
.pager {
  display: grid;
  gap: var(--space-3);
  margin-top: var(--space-12);
  padding-top: var(--space-8);
  border-top: 1px solid var(--color-border);
}
.pager-link {
  display: flex;
  flex-direction: column;
  gap: 0.125rem;
  padding: var(--space-3) var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  text-decoration: none;
  transition: border-color var(--duration-fast) var(--ease), background var(--duration-fast) var(--ease);
}
.pager-link:hover { border-color: var(--color-accent-border); background: var(--color-surface); }
.pager-dir {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  color: var(--color-text-subtle);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.pager-title { color: var(--color-heading); font-weight: var(--weight-semibold); }
.pager-link:hover .pager-title { color: var(--color-accent-strong); }
.pager-cat { color: var(--color-text-subtle); font-size: var(--text-sm); }
.pager-next { text-align: right; align-items: flex-end; }

@media (min-width: 640px) {
  .pager { grid-template-columns: 1fr 1fr; }
  .pager-next { grid-column: 2; }
}

/* ---------- 404 ---------- */
.notfound {
  max-width: 40rem;
  margin: 0 auto;
  padding: var(--space-16) var(--page-gutter);
}
.notfound-code { color: var(--color-text-subtle); font-family: var(--font-mono); font-size: var(--text-sm); }
.notfound h1 { margin: var(--space-2) 0 var(--space-3); font-size: var(--text-2xl); }
.notfound > p { color: var(--color-text-muted); margin-bottom: var(--space-6); }

.doc-header {
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--color-border);
}
.doc-header h1 {
  font-size: clamp(2rem, 1.45rem + 1.9vw, 3.35rem);
  line-height: 1.08;
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
}
.doc-lead { max-width: 62ch; }
.toc { background: var(--color-surface); }
.doc-body > h2 { letter-spacing: -0.02em; }
.doc-body > h3 { letter-spacing: -0.02em; }
.callout { border-radius: var(--radius-lg); }
.doc-section .link-list li { border-bottom: 1px solid var(--color-border); }
.pager-link { background: var(--color-surface); }
.notfound {
  padding: clamp(1.25rem, 5vw, 3.5rem);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  background: var(--color-surface);
}

.cert-index {
  margin-block: 0 var(--space-8);
  padding: var(--space-5);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  background: var(--color-surface);
}
.cert-index h2 { margin: 0 0 var(--space-3); padding: 0; border: 0; font-size: var(--text-lg); }
.cert-index ol {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 13rem), 1fr));
  gap: var(--space-2) var(--space-4);
  margin: 0;
  padding-inline-start: var(--space-5);
}
.cert-index a { display: inline-block; min-height: 24px; padding-block: var(--space-1); }
```

## `theme/assets/css/code.css`
Terminal command block: syntax-highlighted code panel with window-dot chrome, copy button, line numbers, and a verification badge inline above each block (Read-only assessed / Needs review / etc).

```css
/* Code blocks: label + copy button header, horizontally scrolling body. */
.code-block {
  margin: var(--space-4) 0 var(--space-5);
  overflow: hidden;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  background: var(--color-code-bg);
}

.code-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  min-height: 2.25rem;
  padding: 0.25rem 0.375rem 0.25rem var(--space-3);
  border-bottom: 1px solid var(--color-border);
  background: var(--color-surface);
}

.code-lang {
  color: var(--color-text-subtle);
  font-family: var(--font-mono);
  font-size: var(--text-xs);
  letter-spacing: 0.02em;
}

.code-copy {
  min-width: 4.5rem;
  padding: 0.1875rem 0.625rem;
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  line-height: 1.5;
  transition: color var(--duration-fast) var(--ease), border-color var(--duration-fast) var(--ease);
}
.code-copy:hover { border-color: var(--color-text-subtle); color: var(--color-heading); }
.code-copy.is-copied { border-color: var(--color-accent-border); color: var(--color-accent); }
.code-copy.is-failed { border-color: var(--color-caution-border); color: var(--color-caution); }

pre.code {
  margin: 0;
  padding: var(--space-3) var(--space-4) var(--space-4);
  overflow-x: auto;
  color: var(--syntax-text);
  font-size: var(--text-sm);
  line-height: var(--leading-code);
  tab-size: 4;
  scrollbar-width: thin;
  scrollbar-color: var(--color-border-strong) transparent;
}
pre.code:focus-visible { outline-offset: -2px; border-radius: 0 0 var(--radius) var(--radius); }
pre.code code { display: block; width: max-content; min-width: 100%; }

/* Window dots: decoration only */
.code-dots { display: inline-flex; gap: 5px; margin-right: var(--space-1); }
.code-dots::before, .code-dots::after, .code-dots { --dot: 8px; }
.code-dots::before, .code-dots::after {
  content: "";
  width: var(--dot);
  height: var(--dot);
  border-radius: 50%;
  background: var(--color-border-strong);
}
.code-head { justify-content: flex-start; }
.code-actions { display: inline-flex; gap: var(--space-2); margin-left: auto; }
.code-wrap {
  padding: 0.1875rem 0.625rem;
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  line-height: 1.5;
}
.code-wrap:hover { border-color: var(--color-text-subtle); color: var(--color-heading); }
.code-wrap[aria-pressed="true"] { border-color: var(--color-accent-border); color: var(--color-accent); }

/* Lines. Numbers and prompts are generated content, so they are not copied or selected. */
pre.code .cl { display: block; min-height: calc(1em * var(--leading-code)); }
pre.code.is-numbered code { counter-reset: line; }
pre.code.is-numbered .cl { position: relative; padding-left: 3.25em; }
pre.code.is-numbered .cl::before {
  counter-increment: line;
  content: counter(line);
  position: absolute;
  left: 0;
  width: 2.25em;
  color: var(--syntax-gutter);
  text-align: right;
  user-select: none;
}
pre.code:not(.is-numbered) code.language-bash .cl::before,
pre.code:not(.is-numbered) code.language-cmd .cl::before,
pre.code:not(.is-numbered) code.language-powershell .cl::before {
  color: var(--syntax-gutter);
  user-select: none;
}
pre.code:not(.is-numbered) code.language-bash .cl::before { content: "$ "; }
pre.code:not(.is-numbered) code.language-cmd .cl::before { content: "> "; }
pre.code:not(.is-numbered) code.language-powershell .cl::before { content: "PS> "; }

/* Wrapped mode: long lines break, continuation lines indent under their text. */
pre.code.is-wrapped code { width: auto; white-space: pre-wrap; overflow-wrap: anywhere; }

/* Token roles (highlight.py) */
.code .t-cmd { color: var(--syntax-command); font-weight: var(--weight-medium); }
.code .t-flag { color: var(--syntax-flag); }
.code .t-arg, .code .t-num { color: var(--syntax-value); }
.code .t-str { color: var(--syntax-string); }
.code .t-com { color: var(--syntax-comment); font-style: italic; }
.code .t-path { color: var(--syntax-path); }
.code .t-ph { color: var(--syntax-placeholder); font-style: italic; }
.code .t-var { color: var(--syntax-variable); }
.code .t-kw { color: var(--syntax-keyword); }
.code .t-op { color: var(--syntax-operator); }
.code .t-warn { color: var(--syntax-warning); }
```

## `theme/assets/css/catalog.css`
Tool catalogue components: tool filter/search bar, category pill grid, flag-reference tables, verification-status badges, the per-tool 'Tool details' metadata panel shown in the doc page sidebar.

```css
/* Tool catalogue: command cards, flag explanations, status and level badges, table filters. */
.cmd-card {
  margin: var(--space-3) 0 var(--space-8);
}
.prose ul.cmd-badges, .cmd-badges {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0 0 var(--space-3);
  padding: 0;
  list-style: none;
}
.cmd-badges .badge { margin: 0; }
.badge-level-beginner { border-color: var(--color-tip-border); color: var(--color-tip); }
.badge-level-intermediate { border-color: var(--color-note-border); color: var(--color-note); }
.badge-level-advanced { border-color: var(--color-important-border); color: var(--color-important); }
.badge-status-verified { border-color: var(--color-accent-border); color: var(--color-accent); }
.badge-status-needs-review,
.badge-status-version-dependent { border-color: var(--color-warning-border); color: var(--color-warning); }
.badge-status-docs-unavailable { border-color: var(--color-caution-border); color: var(--color-caution); }
.cmd-purpose { margin: 0 0 var(--space-3); }
.cmd-card .code-block { margin: 0 0 var(--space-3); }

.cmd-explain {
  display: grid;
  gap: 0;
  margin: 0 0 var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  overflow: hidden;
}
.cmd-explain-row {
  display: grid;
  grid-template-columns: minmax(7rem, max-content) 1fr;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-top: 1px solid var(--color-border);
}
.cmd-explain-row:first-child { border-top: 0; }
.cmd-explain dt { margin: 0; }
.cmd-explain dd { margin: 0; color: var(--color-text); font-size: var(--text-md); }
.prose .cmd-explain code.cmd-token {
  border: 0;
  background: none;
  padding: 0;
  font-size: var(--text-sm);
  white-space: nowrap;
}
.prose .cmd-explain code.cmd-token-flag { color: var(--syntax-flag); }
.prose .cmd-explain code.cmd-token-placeholder { color: var(--syntax-placeholder); font-style: italic; }
@media (max-width: 539px) {
  .cmd-explain-row { grid-template-columns: 1fr; gap: var(--space-1); }
}

.cmd-notes {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr));
  gap: var(--space-3);
  margin: 0 0 var(--space-3);
}
.cmd-note {
  padding: var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  background: var(--color-surface);
}
.prose .cmd-note-title {
  margin: 0 0 var(--space-1);
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.cmd-note p, .cmd-note ul { margin: 0; font-size: var(--text-md); }
.cmd-note ul { padding-left: var(--space-4); }
.cmd-note-mistakes { border-color: var(--color-warning-border); }
.cmd-note-scope { border-color: var(--color-caution-border); }
.cmd-docs { margin: 0; font-size: var(--text-sm); }

/* Table filter (built by tables.js for long tables; absent without JavaScript). */
.table-filter {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  margin: var(--space-3) 0 var(--space-2);
}
.table-filter input,
.table-filter select {
  min-height: 2.25rem;
  padding: 0.25rem 0.625rem;
  border: 1px solid var(--color-input-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
  font-size: var(--text-sm);
}
.table-filter input { flex: 1 1 14rem; }
.table-filter select { flex: 0 1 12rem; max-width: 100%; }
.table-filter-count { color: var(--color-text-subtle); font-size: var(--text-sm); }
.table-filter-empty { margin: var(--space-2) 0 var(--space-4); color: var(--color-text-muted); }

/* Tool metadata panel in the right column. */
.tool-meta {
  margin: 0 0 var(--space-6);
  padding: var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  background: var(--color-surface);
  font-size: var(--text-sm);
}
.tool-meta-title {
  margin: 0 0 var(--space-2);
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.tool-meta dl { display: grid; gap: var(--space-2); margin: 0; }
.tool-meta dt { color: var(--color-text-subtle); font-size: var(--text-xs); }
.tool-meta dd { margin: 0; color: var(--color-text); overflow-wrap: anywhere; }
.tool-meta code { font-size: var(--text-xs); }
.save-button {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  margin-top: var(--space-3);
  padding: 0.25rem 0.625rem;
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
}
.save-button:hover { border-color: var(--color-text-subtle); color: var(--color-heading); }
.save-button[aria-pressed="true"] { border-color: var(--color-accent-border); color: var(--color-accent); }
```

## `theme/assets/css/search.css`
Command-palette search overlay: input box, result list with keyboard-navigable rows, grouped headings, empty/loading states.

```css
/* ---------- Shared: input, status, results ---------- */
.search-input {
  flex: 1;
  width: 100%;
  min-width: 0;
  height: 100%;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--color-heading);
  font-size: var(--text-base);
}
.search-input::placeholder { color: var(--color-text-subtle); opacity: 1; }
.search-input::-webkit-search-cancel-button,
.search-input::-webkit-search-decoration { -webkit-appearance: none; appearance: none; }
/* The surrounding box shows focus for inputs that sit inside one. */
.search-field .search-input:focus-visible,
.home-search-box .search-input:focus-visible { outline: none; }

.search-status {
  padding: var(--space-3);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}
.search-status:empty { display: none; }
.search-status strong { color: var(--color-heading); font-weight: var(--weight-semibold); }

.search-suggestions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  margin-top: var(--space-3);
}
.search-suggestion {
  padding: 0.125rem var(--space-2);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: var(--color-surface-2);
  color: var(--color-text);
  font-family: var(--font-mono);
  font-size: var(--text-xs);
  line-height: 1.6;
}
.search-suggestion:hover { border-color: var(--color-accent-border); color: var(--color-accent-strong); }

.search-results:empty { display: none; }
.search-group + .search-group { margin-top: var(--space-2); }
.search-group-title {
  padding: var(--space-2) var(--space-3) var(--space-1);
  color: var(--color-text-subtle);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.search-result {
  display: block;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius);
  color: var(--color-text);
  text-decoration: none;
  scroll-margin: var(--space-2);
}
.search-result:hover { color: var(--color-text); }
.search-result[aria-selected="true"] {
  background: var(--color-surface-3);
  box-shadow: inset 2px 0 0 var(--color-accent);
}
.search-result-title {
  display: block;
  color: var(--color-heading);
  font-weight: var(--weight-medium);
  line-height: var(--leading-snug);
}
.search-result-page {
  display: block;
  color: var(--color-text-subtle);
  font-size: var(--text-xs);
  line-height: var(--leading-snug);
}
.search-result-snippet {
  display: block;
  margin-top: 0.125rem;
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-snug);
  overflow-wrap: anywhere;
}
.search-more {
  display: block;
  margin-top: var(--space-2);
  padding: var(--space-2) var(--space-3);
  border-top: 1px solid var(--color-border);
  color: var(--color-accent);
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  text-decoration: none;
}
.search-more[aria-selected="true"] { background: var(--color-surface-3); border-radius: var(--radius); }

mark {
  padding: 0 0.0625rem;
  border-radius: 2px;
  background: var(--color-mark-bg);
  color: var(--color-heading);
}

/* ---------- Search dialog ---------- */
.search-dialog {
  width: min(42rem, calc(100vw - 2rem));
  max-width: none;
  max-height: none;
  margin: 10vh auto auto;
  padding: 0;
  overflow: hidden;
  border: 0;
  border-radius: var(--radius-lg);
  background: var(--color-surface);
  color: var(--color-text);
  box-shadow: var(--shadow-overlay);
}
.search-dialog::backdrop { background: var(--color-scrim); }

.search-panel {
  display: flex;
  flex-direction: column;
  max-height: min(36rem, 80vh);
}
.search-field {
  display: flex;
  flex: none;
  align-items: center;
  gap: var(--space-3);
  height: 3.5rem;
  padding: 0 var(--space-3) 0 var(--space-4);
  border-bottom: 1px solid var(--color-border);
}
.search-field > .icon { color: var(--color-accent); }
.search-close {
  flex: none;
  padding: 0.125rem var(--space-2);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  background: var(--color-surface-2);
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  line-height: 1.6;
}
.search-close:hover { color: var(--color-heading); border-color: var(--color-text-subtle); }
.search-body {
  flex: 1 1 auto;
  min-height: 0;
  padding: var(--space-2);
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-width: thin;
  scrollbar-color: var(--color-border-strong) transparent;
}
.search-keys {
  flex: none;
  padding: var(--space-2) var(--space-4);
  border-top: 1px solid var(--color-border);
  color: var(--color-text-subtle);
  font-size: var(--text-xs);
}

@media (max-width: 639.98px) {
  .search-dialog {
    width: 100%;
    height: 100%;
    margin: 0;
    border-radius: 0;
  }
  .search-panel { height: 100%; max-height: none; }
  .search-keys { display: none; }
}
@media (hover: none) and (pointer: coarse) {
  .search-keys { display: none; }
}

/* ---------- Search page ---------- */
.search-page {
  max-width: calc(var(--content-max) + 2 * var(--page-gutter));
  margin: 0 auto;
  padding: var(--space-8) var(--page-gutter) var(--space-16);
}
.search-page h1 { margin-bottom: var(--space-5); font-size: var(--text-2xl); }
.search-page-form label {
  display: block;
  margin-bottom: var(--space-2);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
}
.search-page-form .search-input {
  height: 3rem;
  padding: 0 var(--space-4);
  border: 1px solid var(--color-input-border);
  border-radius: var(--radius);
  background: var(--color-surface);
}
.search-page-form .search-input:focus-visible {
  outline: 2px solid var(--color-focus);
  outline-offset: 1px;
}
.search-page > .search-status { padding: var(--space-4) 0 0; }

.search-page-group { margin-top: var(--space-8); }
.search-page-group h2 {
  padding-bottom: var(--space-2);
  border-bottom: 1px solid var(--color-border);
  font-size: var(--text-md);
}
.search-page-list {
  margin: 0;
  padding: 0;
  list-style: none;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
}
.search-page-item { padding: var(--space-3) var(--space-4); }
.search-page-item + .search-page-item { border-top: 1px solid var(--color-border); }
.search-page-link { font-weight: var(--weight-semibold); text-decoration: none; }
.search-page-link:hover { text-decoration: underline; }
.search-page-item .search-result-page { margin-top: 0.125rem; font-size: var(--text-sm); }
.search-page-item .search-result-snippet { margin-top: var(--space-1); }

/* Result kinds: a small label before the title, commands shown as code. */
.search-kind {
  display: inline-block;
  margin-right: var(--space-2);
  padding: 0 0.375rem;
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  line-height: 1.5;
  vertical-align: 0.0625rem;
}
.search-kind-tool { border-color: var(--color-accent-border); color: var(--color-accent); }
.search-kind-command { border-color: var(--color-note-border); color: var(--color-note); }
.search-kind-flag { border-color: var(--color-important-border); color: var(--color-important); }
code.search-result-name { color: var(--syntax-flag); font-size: 0.9375em; }
.search-result-code {
  display: block;
  margin-top: var(--space-1);
  padding: 0.25rem 0.5rem;
  overflow: hidden;
  border-radius: var(--radius-sm);
  background: var(--color-code-bg);
  color: var(--syntax-command);
  font-size: var(--text-xs);
  text-overflow: ellipsis;
  white-space: nowrap;
}
.search-page-link { display: block; color: var(--color-heading); }
.search-page-link .search-result-snippet, .search-page-link .search-result-page { font-weight: normal; }
.search-recent { margin-bottom: var(--space-2); }
.search-kind-filter {
  margin-top: var(--space-3);
  min-height: 2.5rem;
  padding: 0 var(--space-3);
  border: 1px solid var(--color-input-border);
  border-radius: var(--radius);
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
}
```
