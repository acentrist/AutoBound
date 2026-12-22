"""Small ordered draws. Check the rarity-count calculation by listing outcomes."""
import unittest
from collections import Counter
from itertools import combinations

from autobound.mechanics.roster import traits


def hands(table, ids, rank, count, taken=()):
    if not count:
        yield taken, 1
        return
    sizes = Counter(table[k]["rarity"] for k in ids)
    weights = dict(zip(traits.TIERS, traits.WEIGHTS[rank]))
    for i, k in enumerate(ids):
        tier = table[k]["rarity"]
        p = weights[tier] / sum(weights[j] for j in sizes) / sizes[tier]
        for result, prob in hands(table, ids[:i]+ids[i+1:], rank, count-1, taken+(k,)):
            yield result, prob*p


class TraitDraw(unittest.TestCase):
    def setUp(self):
        self.cards = {k: dict(rarity=t, variants=[dict(chance=.75), dict(chance=.25)])
                      for k, t in zip("abcdefg", ["common"]*3+["rare"]*2+["legend"]*2)}
        self.pools = ["ad", "acdf", "acefg", "bcdefg"]

    def sequences(self, branch, count):
        a, b, c, d = self.pools
        for (x,), px in hands(self.cards, a, 1, 1):
            for (y,), py in hands(self.cards, b.replace(x, ""), 2, 1):
                for (z,), pz in hands(self.cards, c.replace(x, "").replace(y, ""), 2, 1):
                    second = y if branch == 1 else z
                    last = d.replace(x, "").replace(second, "")
                    for result, prob in hands(self.cards, last, 3, count):
                        yield x, second, result, px*py*pz*prob

    def test_all_marginals(self):
        for branch in (1, 2):
            for size in (1, 3):
                got = traits.calculate(self.cards, self.pools, branch, size)
                reference = {k: Counter() for k in traits.METRICS}
                for a, b, last, p in self.sequences(branch, size):
                    reference["first"][a] += p
                    reference["selected"][b] += p
                    reference["picked"][last[0]] += p
                    reference["lastOffered"][last[-1]] += p
                    for x in last:
                        reference["available"][x] += p
                    for x in (a, b, *last):
                        reference["all"][x] += p
                        reference["allMax"][x] += p/4
                for col in reference:
                    self.assertEqual(set(got[col]), set(reference[col]))
                    for k, prob in reference[col].items():
                        self.assertAlmostEqual(got[col][k], prob)

    def test_one_card_per_final_choice(self):
        seq = list(self.sequences(2, 3))
        for n in range(1, 4):
            for goal in combinations(self.cards, n):
                possible = prior = 0
                for a, b, last, p in seq:
                    if set(goal) <= {a, b}:
                        prior += p
                    if any(set(goal) <= {a, b, z} for z in last):
                        possible += p
                x = traits.calculate(self.cards, self.pools, 2, 3, goal, True)["target"]
                self.assertAlmostEqual(x["can_finish"], possible/4**n)
                self.assertAlmostEqual(x["before_final"], prior/4**n)

    def test_empty_tiers(self):
        self.assertEqual(traits.rarity_steps((0, 2, 0), 3, 2), ((0, .5, 0), (0, .5, 0)))
        self.assertEqual(traits.rarity_steps((0, 1, 1), 2, 1)[0], (0, .95, .05))
        with self.assertRaises(ValueError):
            traits.rarity_steps((2, 0, 0), 3, 3)

    def test_bad_requests(self):
        for goals in ("aa", "abcd", "v"):
            with self.assertRaises(ValueError):
                traits.calculate(self.cards, self.pools, 2, 3, goals)
        with self.assertRaises(ValueError):
            traits.calculate(self.cards, self.pools, 3, 3)
        with self.assertRaises(ValueError):
            traits.owner_route({}, "W11")


if __name__ == "__main__":
    unittest.main()
