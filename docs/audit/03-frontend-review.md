# Frontend improvement report

- **Audited commit:** `7ff3ffe`
- **Method:** screenshots of the built site at 375 and 1440 px, the full
  browser suite (19 tests, axe-core WCAG 2.2 A/AA at seven widths, all
  passing), and a read of every template, stylesheet and script.

## What already works

| Requirement | Status at audit |
|---|---|
| Sticky header, brand, search trigger with `/` and Ctrl/Cmd+K | Present |
| Left sidebar: grouped, collapsible, active page, remembered state | Present |
| Mobile drawer (modal, inert background, Esc, focus return) | Present |
| Breadcrumbs, page title, lead, status badges | Present |
| Right-hand table of contents with active-section tracking (≥1280 px) | Present |
| Previous / next links, related pages, tool sources | Present |
| Global search: dialog, home box, results page, grouping by category, highlighting, snippets, empty and no-result states, keyboard | Present |
| Code blocks: language label, copy button, horizontal scroll inside the block | Present |
| Print stylesheet, forced-colours support, reduced motion | Present |
| 404 page | Present, minimal |

## Gaps against the brief

| # | Gap | Change |
|---|---|---|
| F1 | Accent is emerald (`#5fd0a3`) on charcoal; the brief asks for deep navy/charcoal with electric blue and subtle cyan. | New token set: navy-charcoal surfaces, electric-blue interaction colour, cyan for information. |
| F2 | Dark theme only. | Light theme with a header toggle that follows the system setting until the reader chooses; choice stored locally; no flash of the wrong theme. |
| F3 | Home page lacks recently updated documentation (hidden: all pages share one commit date), popular topics, research resources and project information. | Add those sections; "recently updated" falls back to a clearly labelled list when Git dates do not differ. |
| F4 | Sidebar cannot be filtered. | Filter box above the navigation that narrows links as you type and opens matching groups. |
| F5 | No visible content classification or safety signal. | Classification badge in the page header, legend in the content policy, and per-block labels. |
| F6 | Copy buttons on every code block, including offensive one-liners. | Copy only on blocks in safe classes (administration, defensive, read-only assessment). |
| F7 | Code blocks have no parameter explanations or placeholder documentation. | Parameter tables under command blocks and a placeholder glossary in Getting started; placeholders highlighted inside code. |
| F8 | Pages have no consistent internal structure. | Standard sections (Overview … Mitigation), references and related topics rendered from front matter. |
| F9 | 404 page offers three links only. | Add search and category links. |
| F10 | Search results show category only as a group heading and do not cover tool data. | Category label on each result; tool reference included in the index. |
| F11 | Heavy uppercase eyebrow and monospace hero title read as "hacker aesthetic". | Sans-serif display type, monospace reserved for technical text. |

## Constraints to respect

- Keep relative URLs and classic scripts so the site keeps working from disk.
- Keep zero third-party runtime resources (no web fonts from CDNs).
- Keep every existing browser test passing; extend rather than replace.
- Contrast is enforced by `tests/test_contrast.py`, which must cover both
  themes.
