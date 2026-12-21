"""Table-free checks for settlement and affordability."""
from unittest import TestCase

from autobound.mechanics.economy import budget, sessions


class WaveBudget(TestCase):
    def test_rounding_and_essence(self):
        self.assertEqual(budget.settlement(40, True, 19.5, 1, loot=7.9, bonus=5),
                         dict(reward=120, grant=400, total=520, essence=6))
        self.assertEqual(budget.settlement(45, True, 21, 6)["essence"], 4)
        self.assertEqual(budget.settlement(41, True, 20, 3)["total"], 500)
        self.assertEqual(budget.settlement(1, True, 0, 0)["total"], 530)
        with self.assertRaises(ValueError):
            budget.settlement(0, False, 0, 0)

    def test_price_after_recovery(self):
        for blast in ("none", "win", "loss"):
            self.assertEqual(sessions.target_price(["31"], True, "win", blast), 0)
            self.assertEqual(sessions.target_price(["31"], True, "loss", blast), 150)
            self.assertEqual(sessions.target_price(["16"], True, "loss", blast), 150 if blast == "win" else 125)
        self.assertEqual(sessions.target_price(["11"], False, "loss", "none"), 50)
        self.assertEqual(sessions.target_price(["11"], False, "win", "none"), 50)
        self.assertEqual(sessions.target_price(["11"], True, "loss", "none"), 75)

    def test_loss(self):
        self.assertEqual(budget.settlement(10, False, 0, 0, refund=100)["total"], 510)
        self.assertEqual(budget.settlement(10, False, 0, 0, refund=100, gameOver=True)["total"], 410)
        self.assertEqual(budget.settlement(10, False, 0, 0)["essence"], 1)

    def test_consecutive_attempts(self):
        for gold, credits, x2, left, count in (
                (500, 0, 0, 50, 3), (500, 0, 1, 50, 2), (500, 0, 2, 50, 2),
                (500, 3, 0, 50, 6), (199, 1, 1, 199, 0), (1350, 0, 0, 0, 6)):
            steps = budget.cash_plan(gold, credits, x2)
            self.assertEqual(len(steps), count+1)
            self.assertEqual(steps[-1]["coins"], left)
            self.assertFalse(steps[-1]["ok"])
            self.assertEqual(steps[-1]["after"], max(0, credits-count))
            self.assertEqual(steps[-1]["paid"], max(0, count-credits))
        with self.assertRaises(ValueError):
            budget.cash_plan(100, -1)
