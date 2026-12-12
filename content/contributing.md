---
title: Contributing
description: How to add or change a page — where the files go, the front matter, the Markdown rules the build enforces, classes, references, source traceability, and the checks to run before you commit.
type: guide
related:
  - content-policy
  - getting-started
---

The site is generated from the Markdown files in `content/` by a small Python
build in `tools/`. The build enforces the rules on this page. When one is
broken it stops and names the file, and the line where there is one, so a
broken link, an unlabelled code block or an unclassified command never
reaches the site.

## Scope of contributions

- Follow the [content policy](content-policy.md). Commands belong only on
  Administration, Defensive, Assessment and Lab concept pages; Sensitive and
  Research pages explain the concept, the detection and the mitigation.
- Say where a statement comes from. References are defined once in
  `content/_references.json`, and a page lists the ones it uses under
  `references`.
- Never invent a command or an option. Check each option against the tool's
  help output or official documentation, and record the source in the tool's
  `checked` field.
- Do not delete or quietly rewrite a command you think is wrong. Leave it and
  add a [review note](#review-notes).
- Do not shorten a page by dropping technical detail. Split it into two pages
  instead.

## Where pages live

Each page is one Markdown file. Its path below `content/`, without `.md`, is
the page id, and the generated page has the same path with `.html`:

| Source file | Page id | Generated page |
|---|---|---|
| `content/getting-started.md` | `getting-started` | `getting-started.html` |
| `content/linux-security/sudo.md` | `linux-security/sudo` | `linux-security/sudo.html` |

- File and folder names are lowercase words joined by hyphens, for example
  `file-transfer.md`.
- Every page is listed exactly once under `nav` in `content/_site.json`. That
  list sets the sidebar order and the previous and next links. A page that is
  missing from it stops the build.
- Each category folder has an `index.md` overview page, listed first in its
  category. The overview links to the category's other pages automatically,
  and only categories with an overview appear on the home page.
- `featured` in `content/_site.json` chooses the home page's featured pages,
  and `resources` chooses the research resources it lists.
- When a page moves, add its old id to `content/_redirects.json` so existing
  links keep working.
- The [Security tools](tools/index.md) pages are generated from
  `content/_tools.json`; edit that file, not the HTML.

## Front matter

Every file starts with a front matter block between two `---` lines:

```text class=administration
---
title: Page title
description: One or two sentences on what the page covers.
class: assessment
status: unverified
related:
  - category/other-page
references:
  - reference-key
---
```

| Key | Needed | What it does |
|---|---|---|
| `title` | Always | Page heading, sidebar entry and search result title. |
| `description` | Always | Shown under the title, in category overviews and in search results; also the page's meta description. |
| `class` | Technical pages | One of `administration`, `defensive`, `assessment`, `lab-concept`, `sensitive`, `research`. See the [content policy](content-policy.md). |
| `type` | No | `topic` (default), `overview` (default for `index.md`) or `guide` (project pages such as this one; takes no class). |
| `status` | Technical pages | One of `unverified`, `needs-review`, `verified`, or `deprecated`. See [review states](getting-started.md#page-review-states). `verified` also needs `last_verified`, `environment`, `evidence` and `references`. |
| `related` | Topic pages | Page ids, listed under **Related topics**. |
| `references` | Topic pages | Keys from `content/_references.json`, listed under **References**. |
| `origin` | No | Where migrated legacy text came from. Not shown on the site. |
| `layout` | Home page only | `home`, used only by `content/index.md`. |

The front matter accepts a strict subset of YAML: `key: value`,
`key: "quoted value"`, and list items written as two spaces, a hyphen, a space
and the value. Put a value in double quotes when it contains a colon followed
by a space or a space followed by `#`, or when it starts with a character YAML
treats specially, such as `-`, `#`, `*` or `[`. The build names the line when
quotes are missing. Unknown keys also stop the build.

## Page structure

Topic pages use the same sections in the same order, as level-2 headings:
Overview, Purpose, Technical explanation, Relevant tools, Safe technical
references, Important parameters, Common mistakes, Detection opportunities and
Mitigation. The build adds the title, References, Related topics and Source
notes. A topic page with missing, extra or reordered level-2 headings stops
the build; use level-3 headings inside a section.

## Writing the body

- Do not add a level-1 heading: the title comes from the front matter.
  Levels cannot be skipped, so `##` followed directly by `####` stops the
  build.
- `##` and `###` headings are listed under **On this page**. Heading ids follow
  GitHub's rules, so a `page.md#heading-id` link works on GitHub and on the
  site. Ids that start with `osr-` are reserved for the site itself.
- Link to another page through its Markdown file, with a path relative to the
  current file: `[Page title](../category/page.md#heading-id)`. The build
  checks that the page exists and, when the link names a heading, that the
  heading exists too.
- Link to a tool with `[Nmap](tool:nmap)`. The build checks the tool id and
  lists the page under **Covered in** on the tool's entry.
- External links must start with `https://`, `http://` or `mailto:`.
- Raw HTML is shown as text rather than rendered, and images are not
  supported.

## Code blocks

Put every command in a fenced code block that names its language, and add a
class when the block is less sensitive than the page:

````text class=administration
```bash class=assessment
nmap -sV -p 22,80 <target>
```
````

| Language id | Use it for |
|---|---|
| `bash` | Unix shell commands |
| `powershell` | PowerShell |
| `cmd` | Windows Command Prompt |
| `sql` | SQL statements |
| `kql` | Kusto queries (Microsoft Sentinel and Defender) |
| `yaml`, `json`, `ini`, `xml` | Configuration files and rules |
| `python`, `c` | Source code |
| `text` | Output, notes, or blocks that are not commands |

- A fence without a language, a language not in this table, or an indented
  code block stops the build. To support another language, add it to
  `LANGUAGES` in `tools/sitegen/markdown.py`.
- A block without `class=` takes the page's class. A block may not be more
  sensitive than its page, and Sensitive or Research blocks are refused.
- Use the `<placeholder>` style described under
  [Placeholders](getting-started.md#placeholders). Do not put shell prompts
  in blocks that have a copy button.

## Callouts

Callouts use GitHub's alert syntax, so they render on GitHub as well:

```text class=administration
> [!WARNING]
> Text of the warning.
```

The kinds are `NOTE`, `TIP`, `IMPORTANT`, `WARNING` and `CAUTION`. A quote
without a `[!KIND]` marker stays an ordinary quote.

## Review notes

Technical pages stay **Unverified** until their commands are re-tested; see
[Verification status](getting-started.md#verification-status). When a line has
a known or suspected problem, leave the line as it is and add a warning next
to it that starts with `**Needs review:**` and explains the concern:

```text class=administration
> [!WARNING]
> **Needs review:** what may be wrong, and how to check it.
```

The build numbers these notes, shows each page's count next to its title, and
prints the total for the whole site. Remove a note only once the concern has
been checked and the line fixed or confirmed.

## Source traceability

Every section of the source PDFs is mapped to the page that covers it in
`sources/traceability.json`. When you move or split a page, update the
mapping; the build fails if a mapped page or heading no longer exists. To
regenerate the inventory after a change:

```bash class=administration
python tools/pdf_inventory.py report
```

## Build and check

```bash class=administration
make install
make serve
make test
make e2e
```

`make install` creates `.venv` and installs the pinned Python packages;
`make serve` builds the site and serves it at `http://127.0.0.1:8000`;
`make test` runs the generator, build, content, security and contrast tests;
`make e2e` runs the browser tests (run `npm ci` and
`npx playwright install chromium` once first).

- `tests/test_content_preservation.py` compares `content/` with the original
  single-file layout at commit `42dec82`. Text that was deliberately removed
  or reworded, for example commands converted to concepts under the content
  policy, is listed with the reason in
  `tests/content_preservation_exceptions.json`.
- A page's **Updated** date is the date of the last commit that changed its
  file, so it appears once your change is committed.
