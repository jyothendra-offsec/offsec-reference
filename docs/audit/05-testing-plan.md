# Testing plan

## Baseline (before any change)

| Suite | Command | Result |
|---|---|---|
| Python (`unittest`) | `make test` | 45 tests, all passed |
| Browser (Playwright + axe-core) | `make e2e` | 19 tests, all passed |
| Build | `make build` | 57 pages, 11 *Needs review* notes |

Existing tests are kept. Where content changes on purpose (the safety
conversion), the content-preservation test gets reasoned exceptions rather
than being weakened or removed.

## New and extended tests

| Requirement | Test | Where |
|---|---|---|
| Content completeness | Every topic page has the standard sections in order; no section is empty; every page has a classification. | `tests/test_content.py` |
| Safety policy | No code block is classed `sensitive`; blocks on lab/sensitive/research pages declare a class; copy buttons appear only on safe classes. | `tests/test_content.py`, `tests/test_build.py` |
| Secrets and lab data | No private keys, cloud or GitHub tokens, NTLM hashes or IPv4 addresses outside documentation ranges in tracked files. | `tests/test_secrets.py` |
| PDF traceability | Every manifest section resolves to a destination page and anchor or a reasoned exclusion; every destination exists; manifests match the recorded PDF hashes and page counts. | `tests/test_traceability.py` |
| Navigation coverage | Every page is in the navigation exactly once; every redirect target exists; no redirect shadows a page. | `tests/test_sitegen.py` |
| Internal links and anchors | Every `href`/`src`/`action` in the output resolves, including redirects and tool pages. | `tests/test_build.py` |
| Search indexing | Every page, section, command line and tool entry is in the index. | `tests/test_build.py` |
| Code-block rendering | Language label, class label, highlighting, copy button only where allowed, parameter tables. | `tests/test_sitegen.py` |
| HTML sanitization / XSS | Raw HTML, `<script>`, event handlers and `javascript:`/`data:` links in Markdown and front matter are escaped or rejected; template variables are escaped. | `tests/test_security.py` |
| Path traversal | Symlinks in `content/` or `theme/` are rejected; links cannot escape `content/`; `--out` refuses non-build directories. | `tests/test_security.py` |
| Template security | Autoescape on; `|safe` only on generator output; CSP and referrer meta present on every page; no inline scripts. | `tests/test_security.py` |
| Build reproducibility | Two builds are byte-identical. | `tests/test_build.py` |
| GitHub Actions configuration | Actions pinned by SHA; least-privilege permissions; `persist-credentials: false`; Dependabot covers pip, npm and actions. | `tests/test_workflows.py` |
| Contrast | Both themes, all text/surface pairs, 4.5:1 text, 3:1 non-text. | `tests/test_contrast.py` |
| Responsiveness | No horizontal overflow at 320, 375, 768, 1024, 1440, 1920 px on every page. | `tests/e2e/run.js` |
| Accessibility | axe-core WCAG 2.2 A/AA in both themes; keyboard paths for theme switch and navigation filter. | `tests/e2e/run.js` |
| Dependency audit | `pip-audit -r requirements.txt` and `npm audit` with no known vulnerabilities. | CI `ci.yml` |

## Limits

- Browser tests run in Chromium only.
- Automated accessibility checks cover part of WCAG; no screen-reader session
  was run.
- Commands are checked against tool help output and official documentation
  where reachable; nothing is executed against a target.
