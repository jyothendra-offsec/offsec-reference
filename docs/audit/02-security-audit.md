# Security audit report

- **Audited commit:** `7ff3ffe`
- **Scope:** repository and CI configuration, the Python generator, templates,
  client-side scripts, static hosting on GitHub Pages, and the content itself.
- **Severity scale:** High (exploitable or supply-chain exposure with write
  access), Medium (weakens a control or a likely footgun), Low (hardening).
- Fixes are implemented in this branch; [`docs/SECURITY.md`](../SECURITY.md)
  records the resulting controls.

## Findings

| # | Area | Finding | Severity | Fix |
|---|---|---|---|---|
| S1 | CI | Third-party actions are pinned to mutable tags (`actions/checkout@v7`, `setup-python@v7`, `configure-pages@v6`, `upload-pages-artifact@v5`, `deploy-pages@v5`). A moved or compromised tag runs new code with the job's token. | High | Pin every action to a full commit SHA with the version in a comment; let Dependabot propose updates. |
| S2 | CI | `pages: write` and `id-token: write` are granted at workflow level, so the **build** job, which installs PyPI packages and runs tests, also holds the OIDC and Pages-deploy permissions. | High | `permissions: {}` at workflow level; build job `contents: read`, `pages: read`; only the deploy job gets `pages: write` and `id-token: write`. |
| S3 | CI | `actions/checkout` keeps the job token in `.git/config` (default `persist-credentials: true`) for every later step. | Medium | `persist-credentials: false`. |
| S4 | CI | Tests run only on push to `main`; pull requests are never checked. | Medium | New `ci.yml` on `pull_request` and pushes, read-only token. |
| S5 | Supply chain | No dependency update automation; no vulnerability audit of Python or npm dependencies. | Medium | Dependabot for `pip`, `npm`, `github-actions`; `pip-audit` and `npm audit` in CI. |
| S6 | Supply chain | `requirements.txt` pins versions but not hashes, so a replaced artefact on the index would install. | Medium | Hash-pinned requirements installed with `--require-hashes`. |
| S7 | Code scanning | No static analysis. | Low | CodeQL for Python, JavaScript and Actions workflows. |
| S8 | Secrets | No secret scanning in CI, and `.gitignore` has no patterns for keys, `.env` files or local source documents. GitHub's repository-level secret scanning and push protection are settings, not files. | Medium | A dependency-free secret-pattern test in the Python suite (runs in CI on every push and pull request), `.gitignore` patterns, and the repository settings documented in `docs/SECURITY.md`. |
| S9 | Generator | `build()` runs `shutil.rmtree(out_dir)` on whatever `--out` names. `python tools/build.py --out .` deletes the repository; `--out ~` deletes the home directory. | Medium | Only clear a directory that is empty or carries the generator's own marker file; refuse the repository root, its ancestors, and the filesystem root. |
| S10 | Generator | Content loading follows symbolic links, so a symlinked `.md` file can publish any readable file on the build machine. | Low | Reject symlinks under `content/` and `theme/`; require every source path to resolve inside its folder. |
| S11 | Generator | `--base-path` is written into `404.html` links unvalidated. It comes from the Pages settings, but nothing stops a malformed value. | Low | Validate against `^/([A-Za-z0-9._~-]+/)*$`. |
| S12 | Front end | No Content Security Policy. An inline `<script>` in `base.html` would also block a strict policy. | Medium | Remove the inline script; add a meta CSP (`script-src 'self'`, no inline script, no `eval`, `object-src 'none'`, `base-uri 'none'`, `form-action 'self'`). |
| S13 | Front end | No explicit referrer policy. | Low | `<meta name="referrer" content="strict-origin-when-cross-origin">`. |
| S14 | Content | Pages publish ready-to-run offensive one-liners (reverse shells, credential dumping, persistence, UAC bypass) with copy buttons. This conflicts with the project's Phase 4 content-safety policy. | Medium | Classify every page; convert sensitive techniques to concept, detection and mitigation; offer copy buttons only on safe classes. |
| S15 | Disclosure | No security policy telling people how to report a problem. | Low | `docs/SECURITY.md` (GitHub reads it as the repository's policy). |

## Checked and found sound

| Control | Evidence |
|---|---|
| Raw HTML in Markdown | `MarkdownIt("commonmark", {"html": False})` in `markdown.py`; raw HTML is escaped as text. |
| Link schemes | markdown-it's `validateLink` drops `javascript:`, `vbscript:`, `file:` and non-image `data:` URLs; `_resolve_href` additionally allows only `http`, `https`, `mailto`. |
| Images | Rejected at build time, so no remote image loads or tracking pixels. |
| Template escaping | `select_autoescape(["html"])`; the only `|safe` is the generator's own Markdown output. |
| Code highlighting | Pygments escapes all text; `HtmlFormatter(nowrap=True)` emits classes, no inline styles. |
| Subprocess use | `gitinfo.py` passes an argument list to `subprocess.run`, no shell, fixed arguments. |
| Path traversal in links | Page links resolve to keys of an in-memory page dictionary, never to filesystem paths. |
| DOM XSS | `search.js`, `nav.js`, `toc.js`, `copy.js` build DOM with `textContent` and `createElement`; no `innerHTML`, `eval`, `document.write` or string-built handlers. The `?q=` parameter only reaches `input.value`, `textContent` and `document.title`. |
| Third-party resources | None at runtime: no CDN fonts, scripts, analytics or embeds. |
| Tabnabbing | No `target="_blank"` links; `window.open` uses `noopener`. |
| npm dependencies | Exact versions with integrity hashes in `package-lock.json`; development only. |

## Static hosting (GitHub Pages)

GitHub Pages does not let a site set its own HTTP response headers, so
headers such as `Content-Security-Policy`, `Permissions-Policy`,
`X-Content-Type-Options` and `Strict-Transport-Security` (on custom domains)
cannot be configured from this repository. What can be done in the page:

| Control | In the page? | Notes |
|---|---|---|
| Content-Security-Policy | Partly | Via `<meta http-equiv>`. `frame-ancestors`, `sandbox` and `report-uri` are ignored in a meta policy, so clickjacking protection needs a header. |
| Referrer-Policy | Yes | `<meta name="referrer">`. |
| Permissions-Policy | No | Header only. The site uses no powerful features. |
| X-Content-Type-Options | No | Header only. |
| HTTPS | Setting | "Enforce HTTPS" in Settings → Pages. |
| HSTS | Host | Not configurable by the site owner. Whether `github.io` is preloaded was not verified from this environment. |

[`docs/SECURITY.md`](../SECURITY.md) lists the headers to add when the site is
put behind a CDN or another host that supports them.

## Sources

- [GitHub community: HTTP headers on Pages](https://github.com/orgs/community/discussions/54257)
- [GitHub community: HSTS and security headers for Pages with custom domains](https://github.com/orgs/community/discussions/4444)
- [GitHub Docs: securing your Pages site with HTTPS](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https)
- [MDN: CSP `frame-ancestors`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors)
- [MDN: CSP `sandbox`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Security-Policy/sandbox)
- [GitHub Docs: push protection](https://docs.github.com/en/code-security/concepts/secret-security/push-protection)
