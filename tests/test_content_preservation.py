"""Content-preservation test for the move from six long files to content/.

The legacy Markdown at the baseline commit is the reference. The test proves
that the restructured content/ tree did not lose anything:

* Code: every non-empty line of every legacy code block must still appear as a
  code line in content/, at least as many times as before (duplicates are
  counted, so de-duplicating a command would fail the test).
* Prose: every sentence of every legacy paragraph, list item, heading and
  table cell must still appear in content/ (page bodies, titles and
  descriptions), after whitespace normalisation.

Deliberate changes (rewritten cross-references, renamed headings, the stray
fence fix, the replaced layout tree) are listed with a reason in
content_preservation_exceptions.json. The test also fails when an exception is
stale: its old text still exists, or its stated replacement does not.

Pages written new for the site (listed under "new_pages", each with a reason)
are left out of the comparison, so their text can neither stand in for lost
legacy text nor make an exception look stale. A listed page may not carry an
"origin" key, which marks migrated text.

Run with: python -m unittest tests.test_content_preservation
"""
import collections
import json
import os
import re
import subprocess
import unittest

from markdown_it import MarkdownIt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
EXCEPTIONS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "content_preservation_exceptions.json")
LEGACY_FILES = [
    "README.md",
    "information-gathering/information-gathering.md",
    "privilege-escalation/linux-privesc.md",
    "privilege-escalation/windows-privesc.md",
    "privilege-escalation/active-directory-privesc.md",
    "tunneling/tunneling-pivoting.md",
    "post-exploitation/post-exploitation.md",
]
ALERT = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*")
HEADING_NUMBER = re.compile(r"^(\d+\.|[a-z]\))\s+")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z*`(\[])")


def parser():
    return MarkdownIt("commonmark", {"html": False}).enable("table")


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def inline_text(tok):
    out = []
    for child in tok.children or []:
        if child.type in ("text", "code_inline"):
            out.append(child.content)
        elif child.type in ("softbreak", "hardbreak"):
            out.append(" ")
        elif child.type == "image":
            out.append(child.content)
    return norm("".join(out))


def extract(md_text):
    """Return (code_lines, prose_blocks) for a Markdown document."""
    code, prose = [], []
    tokens = parser().parse(md_text)
    for i, tok in enumerate(tokens):
        if tok.type in ("fence", "code_block"):
            code.extend(l.strip() for l in tok.content.split("\n") if l.strip())
        elif tok.type == "inline":
            text = inline_text(tok)
            if i > 0 and tokens[i - 1].type == "heading_open":
                text = HEADING_NUMBER.sub("", text)
            text = ALERT.sub("", text)
            if text:
                prose.append(text)
    return code, prose


def split_front_matter(text):
    if not text.startswith("---\n"):
        return {}, text
    end = text.index("\n---\n", 4)
    meta = {}
    for line in text[4:end].split("\n"):
        m = re.match(r"^(title|description):\s*(.*)$", line)
        if m:
            value = m.group(2)
            meta[m.group(1)] = json.loads(value) if value.startswith('"') else value
    return meta, text[end + 5:]


def sentences(block):
    return [s for s in SENTENCE_END.split(block) if s.strip()]


def git_show(path, rev):
    return subprocess.run(["git", "-C", ROOT, "show", f"{rev}:{path}"],
                          check=True, capture_output=True, text=True).stdout


class ContentPreservation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(EXCEPTIONS, encoding="utf-8") as f:
            cls.exc = json.load(f)
        rev = cls.exc["baseline"]
        try:
            legacy = {p: git_show(p, rev) for p in LEGACY_FILES}
        except (OSError, subprocess.CalledProcessError) as e:
            raise unittest.SkipTest(f"baseline {rev} not available: {e}")
        cls.old_code, cls.old_prose = [], []
        for path, text in legacy.items():
            code, prose = extract(text)
            cls.old_code.extend(code)
            cls.old_prose.extend((path, b) for b in prose)

        new_pages = {e["path"] for e in cls.exc.get("new_pages", [])}
        new_code, new_prose = [], []
        for dirpath, _, files in os.walk(CONTENT):
            for name in sorted(files):
                rel = os.path.relpath(os.path.join(dirpath, name), CONTENT).replace(os.sep, "/")
                if not name.endswith(".md") or rel in new_pages:
                    continue
                with open(os.path.join(dirpath, name), encoding="utf-8") as f:
                    meta, body = split_front_matter(f.read())
                code, prose = extract(body)
                new_code.extend(code)
                new_prose.extend(prose)
                new_prose.extend(norm(meta[k]) for k in ("title", "description") if k in meta)
        cls.new_code = collections.Counter(new_code)
        # Blocks are joined with a separator so a sentence cannot match across
        # two unrelated blocks.
        cls.corpus = " ¶ ".join(new_prose)

    # -- prose --------------------------------------------------------------
    def test_every_legacy_sentence_is_preserved(self):
        allowed = {norm(e["old"]) for e in self.exc["prose"]}
        missing = []
        for path, block in self.old_prose:
            for s in sentences(block):
                s = norm(s)
                if s not in self.corpus and s not in allowed:
                    missing.append(f"{path}: {s}")
        self.assertEqual(missing, [], "legacy prose missing from content/")

    def test_prose_exceptions_are_not_stale(self):
        for e in self.exc["prose"]:
            with self.subTest(old=e["old"]):
                self.assertTrue(e.get("reason"), "every exception needs a reason")
                self.assertNotIn(norm(e["old"]), self.corpus,
                                 "old text still present; drop the exception")
                if e.get("new"):
                    self.assertIn(norm(e["new"]), self.corpus,
                                  "stated replacement not found in content/")

    # -- code ---------------------------------------------------------------
    def test_every_legacy_code_line_is_preserved(self):
        allowance = collections.Counter(e["old"].strip() for e in self.exc["code"])
        need = collections.Counter(self.old_code)
        missing = []
        for line, count in sorted(need.items()):
            have = self.new_code.get(line, 0) + allowance.get(line, 0)
            if have < count:
                missing.append(f"{line!r}: legacy x{count}, content x{self.new_code.get(line, 0)}")
        self.assertEqual(missing, [], "legacy code lines missing from content/")

    def test_code_exceptions_are_not_stale(self):
        need = collections.Counter(self.old_code)
        for e in self.exc["code"]:
            old = e["old"].strip()
            with self.subTest(old=old):
                self.assertTrue(e.get("reason"), "every exception needs a reason")
                self.assertIn(old, need, "exception names a line that was never legacy code")
                self.assertLess(self.new_code.get(old, 0), need[old],
                                "line is fully preserved; drop the exception")
                if e.get("new"):
                    self.assertIn(e["new"].strip(), self.new_code,
                                  "stated replacement not found in content/ code")

    # -- pages written new for the site ------------------------------------
    def test_new_pages_are_really_new(self):
        for e in self.exc.get("new_pages", []):
            with self.subTest(path=e["path"]):
                self.assertTrue(e.get("reason"), "every exception needs a reason")
                path = os.path.join(CONTENT, e["path"])
                self.assertTrue(os.path.isfile(path), "listed page does not exist")
                with open(path, encoding="utf-8") as f:
                    head = f.read().split("\n---\n", 1)[0]
                self.assertNotRegex(head, r"(?m)^origin:",
                                    "a page with an origin holds migrated text and must be compared")


if __name__ == "__main__":
    unittest.main()
