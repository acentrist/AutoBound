"""Small, independent regression cases for Stage 1 connected evidence."""
import unittest

from autobound.mechanics import rules
from autobound.mechanics.journey import journey, road
from autobound.mechanics.slots import comeback


class JourneyRules(unittest.TestCase):
    def test_door_interruptions(self):
        self.assertEqual(road.next_countdown("door", 3, 1, 2, 18), 0)
        self.assertEqual(road.next_countdown("door", 3, 2, 2, 19), 3)
        self.assertEqual(road.next_countdown("door", 11, 1, 1, 6), 11)
        # Two bonus deals and an ordinary deal are queued on an expired clock.
        self.assertEqual([road.next_countdown("door", 0, i, 3, 4+i) for i in (1, 2, 3)],
                         [0, 0, 20])
        self.assertEqual(road.next_countdown("countdown", None, 1, 1, 8), 25)
        with self.assertRaises(ValueError):
            road.next_countdown("door", 3, 3, 2, 8)

    def test_inheritance(self):
        self.assertEqual(rules.inherit_value([1, 5]), 6)
        for grade, extra in {"normal": 0, "advanced": 1, "rare": 2, "special": 2,
                             "legendary": 3, "prism": 4}.items():
            with self.subTest(grade=grade):
                self.assertEqual(rules.inherit_value([1, 5], [grade]*2), 6+2*extra)
        self.assertEqual(rules.absorb_gain(10, [1, 5], 2, "prism",
                         held_grades=["normal", "prism"]), 24)
        self.assertEqual(rules.absorb_gain(3, (i for i in range(1, 6)), 0,
                         held_grades=["normal", "advanced", "special", "legendary", "prism"]), 27)
        for lv, grade in (([1], []), ([0], ["rare"]), ([3.5], ["prism"]),
                          ([True], None), ([5], ["void"]), ([1]*6, None)):
            with self.assertRaises(ValueError):
                rules.inherit_value(lv, grade)
        with self.assertRaises(ValueError):
            rules.absorb_gain(10, converted_grade="unknown")

    def test_market_cycles(self):
        old = dict(cards=["01", "02", "03"], cycle=1)
        self.assertEqual(journey.change_stock(2, old, active=True), (True, 1, 3))
        self.assertEqual(journey.change_stock(2, old, active=True, shown=2), (False, 1, 3))
        self.assertFalse(journey.change_stock(0, old, active=True)[0])
        self.assertFalse(journey.change_stock(3, old, active=True)[0])
        self.assertFalse(journey.change_stock(4, old, active=False)[0])
        self.assertEqual(journey.change_stock(2, old), (False, 0, 2))
        self.assertEqual(journey.change_stock(4, old), (False, 1, 4))
        self.assertEqual(journey.change_stock(5, old), (True, 2, 5))
        self.assertTrue(journey.change_stock(2, dict(old, cards={}))[0])
        with self.assertRaises(ValueError):
            journey.change_stock(-1, old)

    def test_death_and_owner(self):
        ordinary = journey.bounty_result(True, None, 0, 1, 2, "+6")
        self.assertEqual(ordinary, (dict(counted=True, paid=1, meter=[1, 0], kills=[1, 0]), 5))
        summoned, amount = journey.bounty_result(True, "isSummon", -10, 2, 1, "+6")
        self.assertEqual(summoned["meter"], [0, 1])
        self.assertIsNone(amount)
        for flag in ("isHusk", "isTower", "isStructure", "isCrystalGuardWall"):
            hidden, pay = journey.bounty_result(True, flag, 0, 2, 1, "+6")
            self.assertIsNone(pay)
            self.assertEqual(hidden["kills"], [0, 0])
        self.assertEqual(journey.bounty_result(True, None, -1, 1, 1, "+12")[1], 9)
        self.assertIsNone(journey.bounty_result(False, None, -1, 1, 1, "+8")[1])

    def test_lethal_credit(self):
        def claim(**args):
            return journey.bounty_hit(dict(damage=10) | args)
        self.assertEqual(claim(flag="isClone", parent="master")["bounty"], 2)
        self.assertEqual(claim(flag="isItemEffect", parent="_itemOwner"),
                         dict(owner=0, scorer=2, bounty=-1, kill=2))
        self.assertEqual(claim(effect="fromItem")["bounty"], -1)
        self.assertEqual(claim(damage=9, stored=1)["bounty"], 0)
        self.assertEqual(claim(damage=9, stop=True, stored=1)["bounty"], 1)
        self.assertEqual(claim(stop=True, stored=10)["bounty"], 0)
        self.assertEqual(claim(effect="combatExperienceReplay")["bounty"], 0)
        self.assertEqual(claim(prior=True)["bounty"], 2)

    def test_prepared_grids(self):
        # A vertical S line can be consumed by the forced W at position 9.
        self.assertTrue(rules.evaluate("HWSMMSSAS")[0])
        after = comeback.apply_cells("HWSMMSSAS", [(8,"W"), (9,"W"), (1,"W")])
        self.assertEqual(after, "WWSMMSSWW")
        self.assertFalse(rules.evaluate(after)[0])
        self.assertEqual(comeback.survival("HWSMMSSAS")["blanks"], 49)
        self.assertEqual(comeback.survival("HWSMMSSAS", joker=True)["blanks"], 161)
        self.assertEqual(comeback.survival("WWWWWWWWW", joker=True)["jackpots"], 504)
        for grid, cells in [("WWWWWWWWW", [(0,"W")]), ("XXXXXXXXX", []),
                            ("WWWWWWWWW", [(1,"W"), (1,"J")])]:
            with self.assertRaises(ValueError):
                comeback.apply_cells(grid, cells)

    def test_reveal(self):
        self.assertEqual(comeback.reveal_income("WWWWWWWAA", 4, True), 0)
        self.assertEqual(comeback.reveal_income("WWWWWWWWA", 5, False), 2)
        self.assertEqual(comeback.reveal_income("WWWWWWWWW", 8, False), 2)
        self.assertEqual(comeback.reveal_income("WWAWJSMHD", 0, True), 0)
        self.assertEqual(comeback.reveal_income("WWAWSWMJH", 0, True), 1)
        self.assertEqual(comeback.reveal_income("WWAWSWMJH", 0, False), 0)

    def test_completeness(self):
        body = dict(grade="prism", imprints=[dict(level=5)]*5)
        self.assertTrue(road.completed(body))
        self.assertFalse(road.completed(dict(body, grade="legendary")))
        self.assertFalse(road.completed(dict(body, imprints=body["imprints"][:4])))
        self.assertFalse(road.completed(dict(body, imprints=body["imprints"][:4]+[dict(level=4)])))
        self.assertEqual(journey.arr({}), [])
        with self.assertRaises(ValueError):
            journey.arr({"1": "A"})

    def test_visible_retargeting(self):
        self.assertEqual(road.next_target({}, {}, "WWWWWWWWW", "A"), "W")
        self.assertEqual(road.next_target({"brace": 4}, {"D"}, "WWWWWWWWW", "A"), "D")
        self.assertEqual(road.next_target({"brace": 4}, {"D","W"}, "DDDDDDDDD", "A"), "D")
        self.assertEqual(road.next_target({"brace": 4}, {"D","W"}, "WAWDAWDAW", "A"), "W")
        self.assertEqual(road.next_target({"brace": 5}, {"D","W"}, "WWWWWWWWW", "A"), "D")
        self.assertEqual(road.next_target(dict.fromkeys(road.COMMON.values(), 5),
                                          {"W"}, "WWWWWWWWW", "A"), "A")

    def test_replacement_ties(self):
        order = ["poison", "revival", "pierce"]
        slots = [dict(id=k, level=1) for k in ("chill", "pierce", "volley")]
        self.assertEqual(road.transfer_request("poison", slots, 3, order), ("replace", 1))
        self.assertEqual(road.transfer_request("poison", slots, 4, order), (None, None))
        self.assertEqual(road.transfer_request("pierce", slots, 3, order), (None, None))
        self.assertEqual(road.transfer_request("majesty", slots, 3, order), ("convert", None))
        self.assertEqual(road.transfer_request("majesty", {}, 0, order), ("convert", None))

    def test_compared_seeds(self):
        base = dict(policy="mixed", map=44, seed=71, profile="full", fixture="from_start", first=1,
                    survived=8, wins=7, spins=16, paid_gold=2600, new_prism=1,
                    guaranteed=0, doors=0, horizon=54)
        alt = dict(base, policy="noBet", survived=12, spins=18, paid_gold=2500)
        result = road.contrast([alt], [base])
        self.assertEqual(result["longer"], 1)
        self.assertEqual(result["pairs"][0]["paid_gold"], -100)
        for a, b in (([], []), ([alt]*2, [base]), ([alt], [dict(base, seed=3)]),
                     ([alt], [dict(base, first=39)]), ([alt], [dict(base, fixture="granted")])):
            with self.assertRaises(ValueError):
                road.contrast(a, b)

    def test_survival(self):
        obs = {k: 0 for k in [*road.SUMS, "reserved", "redeemed", "wins", "doors"]}
        obs.update(first=1, horizon=54, machine="nudge", fixture="from_start",
                   reached=dict.fromkeys(road.MILESTONES), peak={"targets": 6})
        early = dict(obs, survived=9, waves=10, terminal=True)
        late = dict(obs, survived=53, waves=54, terminal=True)
        active = dict(obs, survived=54, waves=54, terminal=False)
        rates = road.group([active, early, late])
        self.assertEqual(rates["n"], 3)
        self.assertEqual(rates["terminal"], 2)
        self.assertEqual(rates["still_active"]["10"]["count"], 2)
        self.assertEqual(rates["still_active"]["54"]["count"], 1)
        self.assertEqual(rates["survived_median"], 53)
        self.assertEqual(rates["first_event"]["new_prism"]["count"], 0)


if __name__ == "__main__":
    unittest.main()
