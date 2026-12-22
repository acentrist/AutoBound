"""Guards for identity-based transfer attribution on the planned draw."""
import unittest

from autobound.mechanics.slots import seal


def intake(uid, sym, prev, post, phase="draw1"):
    x = dict(kind="intake", phase=phase, victim=dict(id=uid, symbol=sym))
    return x | dict(sealBefore=prev, sealAfter=post)


def draw(prev, post, sym="W", accepted=True):
    return dict(ok=accepted, sealBefore=prev, sealAfter=post, mods=dict(forced=[sym]*3))


def wave(n, steps, spins, first=None, last=None, reserve=None):
    return dict(wave=n, steps=steps, spins=spins, reserve=reserve, sealOpen=first,
                sealAfterStones=first, sealPre=last, sealClose=last, sealNext=last, after={})


class TestSeal(unittest.TestCase):
    def setUp(self):
        self.fresh = {}
        self.active = dict(used=2, symbol="W")
        self.used = dict(used=2)
        self.opening = wave(1, [], [], {}, {}, 8)
        self.reserved = intake(8, "W", {}, self.active)
        self.paid = draw(self.active, self.used)

    def check(self, rows, which, trigger, source, ok=True, fixed=True):
        seen = seal.trace(dict(rows=[self.opening, *rows]))
        windows = [dict(wave=rows[-1]["wave"], position=which, ready=ok, fixed=fixed, consumed=8)]
        seal.match(windows, seen)
        self.assertEqual(windows[0]["origin"], source)
        self.assertIs(windows[0]["attributed"], trigger)
        return seen

    def test_panel(self):
        self.assertEqual(len(set(seal.schedules())), 3*3*7*3)

    def test_joker_does_not_take_credit(self):
        rows = [wave(2, [intake(2, "Joker", {}, {}), self.reserved], [self.paid], {}, self.used)]
        events = self.check(rows, 1, True, 8)
        self.assertEqual([e["victim"] for e in events if e["trigger"]], [8])

    def test_equal_symbols_do_not_merge(self):
        rows = [wave(2, [intake(9, "W", {}, self.active), intake(8, "W", self.active, self.active)],
                     [self.paid], {}, self.used)]
        self.check(rows, 1, False, 9)

    def test_refusal_and_recovery(self):
        refused = draw(self.active, self.active, accepted=False)
        r = wave(2, [self.reserved], [refused, self.paid], {}, self.used)
        self.check([r], 1, False, None, False, False)
        self.check([r], 2, True, 8)

    def test_loss_and_reacquisition(self):
        x = dict(used=2, symbol="W")
        r = wave(2, [self.reserved], [draw(None,None), draw(x,self.used)], {}, self.used)
        self.check([r], 2, False, None)

    def test_prior_wave_is_not_a_fresh_reserved_donor(self):
        r = wave(2, [intake(8,"W",{},self.active,"field")], [], {}, self.active)
        next_row = wave(3, [], [self.paid], self.active, self.used)
        self.check([r, next_row], 1, False, 8)

    def test_spent_without_fixed_cells(self):
        r = wave(2, [self.reserved], [draw(self.active,self.used,"D")], {}, self.used)
        self.check([r], 1, False, None, False, False)

    def test_stale_and_expired_marker(self):
        state = {"used": 2, "symbol": "W"}
        for kind in ("poor", "battle", "victory", "stone"):
            self.assertEqual(seal.advance(state, 2, kind), (state, None))
        for kind in ("paid", "free", "automatic"):
            self.assertEqual(seal.advance(state, 2, kind), (self.used, "W"))
            self.assertEqual(seal.advance(state, 3, kind), (self.used, None))
        self.assertEqual(seal.advance(state, 2, "absorb", "A"), (state, None))
        self.assertEqual(seal.advance(state, 3, "absorb", "A"), (dict(used=3, symbol="A"), None))
        self.assertEqual(state, self.active)

    def test_ordering_joker_and_rejected_requests(self):
        state = {}
        for kind, donor in (("absorb", "Joker"), ("poor", None), ("stone", None)):
            state, output = seal.advance(state, 2, kind, donor)
            self.assertEqual((state, output), ({}, None))
        state, _ = seal.advance(state, 2, "absorb", "W")
        self.assertEqual(state, self.active)
        self.assertEqual(seal.advance(state, 2, "absorb", "Joker"), (state,None))
        self.assertEqual(seal.advance(state, 2, "free"), (self.used,"W"))
        self.assertEqual(seal.advance(self.used,2,"absorb","W"), (self.used,None))
        with self.assertRaises(ValueError):
            seal.advance({}, 2, "absorb", "X")
        with self.assertRaises(ValueError):
            seal.advance({}, 2, "not an event")
