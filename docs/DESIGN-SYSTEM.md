# Design system

How the site looks and behaves, and why. The source of truth is the code:
colours, sizes and durations are defined only in
[`theme/assets/css/tokens.css`](../theme/assets/css/tokens.css), and component
stylesheets refer to them by name. This document explains the choices; when it
and the code disagree, the code wins and this file needs fixing.

## Principles

- **Content first.** The page is mostly text and commands. Decoration is limited
  to what carries meaning: the accent colour marks interaction and the current
  location, callout colours mark the kind of note, and nothing glows or moves
  on its own.
- **Dark first.** Charcoal and graphite surfaces, high-contrast text, one
  emerald accent and a blue focus ring. There is no light theme yet; print gets
  its own light stylesheet.
- **Works without JavaScript and without a server.** Every page is complete
  HTML. Scripts add search, the mobile drawer, collapsible groups and copy
  buttons; controls that need a script ship with the `hidden` attribute and are
  only shown by that script. Relative URLs let the build work from disk.
- **No framework, no web fonts, no third-party requests.** System font stacks,
  hand-written CSS, and small plain JavaScript files bundled in a fixed order.

## Colour

The ratios below are WCAG 2.x contrast ratios computed from `tokens.css`.
`tests/test_contrast.py` reads the same file and fails when a text pair drops
below 4.5:1 or the focus ring or a field outline below 3:1. Border tokens are
decorative and are not checked.

### Surfaces and text

| Token | Value | Use |
|---|---|---|
| `--color-bg` | `#0e1013` | Page background; the sticky header uses it at 96 % opacity |
| `--color-surface` | `#14181d` | Cards, code-block headers, table headers, the table of contents, search panels |
| `--color-surface-2` | `#1a1f25` | Inline code, keyboard keys, hover states in the sidebar and header |
| `--color-surface-3` | `#222830` | The selected search result |
| `--color-code-bg` | `#101317` | Code blocks |
| `--color-border` / `--color-border-strong` | `#252b33` / `#363e49` | Dividers and outlines (decorative) |
| `--color-input-border` | `#646d7a` | Text-field outlines: 3.64:1 on the background, 3.40:1 on a surface |
| `--color-text` | `#e4e8ed` | Body text: 15.48:1 on the background |
| `--color-heading` | `#f2f4f7` | Headings: 17.29:1 |
| `--color-text-muted` | `#a4adb8` | Descriptions and secondary text: 8.39:1 |
| `--color-text-subtle` | `#8b95a1` | Metadata; lowest pair is 4.89:1 on `--color-surface-3` |

### Accent, focus and status

| Token | Value | Use |
|---|---|---|
| `--color-accent` | `#5fd0a3` | Links, the current page, active TOC entry: 10.01:1 on the background |
| `--color-accent-strong` | `#8ce0be` | Current nav link text on its tinted background |
| `--color-focus` | `#7fbfff` | Focus ring: 9.80:1 on the background |
| `--color-note`, `-tip`, `-important`, `-warning`, `-caution` | blue, emerald, cyan, amber, coral | Callout titles and borders; each has a 7 % tinted background. Lowest title contrast: caution, 7.35:1 |
| `--color-mark-bg` | amber at 30 % | Search match highlight |

Text tokens are tested on every surface at 4.5:1 (WCAG 1.4.3, level AA).
Callout titles and body text are tested on their composited tinted
backgrounds. The focus ring and text-field outlines are tested at 3:1
(WCAG 1.4.11).

### Syntax highlighting

Pygments runs at build time, so no highlighting script is shipped. Its token
classes map to eight `--syntax-*` colours: four hues (blue keywords, green
strings, amber variables and numbers, cyan functions) plus near-white plain
text and grey comments and operators. The lowest pair is the comment colour at 6.05:1 on
`--color-code-bg`.

## Typography

- **Fonts:** `--font-sans` is the platform UI font (`system-ui` and fallbacks);
  `--font-mono` prefers `ui-monospace`, SF Mono, Cascadia Mono, JetBrains Mono,
  Menlo and Consolas. Nothing is downloaded.
- **Scale:** `xs` 0.75, `sm` 0.875, `md` 0.9375, `base` 1, `lg` 1.125,
  `xl` 1.3125, `2xl` 1.75 and `3xl` 2.25 rem. Page titles use `2xl`, and `3xl`
  from 768 px.
- **Line height:** 1.65 for prose, 1.6 for code, 1.25 to 1.4 for headings and
  compact lists.
