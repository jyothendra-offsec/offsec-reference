"""Unit tests for the site generator: front matter, Markdown rules, content loading."""
import json
import os
import sys
import tempfile
import textwrap
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from sitegen import content, frontmatter, highlight, markdown  # noqa: E402
from sitegen.errors import BuildError  # noqa: E402


class NoTools:
    """Stand-in for the tool registry: knows no tools."""
    anchor = {}


def make_page(pid, body="", **meta):
    # Overview pages skip the fixed topic sections, so a test body can be a single construct.
    meta = {"title": pid, "description": "About " + pid, "type": "overview", "class": "assessment", **meta}
    return content.Page(pid, pid + ".md", f"content/{pid}.md", meta, body)


def render(body, pid="cat/page", others=()):
    page = make_page(pid, textwrap.dedent(body))
    pages = {pid: page, **{oid: make_page(oid) for oid in others}}
    checks = markdown.render(page, pages, NoTools())
    return page, checks


class FrontMatter(unittest.TestCase):
    def test_reads_plain_quoted_and_list_values(self):
        text = ('---\ntitle: Sudo rights\ndescription: "Run: as root"\nrelated:\n'
                '  - a/b\n  - c/d\n---\nBody\n')
        meta, body = frontmatter.split(text, "x.md")
        self.assertEqual(meta, {"title": "Sudo rights", "description": "Run: as root",
                                "related": ["a/b", "c/d"]})
        self.assertEqual(body, "Body\n")

    def test_rejects_values_yaml_would_misread(self):
        for value in ("a: b", "#comment", "- item", "*bold*", "x #y", "[1]"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(BuildError, "double quotes"):
                    frontmatter.split(f"---\ntitle: {value}\n---\n", "x.md")

    def test_rejects_broken_front_matter(self):
        cases = {
            "no front matter": "# Title\n",
            "not closed": "---\ntitle: x\n",
            "duplicate key": "---\ntitle: a\ntitle: b\n---\n",
            "unsupported line": "---\ntitle: a\n  nested: b\n---\n",
            "bad json string": '---\ntitle: "unterminated\n---\n',
        }
        for name, text in cases.items():
            with self.subTest(name):
                with self.assertRaises(BuildError):
                    frontmatter.split(text, "x.md")


class Headings(unittest.TestCase):
    def test_ids_follow_github(self):
        cases = {
            "LD_PRELOAD / LD_LIBRARY_PATH (sudo env_keep)": "ld_preload--ld_library_path-sudo-env_keep",
            'AS-REP Roasting (users with "do not require preauth")':
                "as-rep-roasting-users-with-do-not-require-preauth",
            "sudo CVEs to check by version": "sudo-cves-to-check-by-version",
            "Pass-the-hash & pass-the-ticket": "pass-the-hash--pass-the-ticket",
        }
        for text, slug in cases.items():
            with self.subTest(text=text):
                self.assertEqual(markdown.slugify(text), slug)

    def test_repeated_headings_get_numbered_ids(self):
        page, _ = render("## Linux\n\n## Linux\n\n### Linux\n")
        self.assertEqual([h["id"] for h in page.headings], ["linux", "linux-1", "linux-2"])

    def test_heading_links_to_itself(self):
        page, _ = render("## Set up\n")
        self.assertIn('<h2 id="set-up"><a class="heading-link" href="#set-up">Set up</a></h2>', page.html)

    def test_heading_containing_a_link_is_not_wrapped(self):
        page, _ = render("## See [other](other.md)\n", others=("cat/other",))
        self.assertNotIn("heading-link", page.html)

    def test_rejects_bad_heading_structure(self):
        cases = {
            "h1 in body": "# Title\n",
            "skipped level": "## A\n\n#### B\n",
            "reserved id": "## OSR review 1\n",
        }
        for name, body in cases.items():
            with self.subTest(name):
                with self.assertRaises(BuildError):
                    render(body)

    def test_toc_lists_h2_and_h3_only(self):
        page, _ = render("## A\n\n### B\n\n#### C\n")
        self.assertEqual([h["text"] for h in page.toc], ["A", "B"])


class Callouts(unittest.TestCase):
    def test_alert_becomes_callout(self):
        page, _ = render("> [!TIP]\n> Use `sudo -l` first.\n")
        self.assertIn('<div class="callout callout-tip" role="note">', page.html)
        self.assertIn("<span>Tip</span>", page.html)
        self.assertNotIn("[!TIP]", page.html)

    def test_needs_review_note_is_numbered_and_counted(self):
        page, _ = render("> [!WARNING]\n> **Needs review:** check the flag.\n\n"
                         "> [!WARNING]\n> **Needs review:** and this one.\n")
        self.assertEqual(page.review_count, 2)
        self.assertIn('class="callout callout-review" role="note" id="osr-review-1"', page.html)
        self.assertIn('id="osr-review-2"', page.html)
        self.assertNotIn("<strong>Needs review:</strong>", page.html)

    def test_plain_warning_is_not_a_review_note(self):
        page, _ = render("> [!WARNING]\n> Destructive.\n")
        self.assertEqual(page.review_count, 0)
        self.assertIn("callout-warning", page.html)

    def test_ordinary_blockquote_is_kept(self):
        page, _ = render("> Just a quote.\n")
        self.assertIn("<blockquote>", page.html)


class Code(unittest.TestCase):
    def test_fence_gets_label_copy_button_and_highlighting(self):
        page, _ = render("```bash\nsudo -l   # list rights\n```\n")
        self.assertIn('<span class="code-lang">bash</span>', page.html)
        self.assertIn('<button type="button" class="code-copy" hidden aria-label="Copy bash code">', page.html)
        self.assertIn('<code class="language-bash">', page.html)
        self.assertIn('<span class="t-com"># list rights</span>', page.html)
        self.assertIn('<span class="t-cmd">sudo</span>', page.html)
        self.assertIn('<button type="button" class="code-wrap" hidden', page.html)

    def test_highlighting_keeps_the_exact_text(self):
        source = "PS> Get-Item 'C:\\x' | % { $_ }\nC:\\> dir & echo \"a<b>\"\n"
        page, _ = render(f"```text\n{source}```\n")
        code = page.html.split('<code class="language-text">')[1].split("</code>")[0]
        import html as html_module
        import re
        self.assertEqual(html_module.unescape(re.sub(r"<[^>]+>", "", code)), source.rstrip("\n"))

    def test_rejects_unlabelled_or_unknown_code(self):
        cases = {
            "no language": "```\nls\n```\n",
            "unknown language": "```cobol\nDISPLAY 1\n```\n",
            "indented block": "Text\n\n    ls -la\n",
        }
        for name, body in cases.items():
            with self.subTest(name):
                with self.assertRaises(BuildError):
                    render(body)


class Highlight(unittest.TestCase):
    """The command tokenizer: roles of words, and the text kept exactly."""

    def roles(self, src, lang="bash"):
        return [(cls, text) for cls, text in highlight.tokens(src, lang) if cls]

    def test_command_flags_values_placeholders_and_paths(self):
        roles = self.roles("sudo nmap -sV -p 22,80 --script=default <target> -oA scans/web")
        self.assertEqual(roles, [("t-cmd", "sudo"), ("t-cmd", "nmap"), ("t-flag", "-sV"), ("t-flag", "-p"),
                                 ("t-arg", "22,80"), ("t-flag", "--script=default"), ("t-ph", "<target>"),
                                 ("t-flag", "-oA"), ("t-path", "scans/web")])

    def test_pipes_start_a_new_command_and_redirections_are_operators(self):
        roles = self.roles("cat a.txt 2>&1 | grep -i x > out.txt")
        self.assertIn(("t-op", "2>&1"), roles)
        self.assertIn(("t-cmd", "grep"), roles)
        self.assertIn(("t-op", ">"), roles)

    def test_strings_comments_variables_and_loops(self):
        roles = self.roles('for h in $(cat hosts); do curl -s "http://$h/"; done # all')
        self.assertEqual(roles[:3], [("t-kw", "for"), ("t-var", "h"), ("t-kw", "in")])
        self.assertIn(("t-str", '"http://$h/"'), roles)
        self.assertIn(("t-com", "# all"), roles)

    def test_cmd_switches(self):
        roles = self.roles('netstat -ano | findstr /i "LISTENING"', "cmd")
        self.assertIn(("t-flag", "/i"), roles)
        self.assertIn(("t-cmd", "findstr"), roles)

    def test_powershell_cmdlets_and_parameters(self):
        roles = self.roles("Get-LocalGroupMember -Group Administrators", "powershell")
        self.assertIn(("t-cmd", "Get-LocalGroupMember"), roles)
        self.assertIn(("t-flag", "-Group"), roles)

    def test_every_language_keeps_the_exact_text(self):
        samples = ["a 'b c' \"d\\\"e\" <x y> \\\n  --f=g $(h) `i` ${j} # k\n",
                   "unterminated 'quote\n", "x <unclosed\n", "echo a&&b||c;d", "\t\n\n", ""]
        for lang in markdown.LANGUAGES:
            for src in samples:
                with self.subTest(lang=lang, src=src):
                    out = highlight.highlight(src, lang, markdown.LANGUAGES[lang][1]
                                              if lang not in ("bash", "cmd") else None)
                    lines = out.split("\n")
                    text = highlight.visible_text(out)
                    # One trailing newline ends the last line rather than opening a new one.
                    self.assertEqual(text, src[:-1] if src.endswith("\n") else src)
                    self.assertTrue(all(l.startswith('<span class="cl">') for l in lines))


class Links(unittest.TestCase):
    def test_page_links_become_relative_html(self):
        page, checks = render("[a](other.md#flags) [b](../top.md) [c](#local)\n",
                              others=("cat/other", "top"))
        self.assertIn('href="other.html#flags"', page.html)
        self.assertIn('href="../top.html"', page.html)
        self.assertIn(("cat/other", "flags", 1), checks)
        self.assertIn(("cat/page", "local", 1), checks)

    def test_external_links_are_kept(self):
        page, _ = render("[GTFOBins](https://gtfobins.github.io/)\n")
        self.assertIn('href="https://gtfobins.github.io/"', page.html)

    def test_rejects_unsafe_or_broken_links(self):
        cases = {
            "missing page": "[x](nowhere.md)\n",
            "not a page": "[x](notes.txt)\n",
            "unsupported scheme": "[x](ftp://example.com/file)\n",
            "image": "![x](https://example.com/a.png)\n",
        }
        for name, body in cases.items():
            with self.subTest(name):
                with self.assertRaises(BuildError):
                    render(body)

    def test_script_urls_never_become_links(self):
        page, _ = render("[x](javascript:alert(1)) [y](data:text/html,hi)\n")
        self.assertNotIn("<a ", page.html)

    def test_raw_html_is_escaped(self):
        page, _ = render("<script>alert(1)</script>\n")
        self.assertNotIn("<script>", page.html)
        self.assertIn("&lt;script&gt;", page.html)


class Tables(unittest.TestCase):
    def test_table_scrolls_in_a_labelled_region(self):
        page, _ = render("## Ports\n\n| Port | Service |\n|---|---|\n| 22 | ssh |\n")
        self.assertIn('<div class="table-wrap" role="region" tabindex="0" aria-label="Ports">', page.html)


class SearchSections(unittest.TestCase):
    def test_sections_hold_prose_and_code(self):
        page, _ = render("Intro text.\n\n## Listing\n\nRun this:\n\n```bash\nls -la\n```\n\n"
                         "### Options\n\n#### Detail\n\nMore.\n")
        top, listing, options = page.sections
        self.assertEqual(top["id"], "")
        self.assertEqual(top["text"], "About cat/page Intro text.")
        self.assertEqual((listing["id"], listing["title"]), ("listing", "Listing"))
        self.assertEqual(listing["text"], "Run this: ls -la")
        # h4 text is not a section of its own; it stays searchable inside the h3.
        self.assertEqual((options["title"], options["text"]), ("Options", "Detail More."))


class Loading(unittest.TestCase):
    """content.load() cross-checks the manifest against the files."""

    def make_site(self, files, nav):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        files = {"index.md": "---\ntitle: Home\ndescription: Home page.\nlayout: home\n---\n", **files}
        for rel, text in files.items():
            path = os.path.join(tmp.name, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        with open(os.path.join(tmp.name, "_site.json"), "w", encoding="utf-8") as f:
            json.dump({"title": "t", "nav": nav}, f)
        with open(os.path.join(tmp.name, "_references.json"), "w", encoding="utf-8") as f:
            json.dump({"ref-a": {"title": "A", "url": "https://example.org/a"}}, f)
        return tmp.name

    @staticmethod
    def doc(extra=""):
        return f"---\ntitle: Page\ndescription: A page.\ntype: overview\nclass: assessment\n{extra}---\nBody.\n"

    def test_valid_site_loads_in_nav_order(self):
        root = self.make_site({"a/index.md": self.doc(), "a/two.md": self.doc(), "a/one.md": self.doc()},
                              [{"id": "a", "title": "A", "pages": ["a/index", "a/two", "a/one"]}])
        site = content.load(root)
        self.assertEqual([p.id for p in site.ordered()], ["a/index", "a/two", "a/one"])
        self.assertIs(site.categories[0].index, site.pages["a/index"])

    def test_rejects_inconsistent_content(self):
        nav = [{"id": "a", "title": "A", "pages": ["a/one"]}]
        cases = {
            "orphan page": ({"a/one.md": self.doc(), "a/two.md": self.doc()}, nav),
            "missing file": ({}, nav),
            "unknown key": ({"a/one.md": self.doc("author: me\n")}, nav),
            "bad status": ({"a/one.md": self.doc("status: verified\n")}, nav),
            "invalid review date": ({"a/one.md": self.doc("last_verified: 2025-02-30\n")}, nav),
            "invalid platform": ({"a/one.md": self.doc("platform: Windows\n")}, nav),
            "unknown technique": ({"a/one.md": self.doc("attack:\n  - T0000\n")}, nav),
            "missing related": ({"a/one.md": self.doc("related:\n  - a/none\n")}, nav),
            "unknown reference": ({"a/one.md": self.doc("references:\n  - ref-none\n")}, nav),
            "missing class": ({"a/one.md": "---\ntitle: Page\ndescription: A page.\n---\nBody.\n"}, nav),
            "bad file name": ({"a/One Page.md": self.doc()},
                              [{"id": "a", "title": "A", "pages": ["a/One Page"]}]),
            "index not first": ({"a/one.md": self.doc(), "a/index.md": self.doc()},
                                [{"id": "a", "title": "A", "pages": ["a/one", "a/index"]}]),
        }
        for name, (files, case_nav) in cases.items():
            with self.subTest(name):
                root = self.make_site(files, case_nav)
                with self.assertRaises(BuildError):
                    content.load(root)


if __name__ == "__main__":
    unittest.main()
