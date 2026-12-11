---
title: Contributing
description: How to add or change a page — where the files go, the front matter, the Markdown rules the build enforces, review notes, and the checks to run before you commit.
---

The site is generated from the Markdown files in `content/` by a small Python
build in `tools/`. The build enforces the rules on this page. When one is
broken it stops and names the file, and the line where there is one, so a
broken link or an unlabelled code block never reaches the site.

## Scope of contributions

- Keep to the scope statement in [Getting started](getting-started.md):
  publicly documented techniques, used only against systems you own or are
  contracted to test. Nothing destructive, and nothing for mass or
  indiscriminate targeting.
- Say where a command comes from. Tool homepages are defined once under
  `sources` in `content/_site.json`, and a page lists the ones it uses under
  **Tool sources**.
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
| `content/linux-privilege-escalation/sudo.md` | `linux-privilege-escalation/sudo` | `linux-privilege-escalation/sudo.html` |

- File and folder names are lowercase words joined by hyphens, for example
  `file-transfer.md`.
- Every page is listed exactly once under `nav` in `content/_site.json`. That
  list sets the sidebar order and the previous and next links. A page that is
  missing from it stops the build.
- Each category folder has an `index.md` overview page, listed first in its
  category. The overview links to the category's other pages automatically,
  and only categories with an overview appear on the home page.
- `featured` in `content/_site.json` chooses the home page's **Featured pages**.

To add a page, create the file in its category folder, add its id to that
category's `pages` list where it should appear in the sidebar, then run
`make serve` and open it.

## Front matter

Every file starts with a front matter block between two `---` lines:

```text
---
title: Page title
description: One or two sentences on what the page covers.
status: unverified
related:
  - category/other-page
sources:
  - source-key
---
```

| Key | Needed | What it does |
|---|---|---|
| `title` | Always | Page heading, sidebar entry and search result title. |
| `description` | Always | Shown under the title, in category overviews and in search results; also the page's meta description. |
| `status` | Technical pages | One of `unverified`, `needs-review`, `verified`, or `deprecated`. See [review states](getting-started.md#page-review-states). |
| `related` | No | Page ids, listed under **Related pages**. |
| `sources` | No | Keys from `sources` in `content/_site.json`, listed under **Sources**. |
| `origin` | No | Where migrated text came from (legacy file and section). Not shown on the site. |
| `layout` | Home page only | `home`, used only by `content/index.md`. |

The front matter accepts a strict subset of YAML: `key: value`,
`key: "quoted value"`, and list items written as two spaces, a hyphen, a space
and the value. Put a value in double quotes when it contains a colon followed
by a space or a space followed by `#`, or when it starts with a character YAML
treats specially, such as `-`, `#`, `*` or `[`. The build names the line when
quotes are missing. Unknown keys also stop the build.

## Writing the body

- Do not add a level-1 heading: the title comes from the front matter.
  Sections start at `##`, and levels cannot be skipped, so `##` followed
  directly by `####` stops the build.
- `##` and `###` headings are listed under **On this page**. Heading ids follow
  GitHub's rules, so a `page.md#heading-id` link works on GitHub and on the
  site. Ids that start with `osr-` are reserved for the site itself.
- Link to another page through its Markdown file, with a path relative to the
  current file: `[Page title](../category/page.md#heading-id)`. The build
  checks that the page exists and, when the link names a heading, that the
  heading exists too.
- External links must start with `https://`, `http://` or `mailto:`.
- Raw HTML is shown as text rather than rendered, and images are not
  supported yet.

## Code blocks

Put every command in a fenced code block that names its language:

````text
```bash
COMMAND ARGUMENTS                          # what the line does
```
````

| Language id | Use it for |
|---|---|
| `bash` | Unix shell commands |
| `powershell` | PowerShell |
| `cmd` | Windows Command Prompt |
| `c` | C source code |
| `text` | Blocks that mix prompts from several shells, or hold notes rather than commands |

- A fence without a language, a language not in this table, or an indented
  code block stops the build. To support another language, add it to
  `LANGUAGES` in `tools/sitegen/markdown.py`.
- Use the prompts and the `UPPER_CASE` placeholders described under
  [Conventions](getting-started.md#conventions).
- Each block shows its language and gets a **Copy** button that copies the
  block exactly as written.

## Callouts

Callouts use GitHub's alert syntax, so they render on GitHub as well:

```text
> [!WARNING]
> Text of the warning.
```

The kinds are `NOTE`, `TIP`, `IMPORTANT`, `WARNING` and `CAUTION`. A quote
without a `[!KIND]` marker stays an ordinary quote.

## Review notes

Use **Needs review** for pages with an open technical concern. See
[Verification status](getting-started.md#verification-status). When a line has
a known or suspected problem, leave the line as it is and add a warning next
to it that starts with `**Needs review:**` and explains the concern:

```text
> [!WARNING]
> **Needs review:** what may be wrong, and how to check it.
```

The build numbers these notes, shows each page's count next to its title, and
prints the total for the whole site. Remove a note only once the concern has
been checked and the line fixed or confirmed.

## Build and check

```bash
make install    # once: create .venv and install the Python packages
make serve      # build, then serve the site at http://127.0.0.1:8000
make test       # generator, build, colour-contrast and content tests
make e2e        # browser tests: run `npm ci` and `npx playwright install chromium` once first
```

- `tests/test_content_preservation.py` compares `content/` with the original
  single-file layout at commit `42dec82`: every legacy command line and
  sentence must still be present. When you deliberately reword or remove
  legacy text, add an entry with the reason to
  `tests/content_preservation_exceptions.json`. Pages written new for the
  site, like this one, are listed there under `new_pages`.
- A page's **Updated** date is the date of the last commit that changed its
  file, so it appears once your change is committed.
