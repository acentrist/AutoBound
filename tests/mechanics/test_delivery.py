"""Verify payment rules separately from the outcome of ordinary rarity rolls."""
import unittest

from autobound.mechanics.slots import delivery


class PaymentTest(unittest.TestCase):
    def test_one_matching_class_and_all_wild(self):
        for mult in (1, 2):
            award = delivery.payment("WJJJJJJJJ", multiplier=mult)
            self.assertEqual((award["base"], award["guaranteed"], award["prism"]), (8*mult, mult, 6))
            self.assertTrue(award["calls"][5]["special"])
            wild = delivery.payment("J"*9, multiplier=mult)
            self.assertTrue(wild["award"])
            self.assertEqual(wild["guaranteed"], 0)
            self.assertIsNone(wild["prism"])
            self.assertTrue(wild["calls"][-1]["special"])

    def test_extra_grants_do_not_double(self):
        for mult in (1, 2):
            r = delivery.payment("WJWWWWWWW", ids=("07", "20", "22"), multiplier=mult)
            self.assertEqual(r["extras"], [("ResonantAnvil", "W", 1)]+[("Wildcard", "W", 1)]*2)
            self.assertEqual((r["base"], r["guaranteed"]), (8*mult, mult))

    def test_eligible_lines_depend_on_follow_up(self):
        previous = "WWWWWWAWW"
        torch = delivery.payment("W"*9, previous=previous)
        nudge = delivery.payment("W"*9, previous=previous, column=1)
        self.assertEqual([a["line"] for a in torch["calls"]], [3, 5, 6])
        self.assertEqual([a["line"] for a in nudge["calls"]], [1, 2, 3, 4, 5, 6])
        self.assertTrue(torch["award"] and nudge["award"])
        self.assertEqual(delivery.payment("W"*9, previous="W"*9)["calls"], [])
        self.assertFalse(delivery.payment("WWWWWWAWW")["award"])
        with self.assertRaises(ValueError):
            delivery.payment("W"*9, column=2)


if __name__ == "__main__":
    unittest.main()
