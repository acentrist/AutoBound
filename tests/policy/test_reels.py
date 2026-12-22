"""Compare the live Hammer policy with unpruned combinations and actual receipts."""
import os
import random
import unittest
from pathlib import Path

from autobound.policy import nudge, reels
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.workspace import OUTPUT

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))
PANEL = OUTPUT / "stage1-27477013/expeditions/expedition-27477013-159ef7c7d772"


def fixture(x, y, z):
    # The first stable window is stop 6. Pad out an independently bounded domain.
    return ["SSMMD" + s + "H" * (59 - len(s)) for s in (x, y, z)]


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Hammer(unittest.TestCase):
    def setUp(self):
        self.lua = self.enterContext(Lua(DLL))
        reels.prepare(self.lua)

    def check(self, view):
        result = reels.decide(self.lua, view)
        self.assertEqual(result, reels.enumerate_stops(view), view)
        if view.get("actions"):
            reverse = dict(view, actions=list(reversed(view["actions"])))
            self.assertEqual(result, reels.decide(self.lua, reverse))
        return result

    def test_direct_wins_and_ties(self):
        full = dict(target="W", strips=fixture("WJWAAA", "JWWAAA", "WWWAAA"), latest=[9]*3)
        self.assertEqual(self.check(full)["direct"], 4)
        self.assertEqual(self.check(dict(full, target="M"))["symbol"], "A")
        self.assertEqual(self.check(dict(full, strips=["J"*64]*3))["direct"], 0)
        self.assertEqual(self.check(dict(full, strips=["D"*64]*3))["stops"], [9]*3)
        self.assertEqual(reels.render(["W" + "S"*62 + "A"]*3, [64]*3), "AAAWWWSSS")

    def test_assisted_stop(self):
        base = dict(target="W", strips=fixture("WWM", "WWW", "WJW"), latest=[6]*3)
        self.assertEqual(self.check(base)["assist"], 0)
        down = dict(base, actions=nudge.moves())
        self.assertEqual(self.check(down)["assist"], 2000)
        self.assertEqual(self.check(dict(down, candle=1))["assist"], 10000)
        self.assertEqual(self.check(dict(down, preview=dict(col=1, symbol="A")))["assist"], 0)
        up = dict(down, strips=fixture("MWW", "WWJ", "WWW"))
        self.assertEqual(self.check(up)["assist"], 0)
        self.assertEqual(self.check(dict(up, candle=1, actions=nudge.moves(True)))["assist"], 2000)

    def test_partial_stops(self):
        v = dict(target="W", strips=fixture("WWMWWW", "AAAAWW", "WSWMDW"), latest=[9, 8, 7])
        self.assertEqual(self.check(dict(v, fixed=[6, False, False]))["stops"][0], 6)
        self.assertEqual(self.check(dict(v, fixed=[False, 9, 6]))["stops"][1:], [9, 6])
        self.assertEqual(self.check(dict(v, fixed=[8, 9, 9]))["stops"], [8, 9, 9])

    def test_full_product_on_bounded_cases(self):
        rng = random.Random(6101)
        for i in range(180):
            alphabet = ("WWAJ", "JAWD", "AAAWWDJ", "WASMDHJ")[i % 4]
            strips = fixture(*("".join(rng.choices(alphabet, k=8)) for _ in range(3)))
            view = dict(strips=strips, target="WADSHM"[i % 6], latest=[rng.randint(6, 11) for _ in range(3)])
            if i % 3:
                view["actions"] = nudge.moves(i % 2 == 0)
            if i % 5 == 0:
                view["candle"] = 1 + i % 3
            if i % 7 == 0:
                view["fixed"] = [False, 7, False]
            self.check(view)

    def test_bad_input_is_not_a_stop(self):
        v = dict(target="A", strips=["W"*64]*3)
        for change in [dict(strips=["W"*63]*3), dict(strips=["?"*64]*3), dict(target="J"),
                       dict(fixed=[1, False, False]), dict(latest=[64, 64, 5]),
                       dict(actions=nudge.moves()*2), dict(actions=nudge.moves(cycle=True)),
                       dict(actions=nudge.moves(), candle=2, preview=dict(col=2, symbol="W"))]:
            with self.assertRaises(ValueError):
                reels.decide(self.lua, dict(v, **change))

    def test_delivery_pattern(self):
        c = reels.audit(reels.records(PANEL), self.lua)["counts"]
        self.assertEqual(c["spins"], 1389)
        self.assertEqual((c["late_columns"], c["late_changes"]), (98, 90))
        self.assertEqual((c["stable_columns"], c["stable_changes"]), (4069, 0))
        self.assertEqual((c["new_direct"], c["stable_direct"]), (604, 604))
        self.assertEqual((c["new_target"], c["stable_target"]), (442, 442))
        self.assertEqual((c["new_assist_basis_points"], c["stable_assist_basis_points"]), (757000, 284000))
        self.assertEqual(c["new_lines"] - c["stable_lines"], -241)
        self.assertLess(c["new_last_shift"], c["stable_last_shift"])
