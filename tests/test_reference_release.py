"""Release invariants for the study maps, review evidence and search metadata."""
import json
import unittest
from pathlib import Path

from tests.test_sitegen import content, make_page
from sitegen import search
from sitegen.errors import BuildError


class ReferenceRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = content.load(Path(__file__).resolve().parents[1] / "content")

    def test_certification_maps_link_to_canonical_topics(self):
        maps = [p for p in self.site.ordered() if p.category.id == "learning" and not p.is_category_index]
        self.assertTrue(maps)
        for page in maps:
            with self.subTest(page=page.id):
                self.assertTrue(page.meta.get("related"))
                for target in page.meta["related"]:
                    self.assertNotEqual(self.site.pages[target].category.id, "learning")
                    self.assertIn(f"(../{target}.md)", page.body)

    def test_verification_requires_evidence(self):
        meta = dict(status="verified", environment="Windows test VM, build 1",
                    evidence="Observed the expected event in the fixture.",
                    references=["manual"], last_verified="2026-12-11")
        sources = {"manual": {"title": "Manual", "url": "https://example.com"}}
        content._validate_meta(make_page("example", **meta), sources)
        for field in ("environment", "references", "evidence", "last_verified"):
            partial = {k: v for k, v in meta.items() if k != field}
            with self.subTest(field=field), self.assertRaises(BuildError):
                content._validate_meta(make_page("example", **partial), sources)

    def test_search_contains_platform_tool_certification_and_technique(self):
        page = self.site.pages["detection/account-changes"]
        page.sections = [{"id": "", "title": "", "text": ""}]
        index = json.loads(search.build_index(self.site).split("=", 1)[1].rstrip(";\n"))
        record = next(r for r in index["records"] if index["pages"][r[0]][0] == page.url)
        for term in ("Windows", "Event Viewer", "CRTP", "T1098", "detection"):
            self.assertIn(term, record[3])
