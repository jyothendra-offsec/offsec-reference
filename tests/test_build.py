"""Builds the real site into a temporary folder and checks the output."""
import filecmp
import glob
import html.parser
import json
import os
import posixpath
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from markdown_it import MarkdownIt

from sitegen import build  # noqa: E402

# Elements that need JavaScript; the HTML must start them hidden.
JS_ONLY = [
    ("button", "search-trigger"),
    ("button", "nav-open"),
    ("button", "sidebar-close"),
    ("button", "code-copy"),
    ("form", "home-search"),
    ("form", "search-page-form"),
]


class PageParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.refs, self.headings, self.js_only = [], [], [], []
        self.in_main = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        for key in ("href", "src"):
            if a.get(key) and tag in ("a", "link", "script", "form", "img"):
                self.refs.append(a[key])
        if tag == "form" and a.get("action"):
            self.refs.append(a["action"])
        if tag == "main":
            self.in_main = True
        if self.in_main and re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        classes = (a.get("class") or "").split()
        for js_tag, js_class in JS_ONLY:
            if tag == js_tag and js_class in classes:
                self.js_only.append((js_class, "hidden" in a))

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "site")
        cls.site = build(ROOT, cls.out)
        cls.files = {}
        for path in glob.glob(os.path.join(cls.out, "**", "*.html"), recursive=True):
            url = os.path.relpath(path, cls.out).replace(os.sep, "/")
            parser = PageParser()
            with open(path, encoding="utf-8") as f:
                parser.feed(f.read())
            cls.files[url] = parser

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_rendered_fences_match_markdown(self):
        markdown = MarkdownIt("commonmark")
        for page in self.site.pages.values():
            with self.subTest(url=page.url):
                with open(os.path.join(self.out, page.url), encoding="utf-8") as rendered:
                    blocks = re.findall(r'<pre class="code(?: is-numbered)?"[^>]*><code[^>]*>(.*?)</code></pre>',
                                        rendered.read(), re.S)
                actual = [html.unescape(re.sub(r"<[^>]+>", "", block)) for block in blocks]
                expected = [token.content.rstrip("\n").expandtabs(4)
                            for token in markdown.parse(page.body) if token.type == "fence"]
                self.assertEqual(actual, expected)

    def test_every_page_is_written(self):
        expected = {p.url for p in self.site.ordered()} | {"index.html", "search.html", "404.html"}
        expected |= {old + ".html" for old in self.site.redirects}
        self.assertEqual(set(self.files), expected)

    def test_one_h1_and_unique_ids(self):
        for url, page in self.files.items():
            with self.subTest(url):
                self.assertEqual(page.headings.count(1), 1)
                dupes = sorted({i for i in page.ids if page.ids.count(i) > 1})
                self.assertFalse(dupes, f"duplicate ids: {dupes}")

    def test_headings_never_skip_a_level(self):
        for url, page in self.files.items():
            with self.subTest(url):
                previous = 0
                for level in page.headings:
                    self.assertLessEqual(level, previous + 1, f"h{previous} followed by h{level}")
                    previous = level

    def test_internal_links_and_anchors_resolve(self):
        for url, page in self.files.items():
            for ref in page.refs:
                if ref.startswith(("https://", "http://", "mailto:")):
                    continue
                with self.subTest(url=url, ref=ref):
                    if ref.startswith("#"):  # same page
                        self.assertIn(ref[1:], page.ids)
                        continue
                    if url == "404.html":
                        self.assertTrue(ref.startswith("/"), "404.html uses absolute URLs")
                        ref = ref[1:]
                        target, _, fragment = ref.partition("#")
                    else:
                        self.assertFalse(ref.startswith("/"), "pages use relative URLs")
                        target, _, fragment = ref.partition("#")
                        target = posixpath.normpath(posixpath.join(posixpath.dirname(url), target)) if target else url
                    target = target.split("?")[0]
                    self.assertTrue(os.path.isfile(os.path.join(self.out, target)), f"missing {target}")
                    if fragment and target.endswith(".html"):
                        self.assertIn(fragment, self.files[target].ids)

    def test_controls_that_need_javascript_start_hidden(self):
        seen = set()
        for url, page in self.files.items():
            for name, hidden in page.js_only:
                seen.add(name)
                self.assertTrue(hidden, f"{url}: .{name} must carry the hidden attribute")
        self.assertEqual(seen, {name for _, name in JS_ONLY})

    def test_review_notes_are_counted(self):
        # A note shown as an example inside a code fence is not a note.
        fence = re.compile(r"^(`{3,}|~{3,})[^\n]*\n.*?^\1[`~]*[ \t]*$", re.S | re.M)
        expected = 0
        for path in glob.glob(os.path.join(ROOT, "content", "**", "*.md"), recursive=True):
            with open(path, encoding="utf-8") as f:
                text = fence.sub("", f.read())
            expected += len(re.findall(r"^> \*\*Needs review:\*\*", text, re.M))
        self.assertGreater(expected, 0)
        self.assertEqual(sum(p.review_count for p in self.site.ordered()), expected)

    def test_search_index_covers_every_section_and_command(self):
        (index_path,) = glob.glob(os.path.join(self.out, "assets", "search-index.*.js"))
        with open(index_path, encoding="utf-8") as f:
            text = f.read()
        prefix = "window.OSR_SEARCH_INDEX="
        self.assertTrue(text.startswith(prefix))
        data = json.loads(text[len(prefix):].rstrip().rstrip(";"))
        pages = {row[0]: i for i, row in enumerate(data["pages"])}
        records = {(data["pages"][r[0]][0], r[1]): r for r in data["records"]}
        for page in self.site.ordered():
            with self.subTest(page.id):
                self.assertIn(page.url, pages)
                self.assertIn((page.url, ""), records)
                for heading in page.toc:
                    self.assertIn((page.url, heading["id"]), records)
                text = " ".join(r[3] for key, r in records.items() if key[0] == page.url)
                for block in re.findall(r"^```[a-z]+\n(.*?)^```", page.body, re.S | re.M):
                    for line in block.splitlines():
                        line = " ".join(line.split())
                        if line:
                            self.assertIn(line, text)

    def test_build_is_reproducible(self):
        with tempfile.TemporaryDirectory() as other:
            again = os.path.join(other, "site")
            build(ROOT, again)
            compared = filecmp.dircmp(self.out, again)

            def differences(cmp):
                found = cmp.left_only + cmp.right_only + cmp.diff_files
                for sub in cmp.subdirs.values():
                    found += differences(sub)
                return found

            self.assertEqual(differences(compared), [])

    def test_base_path_only_changes_the_404_page(self):
        with tempfile.TemporaryDirectory() as other:
            out = os.path.join(other, "site")
            build(ROOT, out, base_path="/offsec-reference/")
            with open(os.path.join(out, "404.html"), encoding="utf-8") as f:
                page = f.read()
            self.assertIn('href="/offsec-reference/getting-started.html"', page)
            self.assertTrue(filecmp.cmp(os.path.join(out, "index.html"),
                                        os.path.join(self.out, "index.html"), shallow=False))


if __name__ == "__main__":
    unittest.main()
