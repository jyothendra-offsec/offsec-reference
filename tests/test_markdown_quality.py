"""Catch editorial mistakes in tracked reference Markdown."""
import re
import unittest
from pathlib import Path


class MarkdownQuality(unittest.TestCase):
    def test_front_matter_newline_and_merge_markers(self):
        root = Path(__file__).resolve().parents[1]
        for page in (root / "content").rglob("*.md"):
            with self.subTest(page=page.relative_to(root)):
                text = page.read_text(encoding="utf-8")
                self.assertFalse(re.search(r"^(?:<<<<<<< |>>>>>>> )", text, re.M))
                self.assertTrue(text.endswith("\n"))
                self.assertTrue(text.startswith("---\n"))
