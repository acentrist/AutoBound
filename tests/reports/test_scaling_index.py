"""Keep reachability, damage dependencies and the English export in agreement."""
import copy
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from autobound.reports import scaling_index as index


class ScalingIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book, cls.data = index.tables()
        cls.entries = index.effects(cls.book, cls.data)
        cls.effect = {(r["kind"], r["id"]): r for r in cls.entries}
        cls.classes = index.prism_classes(cls.book, cls.data)

    def test_ids_in_context(self):
        self.assertEqual(len(self.effect), len(self.entries))
        self.assertEqual(Counter(r["kind"] for r in self.entries),
                         {"skill": 125, "imprint": 33, "awakening": 177, "trait": 32, "faction": 10})
        self.assertEqual(self.effect["awakening", "W09"]["name"], "Counterblow")
        self.assertEqual(next(x["unit"] for x in self.classes if x["owner"] == "W09"), "Phantom")
        self.assertTrue(all(".png}" not in str(row) for row in self.entries))

    def test_three_reachable_stages_do_not_cap_imprints(self):
        card = self.effect["awakening", "J04"]
        self.assertEqual(card["source"], "J01 J02")
        self.assertIn("10%", card["tier_3"])
        self.assertEqual(card["tier_4"] + card["tier_5"] + card["prism_owners"], "")
        self.assertIn("full blocks", self.effect["awakening", "S11"]["tier_3"])
        self.assertIn("18%", self.effect["imprint", "execute"]["tier_5"])
        self.assertEqual(self.effect["imprint", "overlord"]["source"], "D/prism")
        self.assertEqual({row["id"] for row in self.entries if row["source"] == "no direct donor"},
                         {"fortify", "amplify"})
        self.assertIn("manuals", self.effect["faction", "engineer"]["tier_2"])

    def test_complete_endpoint_coverage(self):
        self.assertEqual(len(self.classes), 12)
        self.assertTrue(all(len(x["exclusive"].split()) == 2 and x["slots"] == 5 for x in self.classes))
        pairs = {(x["owner"], k) for x in self.classes for k in x["choices"].split()}
        self.assertEqual(len(pairs), 141)
        self.assertEqual(len({x[1] for x in pairs}), 91)
        self.assertEqual(pairs, {(k, item["id"]) for item in self.entries if item["kind"] == "awakening"
                                 for k in item["prism_owners"].split()})

    def test_reject_changed_reachability_and_unreviewed_ids(self):
        bad = copy.deepcopy(self.data["awakening_rules"])
        bad["milestones"][3]["rank"] = 3
        with self.assertRaisesRegex(ValueError, "reachable"):
            index.effects(self.book, self.data | {"awakening_rules": bad})
        with self.assertRaisesRegex(ValueError, "trait IDs"):
            index.effects(self.book, self.data | {"traits": self.data["traits"] | {"33": {}}})

    def test_export_rebuilds_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            self.assertEqual(index.generate(folder), (377, 12))
            for filename in ("prism_classes.csv", "damage_sources.csv"):
                self.assertEqual((folder / filename).read_bytes(), (index.DEST / filename).read_bytes())
