"""Exercise delivery order independently of the game and the wave ledger."""
import unittest

from autobound.watch.controls import Screens
from autobound.watch.dispatch import PendingAction


def request(name, target, method):
    data = dict(action=8, name=name, info={}, control=dict(screen="field", id=target, via=method))
    return PendingAction.from_request(data, Screens().request(data), frame=20, at=1)


def deliver(pending, step, frame, *, single=True, **changes):
    data = dict(action=pending.action, step=step, control=pending.control)
    pending.deliver({**data, **changes}, frame, frame / 20, single=single)


class Dispatch(unittest.TestCase):
    def test_receipt_needs_every_step_in_order_on_distinct_frames(self):
        drag = request("absorb_drag", "roster", "roster")
        data = dict(name="absorb_drag", action=8)
        for frame, step in enumerate(("lift", "move", "drop"), 21):
            self.assertEqual(drag.next_step, step)
            with self.assertRaisesRegex(ValueError, "Unconfirmed"):
                drag.check_receipt(data, frame)
            with self.assertRaisesRegex(ValueError, "same-frame"):
                deliver(drag, step, frame - 1)
            deliver(drag, step, frame)
        self.assertEqual(drag.next_step, "receipt")
        with self.assertRaisesRegex(ValueError, "Unexpected delivery"):
            deliver(drag, "drop", 24)
        for event, frame in ((data, 23), (dict(data, action=9), 24), (dict(data, name="place"), 24)):
            with self.assertRaisesRegex(ValueError, "Unconfirmed"):
                drag.check_receipt(event, frame)
        drag.check_receipt(data, 24)

    def test_failed_delivery_cannot_advance_or_change_the_target(self):
        drag = request("absorb_drag", "roster", "roster")
        for step, change in (("lift", {"action": 9}), ("lift", {"control": {}}), ("move", {}), ("return", {})):
            with self.subTest(step=step, change=change), self.assertRaises(ValueError):
                deliver(drag, step, 21, **change)
            self.assertEqual(drag.next_step, "lift")
            self.assertFalse(drag.returned)
        deliver(drag, "lift", 21)
        with self.assertRaisesRegex(ValueError, "Return requires"):
            deliver(drag, "return", 22, single=False)
        deliver(drag, "return", 22)
        self.assertTrue(drag.returned)
        self.assertEqual(drag.next_step, "receipt")
        with self.assertRaisesRegex(ValueError, "Unexpected delivery"):
            deliver(drag, "drop", 23)

    def test_lock_dismissal_requires_a_preview_and_replaces_activation(self):
        lock = request("absorb_lock", "panel_lock", "lock")
        with self.assertRaisesRegex(ValueError, "without preview"):
            deliver(lock, "dismiss", 21)
        deliver(lock, "preview", 21)
        self.assertEqual(lock.next_step, "activate")
        deliver(lock, "dismiss", 22)
        self.assertTrue(lock.dismissed)
        self.assertEqual(lock.next_step, "receipt")
        with self.assertRaisesRegex(ValueError, "Unexpected delivery"):
            deliver(lock, "activate", 23)
