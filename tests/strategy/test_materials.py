"""Controls for exact-grade supply, conditional on a purchased X2 payout."""

import csv
import gzip
import math
import unittest

from autobound.catalog import analyze
from autobound.mechanics.slots import settlement
from autobound.strategy import materials
from autobound.workspace import PROJECT

BASE = PROJECT / "output" / "stage1-27477013"
SNAPSHOT = BASE / "materials-27477013-435d2457afbb"


class MaterialOdds(unittest.TestCase):
    def test_single_line(self):
        for sym, grade, base, golden in (
            ("A", "advanced", 0.15, 0.80),
            ("W", "legendary", 0.004, 0.045),
            ("D", "rare", 0.045, 0.15),
            ("D", "prism", 0.001, 0.005),
        ):
            for cell, p in ((None, base), (1, golden)):
                result = materials.scenario(materials.BOARDS[sym], cell, sym, grade, 0, 0)
                self.assertAlmostEqual(result["one_or_more"], 1 - (1 - p) ** 2)
                self.assertAlmostEqual(result["expected"], 2 * p)
                self.assertEqual(result["three_or_more"], 0)

    def test_counters_update_per_copy(self):
        # Rare counter 26 gives 18.5% Rare. An Advanced roll on gold becomes Rare
        # and resets that counter before the second grant.
        row = materials.scenario("WWWAMDHAS", 1, "W", "legendary", 26, 26)
        self.assertAlmostEqual(row["one_or_more"], 0.185 + 0.15 * 0.045 + 0.66 * 0.205 + 0.005 * 0.045)
        self.assertAlmostEqual(row["one_or_more"], 0.327275)
        self.assertNotAlmostEqual(row["one_or_more"], 1 - (1 - 0.185) ** 2)
        self.assertEqual([v["first_plain_ahead"] for v in materials.crosses()], [67, 24])

    def test_prism_accords_with_existing_calculator(self):
        for board, cell, r, l, sym in (
            ("WJWWWWWWW", 5, 0, 0, "W"),
            ("DDDDDDDDD", 5, 0, 75, "D"),
            ("WJWAMDHAS", 1, 26, 26, "W"),
            ("AAAWMDHSW", None, 0, 0, "A"),
        ):
            for count in (1, 2):
                for grin in (False, True):
                    odds = materials.distribution(board, cell, sym, "prism", r, l, count, grin)
                    other = dict(settlement.prism_distribution(board, cell, count, r, l, grin))
                    self.assertEqual(set(odds), set(other))
                    for k, v in odds.items():
                        self.assertAlmostEqual(v, other[k])

    def test_mixed_symbols_and_jokers(self):
        self.assertEqual(materials.distribution("JJJJJJJJJ", None, "D", "prism", 0, 0), {0: 1.0})
        self.assertAlmostEqual(materials.distribution("WWWAMDHAS", 1, "A", "advanced", 0, 0)[0], 1.0)
        self.assertAlmostEqual(
            materials.scenario("WWWDDDAAA", None, "A", "advanced", 0, 0)["expected"], 0.30
        )
        self.assertEqual(materials.scenario("DDDDDDDDD", 5, "D", "prism", 0, 75)["one_or_more"], 1)
        with self.assertRaises(ValueError):
            materials.distribution("WJWAMDHAS", 2, "W", "prism", 0, 0)
        with self.assertRaises(ValueError):
            materials.distribution("WWWAMDHAS", 1, "W", "legendary", 26, 0)

    def test_jackpot_sensitivity(self):
        rows = materials.examples()
        self.assertEqual(len(rows), 84)
        for row in rows:
            self.assertTrue(0 <= row["three_or_more"] <= row["one_or_more"] <= 1)
        odds = [
            x["three_or_more"] for x in rows if x["board"] == "D" * 9 and x["legendary_counter"] == 75
        ]
        self.assertEqual(len(odds), 10)
        self.assertAlmostEqual(odds[0], 1 - 0.999**14)
        self.assertAlmostEqual(max(odds), 0.40132225347)
        self.assertAlmostEqual(min(odds[1:]), 0.16296197457)


class MaterialsRecord(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(materials.replay(SNAPSHOT), SNAPSHOT)
        info = materials.read_snapshot(SNAPSHOT)
        self.assertTrue(info["historical_harness"])
        flags = analyze.read(SNAPSHOT / "audit.json")
        self.assertEqual((flags["boards"], flags["recipients"], flags["failed"]), (424, 3484, 0))
        with (SNAPSHOT / "grades.csv").open(encoding="utf8", newline="") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 84)
        stones = analyze.read(SNAPSHOT / "materials.json")["stones"]
        self.assertEqual(len(stones), 15)
        for row in stones:
            self.assertAlmostEqual(math.fsum(row["listed_grade_weights"].values()), 1)
        self.assertEqual(
            next(r for r in stones if r["id"] == "10")["listed_grade_weights"]["special"], 0.15
        )

    def test_same_build_and_definitions(self):
        first = materials.read_snapshot(SNAPSHOT)
        other = analyze.read(next(BASE.glob("tactics-*/manifest.json")))
        c = BASE / first["catalog"]
        meta = analyze.read(c / "manifest.json")
        self.assertEqual(other["steam_build"], meta["steam_build"])
        self.assertEqual(other["game"], {k: meta["files"][k] for k in other["game"]})
        for name in ("constants", "cores", "imprints", "signature_queries", "stones"):
            self.assertEqual(
                analyze.read(c / (name + ".json")),
                analyze.read(BASE / other["catalog"] / (name + ".json")),
            )

    def test_failure_controls(self):
        info = materials.read_snapshot(SNAPSHOT)
        with gzip.open(SNAPSHOT / "raw/results.jsonl.gz", "rb") as f:
            raw = f.read()
        with self.assertRaises(ValueError):
            materials.panels(raw.splitlines()[0])
        with self.assertRaisesRegex(ValueError, "historical"):
            materials.evaluate(b" " + raw, BASE / info["catalog"])
        with self.assertRaisesRegex(ValueError, "Mismatched catalog"):
            other = analyze.read(next(BASE.glob("tactics-*/manifest.json")))
            materials.evaluate(raw, BASE / other["catalog"])
        with self.assertRaisesRegex(ValueError, "Pity thresholds"):
            constants = analyze.read(BASE / info["catalog"] / "constants.json")
            constants["hiddenLuck"]["grade"]["rare"]["cap"] = 0.3
            materials.verify_rules({"constants": constants})


if __name__ == "__main__":
    unittest.main()
