"""Keep observed durations independent from estimates and from earlier saves."""
import csv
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

    def hold(self, receiver=7):
        self.act("absorb_drag")
        self.act("bulk_intake", {"locked": [2, 3]}, id=receiver, taken=10)

    def single(self, receiver=7, effect="convert", marks=5):
        self.act("absorb_drag")
        self.act("intake", {"effect": effect}, id=receiver, marks=[{}]*marks)

    def test_locks_are_charged_once_and_release_returns_to_setup(self):
        self.act("absorb_lock", id=2, locked=True)
        self.hold()
        self.hold()
        self.act("absorb_lock", id=2, locked=False)
        self.act("absorb_lock", id=3, locked=False)  # restored from a previous wave
        self.act("absorb_lock", id=9, locked=False, skipped=True)
        for _ in range(3):
            self.single()
        a, b = self.timeline.rows()
        self.assertEqual((a["press_to_last_s"], a["press_to_receipt_s"]), (10, 11))
        self.assertEqual((a["hold_s"], a["total_s"], b["total_s"]), (15, 19, 15))
        self.assertEqual((a["locks"], a["unlocks"], b["locks"], b["unlocks"]), (1, 1, 0, 0))
        self.assertEqual((a["estimated_saved_s"], b["estimated_saved_s"]), (31, 35))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            summary = dict(groups=2, grouped=20, lock_s=8, grouped_s=30)
            self.timeline.export(root, dict(absorption=summary))
            holds = load(root / "timing.json")["holds"]
            self.assertEqual((holds["estimated_saved_s"], holds["unassigned_lock_s"]), (62, 4))
            with (root / "holds_by_size.csv").open(encoding="utf8") as src:
                (row,) = csv.DictReader(src)
            self.assertEqual((row["groups"], row["comparable"], float(row["estimated_saved_s"])),
                             ("2", "2", 66))
            with (root / "holds.csv").open(encoding="utf8") as src:
                self.assertEqual(len(list(csv.DictReader(src))), 2)
            summary["grouped"] += 1
            with self.assertRaisesRegex(ValueError, "Inconsistent"):
                self.timeline.export(root, dict(absorption=summary))

    def test_missing_baseline_is_blank_and_partial_holds_do_not_count(self):
        for _ in range(2):
            self.single()
        self.single(receiver=3)
        self.single(effect="upgrade")
        self.single(marks=3)
        self.hold()
        self.emit("request", info={})
        self.emit("delivery")
        self.emit("state", absorbed={})
        (r,) = self.timeline.rows()
        self.assertEqual(r["single_samples"], 2)
        self.assertIsNone(r["estimated_saved_s"])
        self.assertIsNone(self.timeline.report()["holds"]["estimated_saved_s"])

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
