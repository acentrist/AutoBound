"""Independent small cases for equipment, support targeting and slot settlement."""
import math
import unittest

from autobound.catalog import query
from autobound.mechanics.combat import equipment, support
from autobound.mechanics.slots import settlement


class Equipment(unittest.TestCase):
    def test_versatile_and_heavyweight(self):
        bonuses = (dict(maxHpBonus=.24), dict(aspdBonus=.20), dict(atkBonus=.24),
                   dict(aspdBonus=.16, atkBonus=.20), dict(atkBonus=.16, maxHpBonus=.16),
                   dict(atkBonus=.24))
        items = {str(i): dict(gearLevel=b, maxLevel=3) for i,b in enumerate(bonuses, 31)}
        unit = dict(sym="A", hp=280, dmg=84, atkPeriod=2/3)
        trained = equipment.training(unit, "444444", "2632", items)
        self.assertEqual(trained, dict(equipment.training(unit,"444444","3226",items), traits=["26", "32"]))
        a = trained["actor"]
        self.assertEqual((a["hp"],a["maxhp"],trained["deficit"]), (464,604,140))
        self.assertAlmostEqual(a["dmg"], 242.71446528)
        self.assertAlmostEqual(a["atkPeriod"], (2/3)/1.2/1.16)
        self.assertEqual([x["maxhp"] for x in trained["trace"]], [521]*4+[604]*2)
        alone = equipment.training(unit, "444444", "none", items)
        self.assertEqual(alone["reads"], {"32/aspdBonus":4})
        self.assertEqual(alone["actor"]["dmg"], 84)
        for lvl, cards in (("11111", "26"), ("555555", "26"), ("000000", "ZZ")):
            with self.assertRaises(ValueError):
                equipment.training(unit, lvl, cards, items)

    def test_heal_split(self):
        self.assertEqual(equipment.first_recovery(1000,80,160), dict(healed=80, shared=24, shield=60))
        self.assertEqual(equipment.first_recovery(1000,0,800), dict(healed=0, shared=0, shield=80))
        self.assertEqual(equipment.first_recovery(1000,500,100,1,.5), dict(healed=100, shared=50, shield=0))
        with self.assertRaises(ValueError):
            equipment.first_recovery(700,800,900)

    def test_golem_independent_ranking(self):
        units = [[300,1], [200,80], [100,90], [10,100], [4500,900,"isClone"]]
        self.assertEqual(equipment.golem(units, False), dict(hp=180,dmg=36))
        contrast = [[50,10,"fallen",0,700,600]]
        self.assertEqual(equipment.golem(contrast, False), dict(hp=1,dmg=1))
        self.assertEqual(equipment.golem(contrast, True), dict(hp=45,dmg=4))

    def test_skill_filters(self):
        skill = dict(maxTargets=3, target="enemy", category="attack")
        self.assertTrue(equipment.bloom_eligible(skill))
        self.assertFalse(equipment.bloom_eligible(dict(skill, effects=dict(shieldDuration=2))))
        self.assertFalse(equipment.bloom_eligible(dict(skill, category="aoe summon")))
        self.assertFalse(equipment.bloom_eligible(dict(skill, maxTargets=1)))
        self.assertFalse(equipment.watchtower_eligible(dict(role="archer", distance=100)))
        self.assertTrue(equipment.watchtower_eligible(dict(role="archer", distance=101)))


class Support(unittest.TestCase):
    def test_distance_and_retarget(self):
        def actor(hp, x=0, alive=True):
            return dict(hp=hp, maxhp=100, x=x, y=0, alive=alive)
        actors = [actor(1), actor(95,120), actor(93), actor(11,121), actor(0,0,False)]
        self.assertEqual(support.heal_pulse(actors,1,.1,120), [dict(target=3,wanted=10,actual=7)])
        self.assertEqual(support.heal_pulse(actors,1,.1,120), [dict(target=2,wanted=10,actual=5)])
        self.assertEqual(actors[0]["hp"], 1)

    def test_courier(self):
        def actor(x, cd, elapsed, ready=False):
            return dict(x=x,y=0,alive=True,skill=dict(cd=cd,cdT=elapsed,ready=ready))
        options = [actor(0,100,0), actor(4,12,10), actor(1,10,8), actor(5,5,2), actor(9,12,3,True)]
        self.assertEqual(support.choose_courier(options), [4,3,2])
        options[3]["alive"] = False
        options[2]["skill"]["cdT"] = 10
        self.assertEqual(support.choose_courier(options), [2])

    def test_minion_ratios(self):
        base = dict(dmg=100, maxhp=100)
        s = support.minion_stats("call_of_the_dead", 2, dict(base, dmg=50, hp=1, maxhp=225), base)
        self.assertEqual((s["maxhp"],s["hp"],s["dmg"]), (113,113,12))
        s = support.minion_stats("legion_of_the_dead", 3, dict(dmg=200, maxhp=50), base)
        self.assertEqual((s["maxhp"],s["dmg"]), (182,58))


class Settlement(unittest.TestCase):
    def test_stop_positions(self):
        offsets = [settlement.shift(t)["stop"] for t in (18,18,25)]
        self.assertEqual(offsets,[62,62,61])
        fixed = [[1,"W"],[5,"J"],[6,"W"],[9,"W"]]
        row = dict(grid="WWWWJWWWW", fixed=fixed, stops=[dict(stop=s,period=64) for s in offsets])
        self.assertTrue(all(m["aligned"] for m in settlement.planned_fixed(row)))
        row["stops"][2]["stop"] = 62
        self.assertEqual([m["final"] for m in settlement.planned_fixed(row)], [1,5,3,6])
        with self.assertRaises(ValueError):
            settlement.shift(-1)

    def test_all_joker_and_mixed(self):
        self.assertEqual(settlement.forecast("JJJJJJJJJ",None)["distribution"], {"0":1.})
        self.assertEqual(settlement.forecast("AHSWMDWAS",None)["mean"], 0)
        records = list(settlement.steps("WWJJJAWWJ",None,2))
        self.assertEqual(len(records),16)
        self.assertEqual(sum(e["forced"] for e in records),0)
        self.assertEqual(sum(e["grin"] for e in records),1)
        self.assertEqual(settlement.advance(7,9,"special"),(8,10))
        self.assertEqual(settlement.advance(7,9,"rare"),(0,10))
        self.assertEqual(settlement.advance(7,9,"prism"),(0,0))

    def test_jackpot_geometry_and_grin(self):
        board = "WJWWWWWWW"
        grants = list(settlement.steps(board, 5, 2))
        self.assertEqual(sum(r["golden"] for r in grants),8)
        self.assertEqual(sum(r["forced"] for r in grants),2)
        self.assertTrue(grants[0]["grin"])
        self.assertFalse(grants[1]["grin"])
        for cell, extra in ((0,.014895453637998),(1,.04217653778850),(5,.046011666766328)):
            r = query.golden_request(None,f"{board}/{cell}")
            self.assertEqual((r["guaranteed"],r["two_or_more"]),(2,1.))
            self.assertAlmostEqual(math.fsum(r["distribution"].values()),1.)
            self.assertAlmostEqual(r["beyond_guaranteed"],extra)
        for term in (board+"/2", board+"/5/3",board+"/0/1/-1",board+"/0/1/0/0/2","AJJ"):
            with self.assertRaises(ValueError):
                query.golden_request(None,term)


if __name__ == "__main__":
    unittest.main()
