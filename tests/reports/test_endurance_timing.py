"""Do not refit the four-gate Endurance window when later outcomes arrive."""
import unittest
from copy import deepcopy
from types import SimpleNamespace

from autobound.core.records import load
from autobound.reports import endurance_timing as model


class EnduranceTiming(unittest.TestCase):
    def setUp(self):
        self.plan = load(model.PLAN)
        self.gates = [dict(x, win=True, entry=4) for x in self.plan["gates"]]

    def test_before_first_target(self):
        result = model.compare(self.gates, self.plan, 702)
        self.assertEqual(result["scored"], 0)
        self.assertIsNone(result["median_error"])
        self.assertIsNone(result["observed_crossing"])
        self.assertEqual(result["expected_crossing"], 1200)
        self.assertEqual(result["expected_limit"], 1600)
        self.assertEqual(len(result["rows"]), 20)
        self.assertAlmostEqual(result["rows"][5]["renewed"], 361.6, places=1)
        self.assertAlmostEqual(result["rows"][9]["renewed"], 423.0, places=1)
        self.assertTrue(all(x["state"] == "unreached" for x in result["rows"]))

    def test_only_observed_victories_are_scored(self):
        start = model.compare(self.gates, self.plan, 749, partial=750)
        self.assertEqual(start["rows"][0]["state"], "partial")
        self.gates.extend([dict(wave=750, win=True, entry=4, duration=451, ticks=30000),
                           dict(wave=800, win=False, entry=3, duration=2, ticks=131)])
        result = model.compare(self.gates, self.plan, 800)
        self.assertEqual(result["scored"], 1)
        self.assertEqual(result["observed_crossing"], 750)
        self.assertEqual(result["rows"][1]["state"], "defeat")
        self.assertIsNone(result["rows"][1]["error"])
        self.assertEqual(result["median_error"], 451-start["rows"][0]["renewed"])
        for key in ("renewed", "held", "over_cap", "tick_budget"):
            self.assertEqual([x[key] for x in result["rows"]], [x[key] for x in start["rows"]])
        self.assertIn("first subsequent victory past that time was W750",
                      " ".join(model.present(dict(result, attempt="test/1"), lambda a,b: ["table"])))

    def test_exact_reference_and_complete_record(self):
        for change in (dict(max_hp=1), dict(entry=3), dict(win=False), dict(joined="1 2 3 4")):
            gates = deepcopy(self.gates)
            gates[0].update(change)
            with self.assertRaisesRegex(ValueError, "reference"):
                model.compare(gates, self.plan, 700)
        with self.assertRaisesRegex(ValueError, "completed"):
            model.compare(self.gates, self.plan, 750)
        with self.assertRaisesRegex(ValueError, "record"):
            model.compare(self.gates + [self.gates[-1]], self.plan, 700)

    def test_other_paths_never_fill_the_forecast(self):
        path = SimpleNamespace(id="trial/1", cfg=dict(policy="endurance", label=6101), rows=range(700),
                               gate_log=self.gates, partial_wave=701)
        self.assertIsNone(model.for_panel([path], "000"))
        self.assertEqual(model.for_panel([path], "27477013")["attempt"], path.id)
        with self.assertRaisesRegex(ValueError, "Duplicated"):
            model.for_panel([path, path], "27477013")
        path.cfg["label"] = 6102
        self.assertIsNone(model.for_panel([path], "27477013"))

    def test_entry_estimate_uses_only_four_actors_and_enemy_hp(self):
        last = dict(wave=1200, win=True, entry=4, duration=431.902, max_hp=1.9416835562921397e22,
                    follower_attack=529356726045)
        estimate = model.given_entry(self.plan["gates"], self.plan["clock"], last)
        self.assertAlmostEqual(estimate, 433.95, places=2)
        for changed in (dict(duration=400), dict(ticks=999, win=False),
                        dict(max_hp=last["max_hp"]*2, follower_attack=last["follower_attack"]*2)):
            self.assertEqual(model.given_entry(self.plan["gates"], self.plan["clock"], dict(last, **changed)),
                             estimate)
        for missing in (dict(entry=3), dict(follower_attack=0), dict(max_hp=None)):
            self.assertIsNone(model.given_entry(self.plan["gates"], self.plan["clock"], dict(last, **missing)))
        rows = self.gates + [dict(last, wave=w) for w in range(750, 1350, 50)]
        rows[-1].update(win=False)
        result = model.compare(rows, self.plan, 1300)
        self.assertEqual(result["matched_later"], 1)
        self.assertAlmostEqual(result["entry_later_median"], estimate-last["duration"])
        self.assertIsNone(result["rows"][11]["entry_error"])
        self.assertIsNone(result["rows"][12]["entry_estimate"])
