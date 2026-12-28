"""Validate individual donor previews, returns and recovery before consuming a unit."""
from autobound.core.records import require
from tests.watch.validation.input_checks import number


class Transfers:
    def __init__(self):
        self.removed = set()
        self.preview = self.opened = None
        self.recovery = []
        self.elapsed = 0.0

    def request(self, pending):
        name, info = pending.name, pending.info
        if self.recovery:
            expected, value = self.recovery[0]
            require(name == expected and (info == value if name == "absorb_drag"
                    else all(info.get(k) == v for k, v in value.items())), "Unexpected receiver recovery step")
        else:
            require(name != "place" or info.get("role") != "separate", "Unrequested receiver placement")
        if self.preview:
            require(name == "intake", "Outstanding absorption preview")
        if name == "absorb_drag":
            require(self.removed.isdisjoint((info["receiver"], info["victim"])), "Reused removed unit")

    def accept(self, pending, receipt, at):
        name, info = pending.name, pending.info
        if self.recovery:
            require(not receipt.get("returned"), "Repeated donor return")
            self.recovery.pop(0)
        if name == "absorb_drag":
            require(not self.preview, "Overlapping intake")
            require(receipt.get("returned", False) is pending.returned,
                    "Donor return differs from delivery")
            if receipt.get("returned"):
                other = receipt.get("other")
                require(number(other) and other > 0 and other not in (info["receiver"], info["victim"])
                        and other not in self.removed and receipt["count"] == info["count"] >= 3,
                        "Unconfirmed donor return")
                self.recovery = [
                    ("absorb_mode", {"enabled": False}),
                    ("place", dict(role="separate", id=info["receiver"], donor=info["victim"], other=other)),
                    ("absorb_mode", {"enabled": True}),
                    ("absorb_drag", info),
                ]
                return
            self.preview, self.opened = info, pending.at
        elif name == "intake":
            require(self.preview == info, "Intake differs from preview")
            self.elapsed += at - self.opened
            self.removed.add(info["victim"])
            self.preview = self.opened = None

    def summary(self):
        return dict(individual=len(self.removed), individual_s=round(self.elapsed, 3))
