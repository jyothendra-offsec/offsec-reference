# Theme — OffSec Reference

## Stack note
This is **not** a JS/React/Tailwind app. It's a Python static-site generator
(`tools/sitegen`, Jinja2 templates in `theme/templates/`) that renders Markdown
content into plain HTML, styled with hand-written vanilla CSS (no Tailwind, no
CSS-in-JS, no build step beyond the Python generator). All colours, spacing and
type live in CSS custom properties in `theme/assets/css/tokens.css`; every
other stylesheet only references those variables (`tests/test_contrast.py`
checks every text/background pair meets contrast). When Superdesign proposes a
redesign, express it in this same system (CSS custom properties + plain CSS
classes) rather than Tailwind utility classes or JSX, so changes map directly
back onto `theme/assets/css/*.css` and `theme/templates/**/*.html`.

## Part 1 — Compact token summary

**Palette (dark terminal theme, single mode, no light variant)**
- Background: `--color-bg #0D1117` → `--color-surface #161B22` → `--color-surface-2 #21262D` → `--color-surface-3 #262D36`; code background `--color-code-bg #10151C`
- Borders: `--color-border rgba(255,255,255,.08)` (hairline), `--color-border-strong #414A55`, input outline `--color-input-border #697480`
- Text: `--color-text #E6EDF3`, `--color-text-muted #A4ADB8`, `--color-text-subtle #8B949E`, `--color-heading #E6EDF3`
- Accent (emerald, used for links/CTAs/active state): `--color-accent #3FB950`, `--color-accent-strong #76D985`, `--color-accent-bg rgba(63,185,80,.1)`, `--color-accent-border rgba(63,185,80,.38)`
- Focus ring: `--color-focus #D29922` (amber, distinct from the green accent)
- Callouts: note `#82b4f0`, tip `#92dfbf`, important `#62cad9`, warning `#e2b766`, caution `#ef8e84` (each with a `-bg` at ~7% alpha and a `-border` at ~32-34% alpha)
- Syntax highlighting (terminal command blocks): command green `#7ee2a8`, flag blue `#7cc7ff`, value yellow `#ecc97a`, string orange `#f5a66b`, comment grey `#8a94a0`, path purple `#c9a7f7`, placeholder pink `#f59fc4` (italic), variable teal `#6fd6cf`, keyword `#a9b9f5`, operator `#a4adb8`

**Type**
- Sans (UI/body): `Inter` (self-hosted woff2) → system-ui fallback stack
- Mono (code, commands, badges): `"JetBrains Mono"` (self-hosted woff2) → ui-monospace fallback stack
- Scale: xs .75rem / sm .875rem / md .9375rem / base 1rem / lg 1.125rem / xl 1.3125rem / 2xl 1.75rem / 3xl 2.25rem
- Line-height: tight 1.25, snug 1.4, normal 1.65 (prose), code 1.6
- Weights used: 400 regular, 500 medium, 600 semibold (no 700+ in body; home hero title uses `font: 700 clamp(3.15rem,2rem+4vw,5.75rem)` directly)

**Spacing (4px base unit)**: 1=.25rem 2=.5rem 3=.75rem 4=1rem 5=1.25rem 6=1.5rem 8=2rem 10=2.5rem 12=3rem 16=4rem

**Radius**: sm 4px, default 6px, lg 12px (cards, buttons, inputs all use `lg`)

**Shadow**: one elevated-overlay shadow only — `0 18px 48px rgba(0,0,0,.55), 0 0 0 1px var(--color-border-strong)` — used for the search dialog and dropdown popovers.

**Layout**: header height 3.5rem, sidebar width 17rem, table-of-contents width 13.5rem, max prose width 47rem, responsive page gutter (1rem mobile → 1.5rem ≥640px → 2.5rem ≥1024px).

**Motion**: fast 120ms / default 200ms, easing `cubic-bezier(0.16,1,0.3,1)` (standard ease-out). Respect `prefers-reduced-motion` — several hover transforms are gated on `(prefers-reduced-motion: no-preference)`.

