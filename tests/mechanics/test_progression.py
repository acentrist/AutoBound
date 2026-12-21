import unittest
from itertools import product

from autobound.mechanics.roster.progression import grade_odds


class Research(unittest.TestCase):
    def test_each_profile_has_unit_mass(self):
        for profile in product(range(4), repeat=4):
            odds = grade_odds(*profile)
            self.assertAlmostEqual(sum(odds.values()), 1)
            self.assertGreaterEqual(min(odds.values()), 0)
            self.assertEqual(odds["prism"] > 0, bool(profile[1] and profile[3]))

    def test_boundaries_and_gates(self):
        self.assertEqual(grade_odds(0, 0, 3, 3)["normal"], 1)
        self.assertEqual(grade_odds(0, 1, 0, 0)["advanced"], .15)
        self.assertEqual(grade_odds(3, 3, 3, 3), dict(normal=.8, advanced=.15, rare=.045, legendary=.004, prism=.001))
        self.assertEqual([grade_odds(1, 1, 0, i)["prism"] for i in range(4)], [0, .0002, .0005, .001])
        for bad in (-1, 4, 2.5, True, "3"):
            with self.assertRaises(ValueError):
                grade_odds(1, 2, 3, bad)
