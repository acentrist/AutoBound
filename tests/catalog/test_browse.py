"""The bundled catalog is useful without the optional historical mechanics study."""
import json
import shutil
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from autobound.catalog.browse import Catalog, reviewed


class Browse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_two_way_coverage(self):
        counts = Counter()
        for key in self.catalog.entries:
            result = self.catalog.get(key)
            for edge in result["links"]:
                if edge["direction"] == "out":
                    counts[edge["source"]] += 1
                    self.assertIn(dict(direction="in", key=key, source=edge["source"],
                                       name=result["name"], relation=edge["relation"]),
                                  self.catalog.get(edge["key"])["links"])
        self.assertEqual(counts["relations"], 1141)
        self.assertEqual(counts["unlock_links"], 5)
        self.assertTrue(counts["roster"])
        self.assertEqual(self.catalog.info["tables"], 27)

    def test_id_scopes_and_reviewed_policy(self):
        keys = [x["key"] for x in self.catalog.find("sERaPh")]
        self.assertIn("owner:A09", keys)
        self.assertIn("form:A/prism/3.1.1", keys)
        owner = self.catalog.get("owner:A09")
        self.assertEqual(owner["name"], "Seraph")
        self.assertEqual(self.catalog.get("awakening:A09")["name"], "Heavy Shot")
        self.assertEqual(owner["policy"]["first_to_last"][0], "awakening:A08")
        self.assertEqual(self.catalog.get("core:26")["policy"]["rank"], 1)
        self.assertEqual(self.catalog.get("stone:04")["name"], "Omen Stone")
        self.assertEqual(self.catalog.get("item:32")["policy"]["action"], "reserve slot")
        self.assertEqual(self.catalog.get("trait:32")["name"], "Heavyweight")
        self.assertNotIn("policy", self.catalog.get("item:12"))
        self.assertFalse(self.catalog.get("item:12")["stage1"])
        self.assertEqual(sum(self.catalog.get(k).get("stage1", False) for k in self.catalog.entries), 42)
        self.assertEqual(len(self.catalog.policy), 62 + 48 + 42 + 15 + 8)
        with self.assertRaisesRegex(ValueError, "Unknown catalog key"):
            self.catalog.get("26")

    def test_form_donors_and_owners(self):
        for key, value in self.catalog.entries.items():
            if key.startswith("owner:"):
                options = self.catalog.get(key)["policy"]["first_to_last"]
                self.assertCountEqual(options, ["awakening:" + k for k in value["candidates"]])
            if key.startswith("form:"):
                links = self.catalog.get(key)["links"]
                self.assertEqual([v["key"] for v in links if v["relation"] == "donates"],
                                 ["imprint:" + value["signature"]])
        self.assertIn("form:Joker/special/3.1.1",
                      [v["key"] for v in self.catalog.get("imprint:shrink")["links"]])

    def test_separate_capture_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / reviewed().name
            shutil.copytree(reviewed(), target)
            copy = Catalog(target)
            self.assertFalse(copy.info["reviewed_policy"])
            self.assertNotIn("form", copy.info["counts"])
            self.assertNotIn("policy", copy.get("owner:A09"))
            cores = target / "cores.json"
            table = json.loads(cores.read_bytes())
            table["26"]["name_en"] = "Corrupt"
            cores.write_text(json.dumps(table), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Changed export cores"):
                Catalog(target)
            with (target / "raw/tables.tsv").open("ab") as stream:
                stream.write(b"x")
            with self.assertRaisesRegex(ValueError, "Source stream changed"):
                Catalog(target)
