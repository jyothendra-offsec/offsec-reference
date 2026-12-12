# Extractable components — OffSec Reference

## Layout components (appear on nearly every page)
- **SiteHeader**
  - Source: `theme/templates/partials/header.html`
  - Description: logo/wordmark, primary nav (Reference / Learning paths / Tools), search trigger button, mobile hamburger toggle.
  - Extractable props: `activeNavItem` (which of the 3 primary links is current — the live site doesn't currently highlight one, candidate improvement), `searchHref`.
  - Hardcoded: wordmark SVG + "OffSec Reference" text, the 3 nav labels, the search keyboard-shortcut hint (`/`).
- **Sidebar**
  - Source: `theme/templates/partials/sidebar.html`
  - Description: 24 collapsible category groups, each with a Lucide icon, a title, and its page list; current page gets `aria-current`, current group auto-expanded, others remember open/closed state in localStorage.
  - Extractable props: `categories` (id, title, icon, pages[]), `currentPageId`.
  - Hardcoded: the 8-icon Lucide vocabulary mapping (see theme.md) — any redesign that wants more distinct per-category icons needs new icons hand-added to the vendor bundle or the `icons.html` macro, not just a new mapping key.
- **SiteFooter**
  - Source: `theme/templates/partials/footer.html`
  - Description: brand name, one-line scope/authorization notice with a link, secondary link row (Getting started / Contributing / Learning paths / Tools / Search / Source repository).
- **SearchDialog**
  - Source: `theme/templates/partials/search-dialog.html` + `theme/assets/js/search.js`
  - Description: command-palette overlay (opens on `/` keypress or header button), input + grouped result list driven entirely client-side from a prebuilt JSON index (`assets.search_index`) — this is real content/command/flag search, not a title-only filter.
  - Extractable props: none meaningful (content-driven).

## Basic / reusable patterns (used across many pages, not separate component files — CSS class contracts, see components.md)
- **Badge** — `.badge`, with modifiers `.badge-class-{administration|defensive|assessment|lab-concept|sensitive|research}`, `.badge-unverified` (reused for every status value, not just "unverified" — text comes from `page.status`), `.badge-review`, `.badge-status-{status}` (tool verification state). Hardcoded: icon per variant via the `icon()` macro, colour per variant in `components.css`/`catalog.css`.
- **TerminalCommandBlock** — `.code-block` / `pre.code`: window-dot header chrome, language label, copy button (hidden above `lab-concept` sensitivity), optional line numbers, Pygments-token-class syntax colouring mapped onto the 12 syntax CSS variables. One command = one block; a multi-command page repeats this pattern many times (e.g. `tools/nmap.html` has 7+).
- **FlagReferenceTable** — sortable table (`tables.js`) of every documented CLI flag for a tool: columns Flag / Argument / Meaning, with the exact placeholder tokens the command examples use.
- **ToolMetaPanel** — `.tool-meta` aside: category, platforms, package name(s), executable name(s), Kali menu(s), verification status badge, version/date checked, docs link, source repo link, a "Save tool" button (bookmark — currently `hidden`, i.e. not yet wired up; a real redesign task could finish this).
- **CategoryCard** (home page) — icon + title + description + up to 6 page links + "N more pages" overflow link. Source: the `category-grid` loop in `theme/templates/home.html` / `.category` in `home.css`.
- **DomainPromoCard** (home page) — the "Tools" catalogue promo split card (count + CTA + "pick by evidence" side panel). Source: `.tools-promo` in `home.html`/`home.css`.
- **Callout** — `.callout` with `-note/-tip/-important/-warning/-caution` modifiers, used inline in prose for "Important", "Authorized scope only", etc.
- **Breadcrumbs / TOC / Prev-Next nav** — `.breadcrumbs`, `.doc-toc` + `.toc-list` (scrollspy via `toc.js`), `.doc-nav` prev/next cards at the foot of every topic page.
