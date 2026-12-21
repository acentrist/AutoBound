"""Synthetic first-draw odds, paired differences and cumulative ledger boundaries."""
import unittest

from autobound.core.validation import Checks
from autobound.mechanics.slots import draws


class PairedInputs(unittest.TestCase):
    def test_pairing(self):
        r = draws.contrast({2, 4, 5}, {2, 3}, 5)
        self.assertEqual((r["both"], r["lost"], r["gained"], r["neither"]), (1, 1, 2, 1))
        self.assertEqual(r["net"], 1)
        self.assertEqual(r["difference"], .2)
        self.assertEqual(r["win"]["count"], 3)
        self.assertEqual(r["win"]["trials"], 5)
        with self.assertRaises(ValueError):
            draws.contrast({1, 2}, {2, 3}, 2)
        with self.assertRaises(ValueError):
            draws.contrast(set(), set(), 0)

    def test_two_sided_tail(self):
        self.assertEqual(draws.discordance_p(0, 0), 1)
        self.assertEqual(draws.discordance_p(8, 0), 2/256)
        self.assertEqual(draws.discordance_p(1, 7), 18/256)
        self.assertEqual(draws.discordance_p(11, 12), 1)
        self.assertEqual(draws.discordance_p(30, 12), draws.discordance_p(12, 30))
        with self.assertRaises(ValueError):
            draws.discordance_p(-2, 0)

    def test_context(self):
        p = dict(A=.2, D=.1, H=.15, M=.15, S=.2, W=.2)
        arms = list(draws.ban_arms())
        self.assertEqual(len(set(arms)), 36)
        self.assertAlmostEqual(draws.chance(p,"W",None), (.035+.965*.25)**4)
        self.assertAlmostEqual(draws.chance(p,"W","D"), .008231133502880223)
        self.assertAlmostEqual(draws.chance(p,"W","A"), .01213807428313523)
        self.assertEqual(draws.chance(p,"W","S"), draws.chance(p,"W","A"))
        for t,b in (("X",None), ("W","W"), ("A","J")):
            with self.assertRaises(ValueError):
                draws.chance(p, t, b)
        self.assertTrue(draws.forced("WJJWJJWJJ","W"))
        for code in ("JJJJJJJJJ","WWWWWWWW","WWWWWWWWA"):
            self.assertFalse(draws.forced(code, "W"))

    def test_budget(self):
        row = dict(wave=1, after={}, calls=dict(open=100,shop=120,spins=150,ready=154,
                   battle=300,refresh=311,close=311), spins=[dict(drawStart=122, drawEnd=138, ok=True)])
        r = draws.ledger(row)
        self.assertEqual(r["sections"], dict(setup=20,actions=30,formation=4,combat=146,restock=11,door=0))
        self.assertEqual(r["starts"][0]["calls"], 16)
        end = dict(wave=2, calls=dict(open=311,shop=321,spins=321,ready=322,battle=344),
                   spins=[dict(drawStart=321,drawEnd=321,ok=False)])
        self.assertNotIn("door", draws.ledger(end)["sections"])
        q = Checks()
        job = dict(rows=[row,end],randomCalls=344)
        draws.validate_ledger(q,"test",job)
        self.assertFalse(q.failures)
        end["calls"]["open"] -= 1
        end["spins"][0]["ok"] = True
        draws.validate_ledger(q,"test",job)
        self.assertEqual(q.failures["run_calls"], 2)


class FirstChange(unittest.TestCase):
    def test_checkpoint_order(self):
        from copy import deepcopy

        from autobound.catalog import compare
        row = dict(wave=2,calls=dict(shop=7,battle=55),spins=[dict(generated="MWAHSSAMD",
                   joined=[dict(symbol="A",traits=[dict(id="01")])])])
        before = dict(rows=[dict(wave=1),row])
        self.assertIsNone(compare.divergence(before,before))
        after = deepcopy(before)
        after["rows"][1]["spins"][0]["joined"][0]["traits"][0]["id"] = "09"
        v = compare.divergence(before,after)
        self.assertEqual((v["wave"],v["group"],v["values"]),(2,"trait",["01","09"]))
        self.assertTrue(v["same_counts"])
        after["rows"][1]["calls"]["battle"] += 10
        after["rows"][1]["spins"][0]["generated"] = "WAHSMDMDW"
        v = compare.divergence(before,after)
        self.assertEqual(v["group"],"spin_generated")
        self.assertFalse(v["same_counts"])
        after["rows"][1]["spins"] = []
        self.assertEqual(compare.divergence(before,after)["lengths"],[1,0])
        after["rows"].pop()
        self.assertEqual(compare.divergence(before,after)["group"],"length")
