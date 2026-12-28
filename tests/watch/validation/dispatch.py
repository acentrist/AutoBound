"""Match a visible request with its delivery steps and later receipt."""
from __future__ import annotations

from dataclasses import dataclass

from autobound.core.records import require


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
    returned: bool = False

    @classmethod
    def from_request(cls, data, steps, frame, at):
        return cls(action=data["action"], name=data["name"], info=data["info"], control=data["control"],
                   expected=list(steps), last_frame=frame, at=at)

    @property
    def next_step(self):
        return self.expected[0] if self.expected else "receipt"

    def deliver(self, data, frame, at):
        require(self.expected and data["action"] == self.action and frame > self.last_frame,
                "Unexpected delivery or same-frame action")
        step = data["step"]
        require(data["control"] == self.control, "Delivery differs from visible intent")
        if self.name == "absorb_drag" and step == "return":
            require(self.expected in (["move", "drop"], ["drop"]),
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
