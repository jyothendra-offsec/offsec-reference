"""Catalogue rules: schema, explanations of every flag and placeholder, verification claims."""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from sitegen import catalog  # noqa: E402
from sitegen.errors import BuildError  # noqa: E402


def tool(**over):
    t = {"id": "demo", "name": "Demo", "category": "c", "class": "assessment", "purpose": "Demo tool.",
         "platforms": ["Linux"], "docs": "https://example.org/demo", "limitations": "None.",
         "defensive": "Logs.", "verification": {"status": "needs-review", "checked": "demo --help"},
         "flags": [{"syntax": "-p <ports>", "matches": ["-p"], "description": "Ports to scan."}],
         "commands": [{"id": "scan-ports", "title": "Scan ports", "level": "beginner", "lang": "bash",
                       "code": "demo -p 22 <target>", "explain": {}}]}
    t.update(over)
    return t


class Catalog(unittest.TestCase):
    def load(self, t, placeholders=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = os.path.join(tmp.name, "_catalog")
        os.makedirs(os.path.join(base, "tools"))
        with open(os.path.join(base, "categories.json"), "w") as f:
            json.dump({"categories": [{"id": "c", "title": "C", "description": "C tools."}]}, f)
        with open(os.path.join(base, "placeholders.json"), "w") as f:
            json.dump(placeholders if placeholders is not None else {"<target>": "Host in scope."}, f)
        with open(os.path.join(base, "tools", t["id"] + ".json"), "w") as f:
            json.dump(t, f)
        return catalog.load(tmp.name)

    def test_valid_tool_loads_and_explains_every_token(self):
        cat = self.load(tool())
        t = cat.tools["demo"]
        self.assertEqual(catalog.explain_tokens(t, t["commands"][0], cat.placeholders),
                         [("-p", "flag", "Ports to scan."), ("<target>", "placeholder", "Host in scope.")])

    def test_unexplained_flag_or_placeholder_fails(self):
        with self.assertRaisesRegex(BuildError, "missing: -v"):
            self.load(tool(commands=[{"id": "scan", "title": "Scan", "level": "beginner", "lang": "bash",
                                      "code": "demo -v -p 1 <target>"}]))
        with self.assertRaisesRegex(BuildError, "missing: <target>"):
            self.load(tool(), placeholders={})

    def test_command_explain_covers_combined_short_flags(self):
        cat = self.load(tool(commands=[{"id": "scan", "title": "Scan", "level": "beginner", "lang": "bash",
                                        "code": "demo -nv <target>", "explain": {"-nv": "-n no DNS, -v verbose."}}]))
        self.assertIn("demo", cat.tools)

    def test_verified_needs_date_version_and_source(self):
        with self.assertRaisesRegex(BuildError, "verified tool needs"):
            self.load(tool(verification={"status": "verified", "checked": "demo --help"}))
        cat = self.load(tool(verification={"status": "verified", "checked": "demo --help", "date": "2026-12-07",
                                           "version": "1.0"}))
        self.assertEqual(catalog.status_of(cat.tools["demo"]), "verified")

    def test_command_id_is_the_title_slug(self):
        with self.assertRaisesRegex(BuildError, "slug of the title"):
            self.load(tool(commands=[{"id": "other", "title": "Scan ports", "level": "beginner",
                                      "lang": "bash", "code": "demo -p 1"}]))

    def test_sensitive_commands_are_refused(self):
        with self.assertRaisesRegex(BuildError, "may not hold commands"):
            self.load(tool(**{"class": "sensitive"}, commands=[{"id": "scan", "title": "Scan", "level": "beginner",
                                                                "lang": "bash", "code": "demo -p 1"}]))

    def test_real_catalogue_loads(self):
        cat = catalog.load(os.path.join(ROOT, "content"))
        self.assertGreater(len(cat.tools), 100)
        for t in cat.tools.values():
            for c in t.get("commands", []):
                self.assertTrue(all(m for _, _, m in catalog.explain_tokens(t, c, cat.placeholders)), c["id"])


if __name__ == "__main__":
    unittest.main()