**Icons**: a hand-tree-shaken Lucide bundle (`theme/assets/vendor/lucide.min.js`, ~5.7KB) ships only **8 glyphs**: `award`, `book-open`, `key-round`, `network`, `search`, `server`, `shield`, `terminal`. It self-initializes once on page load via `createIcons()` over every `[data-lucide]` element present in the DOM at that time — there is no dynamic re-scan, so elements must exist in the initial render (or be inserted by a script that runs before the Lucide bundle's own `<script defer>` tag). Any other icon name an init/design step proposes (e.g. `database`, `door-open`, `eye-off`) will silently render blank. A second, small set of decorative icons (menu, close, search, chevron, arrow-left, arrow-right, external, clock, flag, shield, sun, moon, filter, book) is available as inline SVG paths via the `icon()` Jinja macro in `theme/templates/partials/icons.html` — this is a *different*, hand-authored mechanism, not Lucide. A design direction should either reuse these two existing icon sets or explicitly flag that new SVG icon(s) need to be hand-authored into `icons.html` (no icon font, no external icon CDN — this site has a restrictive asset/network policy).

## Part 2 — Raw source

### theme/assets/css/tokens.css (full file)
```css
@font-face {
  font-family: Inter;
  src: url("fonts/inter.woff2") format("woff2");
  font-weight: 400 700;
  font-display: swap;
}
@font-face {
  font-family: "JetBrains Mono";
  src: url("fonts/jetbrains-mono.woff2") format("woff2");
  font-weight: 400 500;
  font-display: swap;
}

/*
 * Design tokens. Every colour, size and duration used by the theme is defined
 * here; component stylesheets only reference these variables.
 * Contrast of each text/background pair is checked by tests/test_contrast.py.
 */
:root {
  /* Surfaces: charcoal to graphite */
  --color-bg: #0D1117;
  --color-surface: #161B22;
  --color-surface-2: #21262D;
  --color-surface-3: #262D36;
  --color-code-bg: #10151C;
  --color-border: rgba(255, 255, 255, 0.08);
  --color-border-strong: #414A55;
  --color-input-border: #697480; /* text-field outline: 3:1 against bg and surface */

  /* Text */
  --color-text: #E6EDF3;
  --color-text-muted: #A4ADB8;
  --color-text-subtle: #8B949E;
  --color-heading: #E6EDF3;

  /* Accents: emerald for interaction, blue for focus, cyan/blue for information */
  --color-accent: #3FB950;
  --color-accent-strong: #76D985;
  --color-accent-bg: rgba(63, 185, 80, 0.1);
  --color-accent-border: rgba(63, 185, 80, 0.38);
  --color-selection: rgba(63, 185, 80, 0.25);
  --color-scrim: rgba(13, 17, 23, 0.72);
  --color-focus: #D29922;

  /* Callouts and status */
  --color-note: #82b4f0;
  --color-note-bg: rgba(130, 180, 240, 0.07);
  --color-note-border: rgba(130, 180, 240, 0.32);
  --color-tip: #92dfbf;
  --color-tip-bg: rgba(63, 185, 80, 0.07);
  --color-tip-border: rgba(63, 185, 80, 0.32);
  --color-important: #62cad9;
  --color-important-bg: rgba(98, 202, 217, 0.07);
  --color-important-border: rgba(98, 202, 217, 0.32);
  --color-warning: #e2b766;
  --color-warning-bg: rgba(226, 183, 102, 0.07);
  --color-warning-border: rgba(226, 183, 102, 0.34);
  --color-caution: #ef8e84;
  --color-caution-bg: rgba(239, 142, 132, 0.07);
  --color-caution-border: rgba(239, 142, 132, 0.34);
  --color-mark-bg: rgba(226, 183, 102, 0.3);

  /* Syntax highlighting: one hue per role, all at least 4.5:1 on --color-code-bg */
  --syntax-text: #dfe4ea;
  --syntax-command: #7ee2a8;  /* program, cmdlet: green */
  --syntax-flag: #7cc7ff;     /* option, switch: blue */
  --syntax-value: #ecc97a;    /* argument value, number: warm yellow */
  --syntax-string: #f5a66b;   /* quoted string: orange */
  --syntax-comment: #8a94a0;  /* comment: muted grey */
  --syntax-path: #c9a7f7;     /* file or directory: purple */
  --syntax-placeholder: #f59fc4; /* <placeholder> to replace: pink */
  --syntax-variable: #6fd6cf; /* variable: teal */
  --syntax-keyword: #a9b9f5;  /* shell keyword */
  --syntax-operator: #a4adb8; /* pipe, redirection */
  --syntax-warning: #ff8c82;  /* warning text: red */
  --syntax-gutter: #8a94a0;   /* line numbers and prompt */

  /* Typography */
  --font-sans: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, "SFMono-Regular", "SF Mono", "Cascadia Mono", "JetBrains Mono", Menlo, Consolas, "Liberation Mono", monospace;
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-md: 0.9375rem;
  --text-base: 1rem;
  --text-lg: 1.125rem;
  --text-xl: 1.3125rem;
  --text-2xl: 1.75rem;
  --text-3xl: 2.25rem;
  --leading-tight: 1.25;
  --leading-snug: 1.4;
  --leading-normal: 1.65;
  --leading-code: 1.6;
  --weight-medium: 500;
  --weight-semibold: 600;

  /* Spacing (4px base) */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.25rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-10: 2.5rem;
  --space-12: 3rem;
  --space-16: 4rem;

  /* Shape and depth */
  --radius-sm: 4px;
  --radius: 6px;
  --radius-lg: 12px;
  --shadow-overlay: 0 18px 48px rgba(0, 0, 0, 0.55), 0 0 0 1px var(--color-border-strong);

  /* Layout */
  --header-h: 3.5rem;
  --sidebar-w: 17rem;
  --toc-w: 13.5rem;
  --content-max: 47rem;
  --page-gutter: 1rem;

  /* Motion */
  --duration-fast: 120ms;
  --duration: 200ms;
  --ease: cubic-bezier(0.16, 1, 0.3, 1);
}

@media (min-width: 640px) {
  :root { --page-gutter: 1.5rem; }
}

@media (min-width: 1024px) {
  :root { --page-gutter: 2.5rem; }
}

```
