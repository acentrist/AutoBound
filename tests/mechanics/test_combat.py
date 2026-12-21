"""Independent boundary examples for the formation and Poison measurements."""
from unittest import TestCase

from autobound.catalog import compare
from autobound.mechanics.combat import formations, poison


class FormationTests(TestCase):
    def test_fixed_enemy_timing(self):
        self.assertEqual(poison.timeline(1, 2.5), (159, [33, 65, 96, 128, 159]))
        self.assertEqual(poison.timeline(92, 2.5, 110, 1), (174, [124, 156]))
        self.assertEqual(poison.timeline(222, 2.5, 262, 2.5), (420, [254, 286, 317, 349, 380, 412]))
        self.assertEqual(poison.duration(5, True), 2.5)
        self.assertEqual(poison.duration(5, False), 5)
        with self.assertRaises(ValueError):
            poison.timeline(92, 2.5, 250, 5)

    def test_scaled_poison_and_rounding(self):
        for w, cap, lv, expected in ((100, 469235, 1, 5631), (100, 469235, 5, 9385),
                                     (150, 3228595, 5, 64572), (200, 15699495, 5, 53571),
                                     (300, 553784823, 5, 55006), (500, 653570034345, 5, 55006)):
            self.assertEqual(poison.pulse(cap, w, lv), expected)
        for w, cap, lv in ((0, 50, 1), (1, 0, 1), (2, 100, 0), (100, 100, 6)):
            with self.assertRaises(ValueError):
                poison.pulse(cap, w, lv)

    def test_battle_result(self):
        self.assertEqual(formations.result({"final": 0, "ticks": 990}), "base_lost")
        self.assertEqual(formations.result({"final": 1, "ended": {"victory": False}}), "defeat")
        self.assertEqual(formations.result({"final": 1, "ticks": 12000}), "limit")
        self.assertEqual(formations.result({"final": 1, "ticks": 990}), "interrupted")

    def test_context_matching(self):
        field = dict(source=30, hosts=["sand"], events=[dict(id="test", clock=1, elite=[], hosts=[], hp=1)],
                     final=5)
        revised = dict(field, events=[dict(field["events"][0], hp=2)])
        shifted = dict(field, events=[dict(field["events"][0], clock=2)])
        self.assertEqual(formations.signature(field), formations.signature(revised))
        self.assertNotEqual(formations.signature(field), formations.signature(shifted))
        cases = {k+"/100/100": [dict(field, seed=1, ended=dict(victory=k=="joint")),
                                dict(shifted if k == "joint" else field, seed=2, ended=dict(victory=True))]
                 for k in ("joint", "base", "majesty", "poison")}
        paired = formations.matched(cases)["100/100"]
        self.assertEqual(paired["all"]["interaction"], .5)
        self.assertEqual(paired["equal_spawns"], dict(n=1, poison=1, majesty=1, interaction=1))

    def test_same_inputs_can_have_different_outcomes(self):
        x = dict(seed=12, source=30, hosts=[], events=[], final=5, ended=dict(victory=True),
                 allies=[dict(id="W09", final=dict(hp=20))], randomCalls=5)
        y = dict(x, final=0, allies=[dict(id="W09", final=dict(hp=0))], randomCalls=9)
        def sample(r):
            return dict(teams={"a":{}},cases={"a/100/100":[r]})
        result = compare.compare_fields(sample(x), sample(y))
        self.assertEqual(result["totals"]["same_inputs"], 1)
        self.assertEqual(result["totals"]["same_rng_calls"], 0)
        self.assertEqual(result["totals"]["outcome_changed_matched"], 1)
        y["allies"][0]["id"] = "M09"
        result = compare.compare_fields(sample(x), sample(y))
        self.assertEqual(result["totals"]["outcome_changed_matched"], 0)
