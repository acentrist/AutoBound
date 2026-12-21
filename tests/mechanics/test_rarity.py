"""Independent checks on donor counts, encounter matching and visible board phases."""
import unittest

from autobound.core.validation import Checks
from autobound.mechanics.combat import formations
from autobound.mechanics.journey import road
from autobound.mechanics.roster import rarity
from autobound.mechanics.slots import comeback


class RarityRules(unittest.TestCase):
    def test_targets(self):
        self.assertEqual(len(list(rarity.panel())), 12*12*8)
        for arm, owner, copies, fifth in [("legend", "M08", 0, None), ("prism", "M10", 0, None),
                ("volley", "M10", 5, "volley"), ("majesty1", "M10", 1, "majesty"),
                ("soul1", "M10", 1, "undying_soul")]:
            d = rarity.design("M2", arm, 31)
            self.assertEqual((d["owner"], d["copies"], d["fifth"]), (owner, copies, fifth))
            self.assertEqual([v["gain"] for v in d["path"]], [1]*20 + [2]*5)
            self.assertEqual(len(d["imprints"]), 4+int(bool(copies)))
        for args in (("J1", "prism", 31), ("D2", "rare", 31), ("H1", "legend", 32)):
            with self.assertRaises(ValueError):
                rarity.design(*args)

    def test_training(self):
        stats = dict(maxhp=520, dmg=72, atkPeriod=1)
        sources = {k: dict(grade=g) for k, g in zip((*rarity.BASE, "volley", "majesty"),
                   ["advanced"]*3 + ["normal", "normal", "prism"])}
        for lv, hp, n in ((31, 756, 25), (100, 1032, 59)):
            for arm, extra, cost in [("prism", 0, 0), ("volley", 5, 0), ("majesty1", 1, 1), ("majesty", 5, 5)]:
                plan = rarity.design("W1", arm, lv)
                s = rarity.train(plan, stats, sources)
                self.assertEqual(s["stats"]["hp"], hp)
                self.assertEqual(s["bodies"], n+extra)
                self.assertEqual(s["donor_grades"].get("prism", 0), cost)
                self.assertEqual(s["donors"].get("volley", 0), extra+5*(arm=="volley"))
        plan["path"][-1]["gain"] = 9
        with self.assertRaises(ValueError):
            rarity.train(plan, stats, sources)

    def test_breach_end(self):
        example = dict(initial=5, final=-2, ticks=1200, over=True, leaked=True, depleted=1165,
                       firstHP=0, ended=dict(victory=False))
        def errors(row):
            c = Checks()
            formations.verify_base(lambda k, a, b: c.check("defeat", k, a, b), row)
            return c.report()["failed"]
        self.assertEqual(errors(example), 0)
        for field in ("ended", "depleted", "firstHP"):
            self.assertGreater(errors({k: v for k, v in example.items() if k != field}), 0)
        for change in (dict(over=False), dict(final=1), dict(firstHP=-3), dict(ticks=1100)):
            self.assertGreater(errors(example | change), 0)

    def test_deferred(self):
        self.assertEqual(len(list(comeback.echo_design())), 576)
        self.assertTrue(comeback.echo_ready("DSWSDWSHS"))
        self.assertFalse(comeback.echo_ready("DHAMAHHHH"))
        for paid, action, selection, used, n in (
                (True, False, True, False, 1), (True, False, False, False, 0),
                (True, False, True, True, 0), (False, False, True, False, 0), (True, True, True, False, 0)):
            self.assertEqual(comeback.delayed_echo("DSWSDWSHS", paid, action, selection, used), n)

    def test_board_edits(self):
        spin = dict(ok=True, before=dict(jungsu=4), admitEssence=5, generated="HWSMMSSAS",
                    forced=[(1, "W"), (8, "W"), (9, "W")], prepared="WWSMMSSWW",
                    stages=[dict(code="WWSMMSSWW", initial=5)])
        result = road.draw_view(spin)
        self.assertEqual(result["source_lines"], 1)
        self.assertEqual(result["fixed_lines"], 0)
        self.assertEqual(result["delayed"], 1)
        self.assertEqual(result["initial"], 0)
        self.assertEqual(result["preparation"], "same")
        with self.assertRaises(ValueError):
            road.draw_view(dict(ok=False))


if __name__ == "__main__":
    unittest.main()
