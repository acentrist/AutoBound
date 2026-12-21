"""Only compare matched contacts and distinguish per-hit gain from throughput."""

import copy
import unittest

from autobound.core.records import load
from autobound.studies import synergy
from autobound.workspace import PROJECT


class FactionContacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = (
            PROJECT / "output/stage1-27477013/experiments/synergy-27477013-d6eb16b57429"
        )
        cls.raw = load(folder / "synergy.json")
        cls.thresholds, cls.hits, table = synergy.rows(cls.raw)
        cls.groups = {(r["case"], r["active"]): r for r in table}

    def test_mismatched_entries_and_invalid_flags_fail(self):
        self.assertEqual(len(synergy.ARMS), 12)
        for what in ("atkPeriod", "gift", "timer", "basic", "trait"):
            raw = copy.deepcopy(self.raw)
            r = raw["marks"]
            if what == "atkPeriod":
                r["follower"]["atkPeriod"] *= 2
            if what == "gift":
                r["recruit"]["gift"]["id"] = "blind"
            if what == "timer":
                r["hits"][0]["seal"] = True
            if what == "basic":
                r["hits"][0]["basicAttack"] = False
            if what == "trait":
                r["recruit"]["trait"] = "03"
            with self.subTest(field=what), self.assertRaises(ValueError):
                synergy.validate(raw)

    def test_only_faction_owner_gets_bonus(self):
        self.assertEqual(len(self.thresholds), (12 * 4 + 1) * 3)
        for key, below in (("finish1", 100), ("finish", 115), ("finish6", 160)):
            for r in self.raw[key]["thresholds"]:
                self.assertAlmostEqual(
                    r["paid"]["finish"], below if r["percentage"] <= 40 else 100
                )
                self.assertEqual(r["follower"]["finish"], 100)
                self.assertEqual(r["unrelated"]["finish"], 100)
            self.assertEqual(
                [x["n"] for x in self.raw[key]["hits"]],
                [x["n"] for x in self.raw["finish1"]["hits"]],
            )
        q = self.raw["grudge"]["thresholds"][-1]
        self.assertEqual(
            (q["remaining"], q["paid"]["grudge"], q["follower"]["grudge"]), (5, 1.2, 1)
        )
        g = self.groups["grudge", "grudge"]
        self.assertEqual((g["count"], g["ratio"]), (6, 1))

    def test_item_and_attack_speed(self):
        for case, ratio in (("heart_one", 1.5), ("heart_two", 1.6)):
            r = self.groups[case, "none"]
            self.assertEqual((r["count"], r["ratio"]), (25, ratio))
        a, b = (self.groups[k, "none"] for k in ("speed_one", "speed_two"))
        self.assertEqual((a["owner_speed"], b["owner_speed"]), (0, 0.08))
        self.assertEqual(
            (b["follower_speed"], b["total_swings"], b["window_ratio"]), (0, 25, 1)
        )

    def test_vulnerability_overlap_and_swing_loss(self):
        self.assertEqual(self.groups["marks_out", "none"]["total_swings"], 25)
        for k, factor in (("marks", 1), ("marks_heart", 1.5)):
            for state, count, mult in (
                ("none", 11, 1),
                ("bullet", 8, 1.15),
                ("seal", 2, 1.05),
                ("bullet seal", 3, 1.15 * 1.05),
            ):
                r = self.groups[k, state]
                self.assertEqual(r["count"], count)
                self.assertAlmostEqual(r["ratio"], mult * factor)
                self.assertEqual(r["total_swings"], 24)
                self.assertAlmostEqual(r["window_ratio"], 1.0369 * factor)
                self.assertEqual(r["min"], r["max"])


if __name__ == "__main__":
    unittest.main()
