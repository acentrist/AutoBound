"""Keep observed durations separate by action, imprint outcome and launch."""
import tempfile
import unittest
from pathlib import Path

from autobound.core.records import load
from autobound.watch.performance import Performance


class Timings(unittest.TestCase):
    def setUp(self):
        self.timeline = Performance()
        self.now = self.action = 0

    def emit(self, kind, **data):
        self.now += 1
        self.timeline.observe(dict(t=self.now, wave=10, kind=kind, data=data))

    def act(self, name, info=None, **receipt):
        self.action += 1
        self.emit("request", info=info or {})
        self.emit("delivery")
        for _ in range(receipt.get("taken", 0)):
            self.emit("state", absorbed={})
        self.emit("accepted", action=self.action, name=name, receipt=receipt)

    def single(self, receiver=7, effect="convert", marks=5):
        self.act("absorb_drag")
        self.act("intake", {"effect": effect}, id=receiver, marks=[{}]*marks)

    def test_each_confirmed_pair_includes_its_drag_and_only_its_own_wait(self):
        for _ in range(19):
            self.single()
        self.act("absorb_drag")
        self.now += 3
        self.act("intake", {"effect": "convert"})
        self.single(effect="upgrade", marks=2)
        self.act("absorb_drag")
        self.emit("request", info={"effect": "insert"})
        self.emit("delivery")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            summary = dict(individual=21, individual_s=108)
            self.timeline.export(root, dict(absorption=summary))
            report = load(root / "timing.json")
            self.assertEqual(report["transfers"], {
                "convert": dict(count=20, total_s=103, median_s=5, p95_s=5),
                "upgrade": dict(count=1, total_s=5, median_s=5, p95_s=5),
            })
            self.assertEqual(report["actions"]["absorb_drag"]["count"], 22)
            summary["individual"] += 1
            with self.assertRaisesRegex(ValueError, "Inconsistent"):
                self.timeline.export(root, dict(absorption=summary))

    def test_older_bulk_actions_do_not_inflate_single_times(self):
        self.act("absorb_drag")
        self.act("bulk_intake", {"locked": [2, 3]}, id=7, taken=10)
        self.assertEqual(self.timeline.report()["transfers"], {})

    def test_only_complete_empty_visits_count(self):
        self.emit("state", shopSkipped={})
        for middle in (None, "shop_reroll", "shop_buy"):
            self.act("shop_open")
            if middle:
                self.act(middle)
            self.act("shop_close")
        self.act("shop_open")
        out = self.timeline.report()
        self.assertEqual(out["shop"], dict(visits=3, skipped=1, empty=1, total_s=21, empty_s=5))
        self.assertEqual(out["actions"]["shop_open"]["before_input_s"], 4)
