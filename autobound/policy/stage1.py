"""Reviewed Stage 1 limits shared by the decision tables and the visible session."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Deployment:
    """Virtual game coordinates. The inset is for temporarily separating two sprites."""

    left: int = 234
    right: int = 394
    top: int = 174
    bottom: int = 244
    inset: int = 4
    radius: int = 15

    def contains(self, x, y, *, interior=False):
        gap = self.inset if interior else 0
        return self.left + gap <= x <= self.right - gap and self.top + gap <= y <= self.bottom - gap

    def near(self, actual, target):
        return (actual["x"] - target["x"])**2 + (actual["y"] - target["y"])**2 <= self.radius**2


FIELD = Deployment()
CORE_SLOTS = 8
ITEM_SLOTS = 8
CONTRACT_COST = 200
X2_SURCHARGE = 200

# The last five positions were refreshed before delivery in the Hammer panel.
STRIP_LENGTH = 64
FIRST_STABLE_STOP = 6
