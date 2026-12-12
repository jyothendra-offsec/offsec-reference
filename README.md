# offsec-reference

A command reference for offensive security engineers — enumeration, privilege
escalation, pivoting/tunneling, and post-exploitation. This is the kind of
cheat sheet you keep open during an **authorized** penetration test, a red-team
engagement, a CTF, or while studying for OSCP / CRTP / PNPT.

The reference is written in Markdown under [`content/`](content/). A small
Python build turns it into a static documentation site with search, sidebar
navigation and highlighted, copyable code blocks. The Markdown also reads on
GitHub: links between pages, heading anchors and callouts work in both places.

> **Scope / authorization.** Everything here is dual-use tradecraft that is
> publicly documented (HackTricks, PayloadsAllTheThings, GTFOBins, the OSCP/CRTP
> syllabi, tool docs). Run it only against systems you own or are explicitly
> contracted to test, with a signed scope/RoE. Unauthorized use is a crime in
> most jurisdictions. Nothing here is destructive (no ransomware/DoS), and it is
> not a tool for mass or indiscriminate targeting.

## Learning and review

Use the [learning maps](content/learning/index.md) to follow a study sequence, the [tool index](content/catalog/tools.md) to choose an evidence source, and the [retest guide](content/reporting/retest.md) to document a fix. Search the site by platform, domain, tool, certification, or a mapped ATT&CK ID.

## Contents

Start with [Getting started](content/getting-started.md), which covers
conventions, placeholders, verification status and tool sources.

| Category | Folder |
|----------|--------|
| Information gathering | [`content/information-gathering/`](content/information-gathering/) |
| Linux privilege escalation | [`content/linux-privilege-escalation/`](content/linux-privilege-escalation/) |
| Windows privilege escalation | [`content/windows-privilege-escalation/`](content/windows-privilege-escalation/) |
| Active Directory | [`content/active-directory/`](content/active-directory/) |
| Tunneling and pivoting | [`content/tunneling-and-pivoting/`](content/tunneling-and-pivoting/) |
| Post-exploitation | [`content/post-exploitation/`](content/post-exploitation/) |

Legacy procedures await technical validation. Pages with flagged issues carry review notes. The [review states](content/getting-started.md#page-review-states) explain the evidence needed for verification.

## Build the site

You need Python 3 (tested with 3.13) and Make.

```bash
make install    # create .venv and install the pinned packages from requirements.txt
make serve      # build into site/ and serve it at http://127.0.0.1:8000
```

`make build` builds without serving. Pages link to each other with relative
URLs, so `site/index.html` also works opened straight from disk, search
included.

The build stops with a message naming the file, and the line where there is
one, when a link or anchor is broken, a code block has no language, a heading
level is skipped, the front matter is invalid, or a page is missing from the
navigation in `content/_site.json`.

To publish under a sub-path, pass it to the build. Only `404.html`, which a
web server may return for any missing URL, uses absolute links:

```bash
.venv/bin/python tools/build.py --base-path /offsec-reference/
```

## Publishing

[`.github/workflows/pages.yml`](.github/workflows/pages.yml) runs the Python
tests, builds the site and publishes it to GitHub Pages on every push to
`main`; it can also be started from the repository's **Actions** tab. It reads
the base path from the Pages settings, so the site works at
`https://jyothendra-offsec.github.io/offsec-reference/` and on a custom domain.

One-time setup: in **Settings → Pages → Build and deployment**, set **Source**
to **GitHub Actions**. On GitHub Free, Pages is only available for public
repositories; a Pages site is public even when its repository is private.

## Tests

```bash
make test     # Python tests
make e2e      # browser tests: builds the site, then runs Chromium through Playwright
make check    # both
```

`make e2e` needs Node.js 18.17 or newer. Run `npm ci` and
`npx playwright install chromium` once first.

| Test | What it checks |
|---|---|
| `tests/test_sitegen.py` | Front matter, headings, callouts, code fences, links and content loading, including the cases that must stop the build. |
| `tests/test_build.py` | Builds the real site into a temporary folder: every page is written, each has one `h1`, unique ids and no skipped heading levels, every internal link and anchor resolves, JavaScript-only controls start hidden, review notes are counted, the search index covers every section and code line, and the output is reproducible. |
| `tests/test_contrast.py` | WCAG contrast of each text and background pair in the colour tokens (4.5:1 for text, 3:1 for the focus ring and text-field outlines). |
| `tests/test_content_preservation.py` | Compares `content/` with the original single-file layout at commit `42dec82`: every legacy command line and sentence must still be present. Deliberate differences are listed with reasons in `tests/content_preservation_exceptions.json`. |
| `tests/e2e/run.js` | The built site in Chromium at widths from 320 to 1920 px: no sideways scrolling, keyboard use of search, sidebar, mobile drawer and table of contents, copy buttons, the no-JavaScript fallback, reduced motion, and an axe-core scan with its WCAG 2.0 to 2.2 A and AA rules. |

## Repository layout

```text
content/            Markdown pages; _site.json sets the navigation, featured pages and tool sources
theme/templates/    Jinja2 page layouts and partials
theme/assets/css/   Design tokens (tokens.css) and component styles
theme/assets/js/    Search, navigation, table of contents, copy buttons; no framework
tools/build.py      Build command; the generator is in tools/sitegen/
tests/              Python tests; tests/e2e/ holds the browser tests
docs/               Redesign audit and design-system notes
site/               Build output, not committed
```

## Contributing

[Contributing](content/contributing.md) explains how to add a page, the
Markdown rules the build enforces, and how to flag a command that needs
review. Colours, type, components and accessibility decisions are described
in [docs/DESIGN-SYSTEM.md](docs/DESIGN-SYSTEM.md).

## License

Original project software uses the [MIT License](LICENSES/MIT.txt). Original documentation uses [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Third-party material retains its own terms. See the [licensing notice](LICENSE).