- **Weights:** 400, 500 (`--weight-medium`) and 600 (`--weight-semibold`).
- **Measure:** the content column is capped at `--content-max` (47 rem). At
  16 px that is about 90 characters per line at full width and 81 at 1024 px
  (measured with the site's own prose). That is wide for long reading; it is
  a trade-off so that most commands fit in a code block without scrolling.

## Space, shape and motion

- **Spacing:** a 4 px base: `--space-1` (0.25 rem) to `--space-16` (4 rem).
  The page gutter grows from 1 rem to 1.5 rem at 640 px and 2.5 rem at
  1024 px.
- **Radius:** 4, 6 and 10 px. Overlays (search dialog, home search popup,
  mobile drawer) use the one shadow token, `--shadow-overlay`.
- **Motion:** 120 ms and 180 ms with a single easing curve, used for hover
  colours, chevron rotation and the drawer slide. With
  `prefers-reduced-motion: reduce` transitions and smooth scrolling are turned
  off.

## Layout and breakpoints

| Width | Change |
|---|---|
| below 390 px | The prompt list on the home page stacks |
| below 480 px | The `/` hint in the header search button is hidden (on touch screens, all keyboard hints are) |
| 640 px | Two-column category grid and pager; the search dialog stops being full-screen |
| 768 px | Larger page titles; two-column home sections and footer |
| 1024 px | The sidebar (17 rem) becomes a sticky column; below it, it is a drawer opened from the menu button. Three-column category grid |
| 1280 px | The table of contents gets its own sticky column (13.5 rem); below it, it folds into a toggle above the content |

The header is 3.5 rem tall and sticky. Anchored headings get a scroll margin
so they are not hidden under it.

## Components

| Component | Classes | Notes |
|---|---|---|
| Header | `.site-header`, `.brand`, `.search-trigger`, `.nav-open` | The brand name truncates on narrow screens; the brand mark never shrinks. |
| Sidebar | `.sidebar`, `.nav-group`, `.nav-toggle`, `.nav-link` | Groups collapse; the current group is always open. The current page has `aria-current="page"`. |
| Breadcrumbs | `.breadcrumbs` | `nav` with an ordered list; the last item is the current page. |
| Page header | `.doc-header`, `.doc-lead`, `.doc-meta`, `.badge` | Title, description, **Unverified** badge, review-note count and the Git date. |
| Table of contents | `.toc`, `.toc-toggle` | `##` and `###` headings; scroll-spy marks the visible section with `aria-current="location"`. |
| Prose | `.prose`, `.heading-link`, `.table-wrap` | Headings link to themselves; wide tables scroll inside a labelled region. |
| Code block | `.code-block`, `.code-head`, `.code-lang`, `.code-copy` | Language label and copy button; long lines scroll inside the block, never the page. |
| Callout | `.callout`, `.callout-title`, `.callout-<kind>` | Note, tip, important, warning, caution, and the numbered **Needs review** variant. |
| Page lists | `.page-list`, `.link-list`, `.text-link` | Category overviews, related pages and tool sources. |
| Pager | `.pager`, `.pager-link` | Previous and next page in navigation order. |
| Search | `.search-dialog`, `.search-input`, `.search-result`, `.search-more`, `.search-page` | The header dialog, the home page box and the search page share one search engine and result layout. |
| Home | `.home-hero`, `.category-grid`, `.row-list`, `.prompt-list` | Sections appear only when there is real data for them. |

## Behaviour (JavaScript)

| File | What it does |
|---|---|
| `core.js` | Shared helpers: the site's base URL, announcements through the page's polite live region, `sessionStorage` access that tolerates it being blocked, and the chevron icon. |
| `nav.js` | Collapsible sidebar groups, remembered for the session. Below 1024 px the sidebar becomes a modal drawer: `role="dialog"` and `aria-modal`, the rest of the page made `inert`, closed by Esc, the close button or the backdrop, and focus returned to the menu button. |
| `toc.js` | Folds the table of contents below 1280 px and highlights the section in view. |
| `copy.js` | Copy buttons. Uses the Clipboard API, with a fallback where it is unavailable or refused; the result is shown on the button and announced. |
| `overflow.js` | Only code blocks and tables that actually scroll sideways stay in the tab order, so keyboard users can scroll them. |
| `search.js` | Loads the search index on demand, not with every page: when the search button is pointed at or focused, when the home search box gets focus, or when the search page has a query. All search terms must match; terms of one or two characters match only at the start of a word. Results are ranked by where the match is (section title, page title, text), grouped by category, and highlighted. Keyboard: `/` or Ctrl/Cmd+K to open, arrows to move, Enter to open, Ctrl/Cmd+Enter for a new tab, Esc to close. |

## Accessibility decisions

- **Structure.** One `h1` per page, no skipped heading levels, unique ids, and
  `header`, `nav`, `main` and `footer` landmarks. The build and
  `tests/test_build.py` enforce the heading and id rules.
- **Keyboard.** A skip link is the first tab stop. Every control is a real
  `button` or link. The focus ring is a 2 px `--color-focus` outline with a
  2 px offset, shown on `:focus-visible` only.
- **Search** follows the ARIA combobox pattern: the input keeps focus and
  `aria-activedescendant` points to the highlighted result. Result counts are
  announced through a live region inside the dialog, because a modal dialog
  makes the rest of the page inert.
- **Targets.** Measured at 390 px: the menu and search buttons are 36 px tall,
  sidebar links and group toggles 30 to 32 px, copy buttons 26 px, and the
  folded table of contents is a full-width 40 px button. All meet the 24 px
  minimum of WCAG 2.5.8; the browser tests check the table-of-contents
  toggle.
- **Reflow.** No page scrolls sideways at 320 px, the WCAG 1.4.10 width; the
  browser tests check every page at 320 and 360 px.
- **Forced colours.** In Windows high-contrast mode, states shown only by a
  background (current nav link, active TOC entry, selected search result,
  search highlights) get an underline or outline instead.
- **Print.** Navigation, search and buttons are hidden; text and code print
  dark on white, and external links print their URL.
- **Checks.** `tests/e2e/run.js` runs axe-core with its `wcag2a`, `wcag2aa`,
  `wcag21a`, `wcag21aa`, `wcag22aa` and `best-practice` rules on eight pages at
  390 and 1440 px, and on the open search dialog, home search popup and mobile
  drawer. Automated checks find only part of the possible problems; the site
  has not been tested with a screen reader.

## Changing the system

- Add or change a colour, size or duration in `tokens.css` only, then run
  `make test`. The contrast test fails if a text pair drops below its
  threshold.
- A new text colour or surface must be added to the lists in
  `tests/test_contrast.py`, or it is not checked.
- A new control that needs JavaScript must start `hidden` in the template; add
  it to `JS_ONLY` in `tests/test_build.py`.
- Run `make e2e` after layout changes: it checks sideways scrolling at every
  tested width and repeats the accessibility scan.
