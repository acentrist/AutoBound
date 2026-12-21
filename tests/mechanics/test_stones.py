import unittest

from autobound.mechanics.economy import stones


class StoneMarket(unittest.TestCase):
    def test_hidden_stand_and_explicit_holes(self):
        p = dict(slots=0, show=False, offers=[dict(offer=["01"])])
        self.assertEqual(stones.appearances(p, "01"), [])
        p.update(slots=4, show=True, offers=[dict(offer=["01", "08", "14", False]),
                                             dict(offer=["02", "09", "17", "01"])])
        self.assertEqual(stones.appearances(p, "01"), [1, 0, 0, 1])
        self.assertEqual(stones.appearances(p, "21"), [0, 0, 0, 0])

    def test_ordinary_followup(self):
        state = dict(spinsLeft=2, coins=149, freeSpinCredits=0, spinCost=150, paidSpinsInWave=1)
        self.assertEqual(stones.normal_charge(state, 150), (False, state))
        free = dict(state, freeSpinCredits=1)
        self.assertEqual(stones.normal_charge(free, 150), (True, dict(state, spinsLeft=1)))
        self.assertEqual(stones.normal_charge(dict(free, spinsLeft=0), 150)[0], False)
        exact = dict(state, coins=150)
        self.assertEqual(stones.normal_charge(exact, 150),
                         (True, dict(state, coins=0, spinCost=200, spinsLeft=1, paidSpinsInWave=2)))
        self.assertEqual(exact["coins"], 150)

    def test_conflicts_and_restrictions_are_distinct(self):
        pairs = {k: dict(restricted=k in ("B02", "C01"), conflicts=[]) for k in ("C01", "B01", "B02", "A01", "S01")}
        self.assertEqual(stones.eligible_triples(pairs, pairs, "A"), [("C01", "B01", "A01")])
        pairs["S01"]["conflicts"] = ["B01"]
        self.assertFalse(stones.eligible_triples(pairs, pairs, "S"))
        pairs["C01"]["restricted"] = False
        self.assertEqual(stones.eligible_triples(pairs, pairs, "S"), [("C01", "B02", "S01")])

    def test_seen_filter_and_reset_after_conflict(self):
        ids = ("C01", "B01", "A01", "A02", "A03")
        pairs = {k: dict(restricted=False, conflicts=[]) for k in ids}
        for k in ("C01", "A02"):
            pairs[k]["conflicts"] = ["A02" if k == "C01" else "C01"]
        def measure(seen):
            return stones.refresh_options(pairs, ids, ("C01", "B01"), seen, ("A",))
        self.assertEqual(measure(("A01",))["options"], [("A03",)])
        retry = measure(("A01", "A03", "B01"))
        self.assertEqual(retry["options"], [("A01",), ("A03",)])
        self.assertEqual(retry["kept"], ["B01"])
        self.assertEqual(retry["reset"], ["A"])
        self.assertEqual(measure(ids)["kept"], ["B01", "C01"])
