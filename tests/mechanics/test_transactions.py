"""Boundary cases for item purchasing, inventory limits and interest."""
from unittest import TestCase

from autobound.mechanics.economy import transactions as tx


class Commerce(TestCase):
    def test_interest_thresholds(self):
        self.assertEqual([tx.interest(v) for v in (0, 99, 100, 199, 200, 499, 500, 1000)],
                         [0, 0, 10, 10, 20, 40, 50, 50])
        self.assertEqual(tx.interest(1000, 0), 0)
        with self.assertRaises(ValueError):
            tx.interest(-1)

    def test_used_card_and_discount(self):
        original = dict(cash=0, stock=5, level=0, picked=False, used=False)
        prices = [2, 3, 4]
        self.assertEqual(tx.trade(prices, original, 6, discount=True), (original, "insufficient"))
        initial = dict(original, cash=8)
        bought, outcome = tx.trade(prices, initial, 6, discount=True)
        self.assertEqual((outcome, bought["cash"], bought["stock"], bought["used"]), ("bought", 7, 6, True))
        self.assertEqual(initial["cash"], 8)
        self.assertEqual(tx.trade(prices, bought, 6), (bought, "sold"))
        state = bought
        for lev in (2, 3):
            state, outcome = tx.trade(prices, dict(state, picked=False), 6, discount=True)
            self.assertEqual((state["level"], outcome, state["stock"]), (lev, "upgraded", 6))
        self.assertEqual(state["cash"], 0)
        self.assertEqual(tx.trade(prices, dict(state, picked=False), 6)[1], "capped")
        sold, outcome = tx.trade(prices, state, 6, delete=True, rate=.8)
        self.assertEqual((sold["cash"], sold["stock"], sold["level"], outcome), (7, 5, 0, "deleted"))
        self.assertTrue(sold["used"])
        self.assertEqual(tx.trade(prices, dict(initial, stock=6), 6)[1], "full")

    def test_deletion(self):
        self.assertEqual(tx.refund([2, 3, 4], 3, .8), 7)
        self.assertEqual(tx.refund([4, 6], 1, .8), 3)
        self.assertEqual(tx.refund([7], 1, .5), 3)
        with self.assertRaises(ValueError):
            tx.refund([2, 3], 3, .5)
        with self.assertRaises(ValueError):
            tx.trade([2], dict(stock=0, level=1, cash=2), 6)
