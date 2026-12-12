# Routes — OffSec Reference

No client-side router. `tools/sitegen/__init__.py:build()` renders every route
server-side, once, to a static `.html` file (deterministic, no server, no
database — pure Python → static output, deployed to GitHub Pages). URL = page
id + `.html`, e.g. content `information-gathering/network-scanning.md` →
`information-gathering/network-scanning.html`.

## Templates (5 total — this is the complete set)
| Template | Used for | URL(s) |
| --- | --- | --- |
| `home.html` | The single home page | `index.html` |
| `doc.html` | **Every** content page — topic pages, category overview pages, and all ~210 generated tool pages | one per `content/**/*.md` page id, plus generated `tools/*` ids |
| `search.html` | The search results/empty shell (results render client-side from a prebuilt JSON index) | `search.html` |
| `404.html` | Not-found page | `404.html` |
| `redirect.html` | Thin meta-refresh/redirect stub for moved pages (`content/_redirects.json`) | one per redirect entry |

`doc.html` is the one template that must handle every content "shape" in the
site: a plain prose topic page, a category's own overview/index page, and a
data-driven generated tool reference page (with the `tool-meta` panel, flag
tables, and per-command verification badges) — see `page.tool_meta` /
`page.generated` branches inside it.

## Navigation structure (`content/_site.json` → `nav`)
24 top-level categories, each either a list of explicit content-page ids or
`"generated": "tools"` (the ~210-page Kali tool catalogue, built from
`content/_catalog/*.json` by `tools/sitegen/catalog.py`, not hand-written
Markdown):

```
- start (Start here): 3 pages
- information-gathering (Information gathering): 12 pages
- web-security (Web application security): 9 pages
- initial-access (Initial access): 4 pages
- defense-evasion (Defense evasion): 5 pages
- credentials (Credentials and authentication): 8 pages
- linux-security (Linux security): 14 pages
- windows-security (Windows security): 9 pages
- privilege-escalation (Privilege escalation): 3 pages
- active-directory (Active Directory): 18 pages
- database-security (Database security): 6 pages
- tunneling-and-pivoting (Tunneling and pivoting): 8 pages
- post-exploitation (Post-exploitation): 7 pages
- tools: GENERATED from content/_catalog (~210 tool pages)
- catalog (Pick a tool by evidence): 1 pages
- web (Access control review): 1 pages
- network (Network security): 1 pages
- windows (Windows internals): 1 pages
- cloud (Cloud security): 1 pages
- reporting (Reporting and remediation): 1 pages
- exercises (Exercise planning): 1 pages
- detection (Detection engineering): 2 pages
- learning (Certification and learning maps): 11 pages
- about (About): 3 pages
```

Within the generated `tools` category, `catalog.pages()` always emits exactly
these utility pages first, then one page per documented tool:
- `tools/index` — "All tools": filterable table of every tool (client-side JS filter, not server pagination)
- `tools/categories` — tools grouped by Kali menu / category
- `tools/<tool-id>` — one per tool, e.g. `tools/nmap`, `tools/bloodhound`

## Page "type" (drives which H2 sections are required/allowed — see `tools/sitegen/policy.py`)
- `overview` — a category's landing page (any `*/index.md`, or explicit `type: overview`)
- `topic` — a normal technical page; must have exactly these H2s in order: Overview, Purpose, Technical explanation, Relevant tools, Safe technical references, Important parameters, Common mistakes, Detection opportunities, Mitigation
- `guide` — project/meta pages about the reference itself (Getting started, Contributing, Content policy) — no sensitivity `class`, no fixed section list
- generated tool pages — structured from JSON, not Markdown; same `doc.html` template but a different internal content model (`page.tool_meta`)

## Content sensitivity `class` (shown as a badge on every topic page; gates whether code blocks/copy buttons are allowed — see theme.md icon note and `tools/sitegen/policy.py`)
Ascending sensitivity: `administration` < `defensive` < `assessment` < `lab-concept` (code allowed, no copy button) < `research`/`sensitive` (no code at all). Only the first three get a copy-to-clipboard button on their code blocks.
