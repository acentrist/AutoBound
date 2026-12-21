"""Independent checks for contingent pick, skip and discard decisions."""
from functools import lru_cache
from itertools import permutations
from unittest import TestCase

from autobound.mechanics.economy import core_path, offers


class WindowTests(TestCase):
    def setUp(self):
        self.cores = {str(i):dict(rarity=t) for i,t in enumerate("CCCUUURRRLLCCUUURRR", 40)}
        self.echo = {k:dict(offer=k in ("40","43","48")) for k in self.cores}

    def solve(self, goal, **kwargs):
        return core_path.chances(self.cores, self.echo, goal, **kwargs)

    def test_miss_and_take_one(self):
        for start in (1, 7, 10):
            rows = self.solve(["41"], order=start, guarantees=1, boosted=["41"], windows=4)
            miss = 1.
            for k, row in enumerate(rows, start):
                miss *= offers.core_odds(self.cores, self.echo, ["41"], k, guarantees=1, boosted=["41"])[0]
                self.assertAlmostEqual(row["probability"][0], 1-miss)
            self.assertEqual(row["countdown"], sum(offers.wait(i) for i in range(start,start+4)))

    def test_empty_locked_and_dependent_goal(self):
        self.assertEqual(self.solve(["41"], held=["41"])[0]["probability"], [1.]*3)
        self.assertEqual(self.solve(["41"], locked=["41"])[-1]["probability"], [0.]*3)
        self.cores["32"] = dict(rarity="L")
        self.echo["32"] = dict(offer=False)
        self.assertEqual(self.solve(["32"])[-1]["probability"], [0.]*3)
        self.assertGreater(self.solve(["32","40"])[1]["probability"][0],0.)
        with self.assertRaises(ValueError):
            self.solve(["41","41"])
        with self.assertRaises(ValueError):
            self.solve(["41"], held=["40"], locked=["40"])
        with self.assertRaises(ValueError):
            self.solve(["41"], boosted=["32"])

    def test_full_inventory_by_all_hands(self):
        # Two targets, three remaining windows and one optional redraw. After
        # each possible purchase, there are several ways to free a slot.
        initial = frozenset(["40","41","43","46","49","51","53","56"])
        goal = frozenset(["42","44"])
        boosts = {"42","44"}
        @lru_cache(None)
        def brute(held, left, redraw):
            if goal <= held:
                return 1.
            if len(goal-held) > left:
                return 0.
            other = brute(held, left-1, redraw)
            if redraw:
                other = max(other, brute(held, left, False))
            available = set(self.cores)-held
            best = {k:max(brute((held-{d})|{k},left-1, redraw) for d in held-goal)
                    for k in available & goal}
            expected = 0.
            for draw in permutations(sorted(available),3):
                value = max([other]+[best[k] for k in draw if k in best])
                if value == 0:
                    continue
                pool = available.copy()
                p, legend = 1., False
                for k in draw:
                    weights = dict(zip("CURL",offers.band(9,locked=legend)))
                    kind = self.cores[k]["rarity"]
                    members = {x for x in pool if self.cores[x]["rarity"]==kind}
                    if not any(self.cores[x]["rarity"]=="L" for x in pool):
                        weights["R"] += weights["L"]
                    within = .3*(k in boosts)+(1-.3*len(members & boosts))/len(members)
                    p *= weights[kind]*within/1000
                    pool.remove(k)
                    legend |= kind=="L"
                expected += p*value
            return expected

        # Use enough residual members that only Legendary can be exhausted.
        # Limit the comparison to one known non-target per held rarity.
        for i,t in enumerate("CCUURR", 60):
            self.cores[str(i)] = dict(rarity=t)
            self.echo[str(i)] = dict(offer=False)
        paths = self.solve(sorted(goal), held=sorted(initial), boosted=sorted(boosts), retries=1, windows=3)
        for n in (2,3):
            for b in (0,1):
                self.assertAlmostEqual(paths[n-1]["probability"][b], brute(initial,n,b), places=10)
