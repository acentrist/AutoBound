"""Boundaries for individual signature supply and chronological accounting."""
import unittest

from autobound.mechanics.roster import growth


class GrowthRules(unittest.TestCase):
    def test_signature_caps(self):
        self.assertEqual(growth.ceiling({}), 0)
        self.assertEqual(growth.ceiling({"volley": 100, "pierce": 3}), 8)
        self.assertEqual(growth.ceiling(dict(zip("abcdef", (1, 4, 4, 5, 4, 4)))), 21)
        self.assertEqual(growth.ceiling(dict.fromkeys("abcdef", 6)), 25)
        for n in (True, -1, 1.5):
            with self.assertRaises(ValueError):
                growth.ceiling({"a": n})

    def test_shared_ceiling(self):
        self.assertEqual(growth.shared_ceiling(dict.fromkeys("abcde",5), 2), 25)
        self.assertEqual(growth.shared_ceiling(dict.fromkeys("abcde",10), 2), 50)
        self.assertEqual(growth.shared_ceiling(dict.fromkeys("abcdefghij",5), 2), 50)
        self.assertEqual(growth.shared_ceiling({"a":300, "b":7}, 3), 22)
        self.assertEqual(growth.shared_ceiling({"a":300, "b":7}, 1), 10)
        for n in (0, True, -1, 1.5):
            with self.assertRaises(ValueError):
                growth.shared_ceiling({"a":1}, n)
        # Independently optimize over the two sets of up to five signatures.
        from itertools import combinations
        for scenarios in ((2,3,4,5,6,7), (1,1,3,4,5,8,9,11), (0,4,6,7,8,9,10)):
            slots = [set(row) for row in combinations(range(len(scenarios)), 5)]
            best = max(sum(min(v, 5*((i in a)+(i in b))) for i,v in enumerate(scenarios))
                       for a in slots for b in slots)
            self.assertEqual(growth.shared_ceiling(dict(enumerate(scenarios)), 2), best)

    def test_pair_excludes_recipients_and_stops_on_retirement(self):
        def unit(i, grade):
            return dict(id=i, symbol="W", grade=grade, imprints=[], rank=1, level=1)
        def spin(*batch):
            stage = dict(phase="draw", code="W"*9, award=True, members=batch)
            return dict(ok=True, joined=batch, stages=[stage], mods=dict(rewardMul=2))
        a,b = [unit(i,"prism") for i in (1,2)]
        c,d,e = [unit(i,"normal") for i in (3,4,5)]
        run = dict(opts={},rows=[
            dict(wave=1, spins=[spin(a,b,c)], steps=[], field=[a,b,c]),
            dict(wave=2, spins=[spin(d), spin(e)], steps=[dict(kind="intake", phase="draw2", victim=b)],
                 field=[a,c,d,e])])
        actors = {"1": {}, "2": {}}
        t = growth.together(run, {"W":{"prism":"majesty", "normal":"brace"}}, actors)["1/1"]
        self.assertEqual(t["supply"], {"brace":2})
        self.assertEqual(t["first_retirement"],2)
        self.assertEqual(t["fields"],[dict(wave=1, bounds=1,total=0,individual=[0,0])])
        self.assertEqual(t["shared_bound"],2)
        self.assertEqual(actors["1"]["payout"]["doubled"],True)

    def test_handoff(self):
        def actor(uid, sym="W", grade="normal", *tags):
            return dict(id=uid, symbol=sym, grade=grade, level=1+len(tags), rank=1,
                        imprints=[dict(id=t, level=1) for t in tags])
        a, b, d = actor(1), actor(2, "A"), actor(3, "A")
        p, q = actor(4, "W", "prism"), actor(5, "A", "prism")
        upgraded = actor(4, "W", "prism", "volley")
        signatures = {"W": {"normal": "brace", "prism": "majesty"},
                      "A": {"normal": "volley", "prism": "timeless"}}
        run = dict(opts={}, rows=[
            dict(wave=1, spins=[dict(ok=True, joined=[a,b])], steps=[], field=[a,b]),
            dict(wave=2, spins=[dict(ok=True, joined=[p,d]), dict(ok=False)],
                 steps=[dict(kind="intake", phase="draw1", tag="brace", victim=a, before=b),
                        dict(kind="intake", phase="field", tag="volley", victim=d, before=p, after=upgraded)],
                 field=[b,upgraded]),
            dict(wave=3, spins=[dict(ok=True, joined=[q])],
                 steps=[dict(kind="intake", phase="draw1", tag="majesty", victim=upgraded, before=b)],
                 field=[b,q])])
        old, new = growth.track(run, signatures).values()
        self.assertEqual((old["supply"], old["fed"]), ({"volley": 2}, {"volley": 1}))
        self.assertEqual(old["retired"], 3)
        self.assertEqual(old["deployments"], 1)
        self.assertEqual(old["trail"][0]["step"], 2)
        self.assertEqual(new["supply"], {"volley": 1})
        self.assertEqual(new["transfers"], 0)
        run["rows"][2]["spins"][0]["joined"] = [a]
        with self.assertRaises(ValueError):
            growth.track(run, signatures)

    def test_outcomes(self):
        u = dict(peak=23, first_field=None, fed_bound=24, supply_bound=24)
        self.assertEqual(growth.outcome(u), "insufficient_supply")
        u.update(supply_bound=25)
        self.assertEqual(growth.outcome(u), "insufficient_transfers")
        u.update(fed_bound=25)
        self.assertEqual(growth.outcome(u), "unused_or_replaced")
        u.update(peak=25)
        self.assertEqual(growth.outcome(u), "completed_between_battles")
        u.update(first_field=38)
        self.assertEqual(growth.outcome(u), "deployed")


if __name__ == "__main__":
    unittest.main()
