"""Enumerate actual labelled hands independently of the compressed counts model."""
import unittest
from fractions import Fraction
from itertools import combinations, product
from math import comb

from autobound.mechanics.roster import awakening


def enumerated(size, desired):
    outcomes = [0]*4
    pool = set(range(size))

    def enumerate_stage(unknown, returned, selected):
        if len(selected) == 3:
            outcomes[len(selected & desired)] += 1
            return
        for new, seen in product(combinations(unknown, 2 if selected else 3),
                                 combinations(returned, 1 if selected else 0)):
            hand = set(new) | set(seen)
            picked = min(hand & desired or hand)
            enumerate_stage(unknown - hand, (returned | hand) - {picked}, selected | {picked})

    enumerate_stage(pool, set(), set())
    expected = comb(size, 3) * 2 * comb(size-3, 2) * 3 * comb(size-5, 2)
    assert sum(outcomes) == expected
    return tuple(Fraction(n, expected) for n in outcomes)


class Awakening(unittest.TestCase):
    def test_exact_outcome(self):
        for count in (0, 1, 2, 3, 4, 6, 9):
            self.assertEqual(awakening.chances(9, count), enumerated(9, set(range(count))))

    def test_wanted(self):
        for size in (9, 10, 11, 12, 14):
            self.assertEqual(awakening.chances(size, 1)[1], Fraction(7, size))
            self.assertEqual(awakening.chances(size, size)[3], 1)
        outcome = awakening.chances(12, 3)
        self.assertEqual(outcome[3], Fraction(1, 12))
        self.assertEqual(sum(outcome[2:]), Fraction(19, 33))

    def test_known(self):
        # Two prior selections, one priority card among the three passed.
        self.assertEqual(awakening.chances(12, 1, 2, 0, 1)[1], Fraction(1, 3))
        self.assertEqual(awakening.chances(12, 1, 2, 1, 0)[1], Fraction(2, 7))
        self.assertEqual(awakening.chances(12, 2, 3, 0, 0)[2], 1)
        for args in [(6, 1), (9, 10), (9, -1), (9, 2, 0, 1, 1), (9, 9, 2, 8, 1),
                     (9, 3, 1, 0, 3), (9, 4, 1, 0, 0), (12, 4, 4, 1, 0)]:
            with self.assertRaises(ValueError):
                awakening.chances(*args)
