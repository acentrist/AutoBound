"""Match a visible request with its delivery steps and later receipt."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from autobound.core.records import require

if TYPE_CHECKING:
    from autobound.watch.hold_checks import BulkIntake


@dataclass(slots=True)
class PendingAction:
    """One journal action, from the requested control to the last delivery frame."""

    action: int
    name: str
    info: dict
    control: dict
    expected: list[str]
    last_frame: int
    at: float
    delivered_at: float | None = None
    dismissed: bool = False
    returned: bool = False
    hold: BulkIntake | None = None

    @classmethod
    def from_request(cls, data, steps, frame, at):
        return cls(action=data["action"], name=data["name"], info=data["info"], control=data["control"],
                   expected=list(steps), last_frame=frame, at=at)

    @property
    def next_step(self):
        return self.expected[0] if self.expected else "receipt"

    def deliver(self, data, frame, at, *, single):
        require(self.expected and data["action"] == self.action and frame > self.last_frame,
                "Unexpected delivery or same-frame action")
        step = data["step"]
        require(data["control"] == self.control, "Delivery differs from visible intent")
        if self.name == "absorb_lock" and step == "dismiss":
            require(self.expected == ["activate"], "Lock dismissed without preview")
            self.dismissed = True
            self.expected.clear()
        elif self.name == "absorb_drag" and step == "return":
            require(single and self.expected in (["move", "drop"], ["drop"]),
                    "Return requires a lifted, undropped donor")
            self.returned = True
            self.expected.clear()
        else:
            require(step == self.next_step, "Delivery differs from visible intent")
            self.expected.pop(0)
        self.last_frame = frame
        self.delivered_at = at

    def check_receipt(self, data, frame):
        require(not self.expected and self.delivered_at is not None and frame > self.last_frame
                and data["action"] == self.action and data["name"] == self.name,
                "Unconfirmed or reordered receipt")

    def record_absorption(self, data, frame):
        """Older group transfers recorded one state event for each consumed unit."""
        require(self.hold is not None and not self.expected and frame > self.last_frame
                and data["action"] == self.action, "Unexpected hold step")
        self.hold.step(data["absorbed"], frame)
