"""Reconcile individual transfers, recovery steps and older group receipts."""
from __future__ import annotations

import re
from collections import Counter
from functools import cache

from autobound.core.records import require
from autobound.mechanics.rules import absorb_gain
from autobound.policy.roster_index import load_book
from autobound.watch.input_checks import number

_book = cache(load_book)


def identities(values):
    # Empty Lua tables serialize as {}.
    require(isinstance(values, list) or values == {}, "Invalid bulk identity list")
    require(all(number(i) and i for i in values) and len(set(values)) == len(values),
            "Duplicate or invalid bulk identity")
    return set(values)


def reward(unit):
    result = dict(id=unit["id"], gold=0, essence=0)
    lunch = 0
    seen = set()
    for trait in unit["traits"]:
        key = trait["id"]
        require(key not in {"14", "32"} and key not in seen, "Incompatible bulk donor trait")
        seen.add(key)
        if key in {"12", "13", "18"}:
            amount = int(trait["value"])
            allowed = (50, 75, 100, 150, 250) if key == "18" else (1, 2, 3, 4, 5)
            require(amount in allowed, "Unknown bulk reward")
            if key == "12":
                lunch = amount
            else:
                result["essence" if key == "13" else "gold"] = amount
    result["gain"] = absorb_gain(1, lunchbox=lunch, converted_grade=unit["grade"])
    return result


class BulkIntake:
    """One complete, locked partition must remain valid until the last removal."""

    def __init__(self, info):
        p, preview, roster = info["plan"], info["preview"], info["roster"]
        live = identities([u["id"] for u in roster])
        by_id = {u["id"]: u for u in roster}
        self.remaining = identities(p["victims"])
        self.first, self.receiver = p["first"], p["receiver"]
        self.protected = identities(p["protect"])
        followers = {u["id"] for u in roster if u.get("follower")}
        self.survivors = self.protected | followers | {self.receiver}
        require(identities(p["followers"]) == followers and len(self.survivors) == len(self.protected) + len(followers) + 1
                and live == self.remaining | self.survivors and not self.survivors.intersection(self.remaining)
                and self.protected == identities(info["locked"]), "Bulk protection mismatch")
        require(len(self.remaining) >= 4 and identities(info["queue"]) == self.remaining
                and self.first == info["queue"][0] == p["victims"][0], "Unexpected bulk eligibility")
        host = by_id[self.receiver]
        self.level, self.marks = host["level"], host["imprints"]
        marks = {m["id"]: m["level"] for m in self.marks}
        require(host.get("owner") in ("W09", "A09") and host["grade"] == "prism"
                and host["rank"] == host["awakened"] == 3 and number(self.level) and self.level > 0
                and len(marks) == len(self.marks) == 5 and all(number(v) and 1 <= v <= 5 for v in marks.values())
                and marks.get(p["signature"], 5) == 5 and p["marks"] == self.marks and p["level"] == self.level,
                "Bulk changes an imprint or recipient")
        grades = {"normal": 1, "advanced": 2, "rare": 3}
        seed = by_id[self.first]
        require(seed["grade"] == p["grade"] and p["grade"] in grades and seed["signature"] == p["signature"],
                "Ineligible bulk grade or signature")
        self.gain = reward(seed)["gain"]
        self.count = len(live)
        require(preview["count"] == self.count and preview["reason"] in ("train", "capacity")
                and preview["effect"] == "convert" and preview["marks"] == self.marks
                and preview["receiver"] == self.receiver and preview["victim"] == self.first
                and preview["signature"] == p["signature"] and p["gain"] == self.gain
                and preview["expected"] == self.level + self.gain, "Bulk preview mismatch")
        book = _book()
        self.rewards = {}
        self.order = []
        self.grades = {}
        family = {}
        for uid in p["victims"]:
            u = by_id[uid]
            grade = grades.get(u["grade"])
            require(grade and u["rank"] == u["level"] == 1 and not u["imprints"]
                    and family.setdefault(grade, u["symbol"]) == u["symbol"]
                    and marks.get(u["signature"], 5) == 5, "Incompatible bulk donor")
            form = book["families"].get(f"{u['symbol']}/{u['grade']}")
            require(form and book["forms"][form]["signature"] == u["signature"], "Unknown bulk donor family")
            self.grades[uid] = grade
            self.order.append(grade)
            self.rewards[uid] = reward(u)
        require(self.order == sorted(self.order) == [self.grades[i] for i in info["queue"]],
                "Unexpected bulk grade order")
        require(p["rewards"] == list(self.rewards.values()), "Unexpected bulk rewards")
        if host["owner"] == "W09":
            final = self.level + sum(r["gain"] for r in self.rewards.values())
            require(not (self.level < 235 <= final or self.level <= 680 < final),
                    "Bulk crosses a Phantom decision threshold")
        self.gold, self.essence = info["gold"], info["essence"]
        require(number(self.gold) and number(self.essence), "Unexpected starting wallet")
        self.taken = 0
        self.frame = -1

    def _check(self, row):
        require(row["count"] == self.count and row["level"] == self.level
                and row["gold"] == self.gold and row["essence"] == self.essence
                and identities(row["locked"]) == self.protected, "Bulk outcome mismatch")

    def step(self, row, frame):
        victim = row["victim"]
        require(frame > self.frame and number(victim) and victim in self.remaining
                and self.grades[victim] == self.order[self.taken]
                and (self.taken or victim == self.first), "Unexpected bulk removal")
        self.frame = frame
        self.remaining.remove(victim)
        self.count -= 1
        self.taken += 1
        self.level += self.rewards[victim]["gain"]
        self.gold += self.rewards[victim]["gold"]
        self.essence += self.rewards[victim]["essence"]
        self._check(row)

    def close(self, receipt):
        require(not self.remaining and receipt["taken"] == self.taken and receipt["id"] == self.receiver
                and receipt["marks"] == self.marks and identities(receipt["remaining"]) == self.survivors,
                "Incomplete bulk absorption or lost survivor")
        self._check(receipt)
        return self.taken


class Transfers:
    """Reconcile the paired previews, owned locks and delivered donors across waves."""

    def __init__(self, enabled):
        self.enabled = enabled
        self.owned = set()
        self.removed = set()
        self.preview = self.opened = None
        self.recovery = []
        self.skipped = Counter()
        self.singles, self.with_button = Counter(), Counter()
        self.total, self.wave = Counter(), Counter()

    def request(self, pending):
        name, info = pending["name"], pending["info"]
        if self.recovery:
            expected, value = self.recovery[0]
            require(name == expected and (info == value if name == "absorb_drag"
                    else all(info.get(k) == v for k, v in value.items())), "Unexpected receiver recovery step")
        else:
            require(name != "place" or info.get("role") != "separate", "Unrequested receiver placement")
        if self.preview:
            require(name in ("intake", "bulk_intake", "imprint_select"), "Outstanding absorption preview")
        if name == "absorb_lock":
            require((self.enabled or info["enabled"] is False) and info["id"] not in self.removed
                    and info["enabled"] is (info["id"] not in self.owned), "Unexpected lock ownership")
        elif name == "absorb_drag":
            require(info["victim"] not in self.owned, "Selected donor still locked")
            require(not {info["receiver"], info["victim"]}.intersection(self.removed), "Reused removed unit")
        elif name == "bulk_intake":
            require(self.enabled and self.preview and self.preview == info["preview"],
                    "Unrequested bulk absorption")
            proof = pending["hold"] = BulkIntake(info)
            require(not self.owned.intersection(proof.remaining), "Locked bulk donor")
            require(not self.removed.intersection(proof.remaining | proof.survivors), "Reused removed unit")

    def skip(self, row):
        reason = row["holdSkipped"]
        require(self.enabled and self.preview and self.preview["victim"] == row["victim"]
                and reason in ("eligibility", "button"), "Unexpected hold fallback")
        self.skipped[reason] += 1

    def accept(self, pending, receipt, at):
        name, info = pending["name"], pending["info"]
        if self.recovery:
            require(not receipt.get("returned"), "Repeated donor return")
            self.recovery.pop(0)
        if name == "absorb_lock":
            require(receipt.get("skipped", False) is pending.get("dismissed", False),
                    "Lock receipt differs from delivery")
            self.add("lock_s", at - pending["at"])
            if receipt.get("skipped"):
                self.skipped["lock"] += 1
            elif receipt["locked"]:
                self.owned.add(receipt["id"])
                self.add("locks", 1)
            else:
                self.owned.remove(receipt["id"])
                self.add("unlocks", 1)
        elif name == "absorb_drag":
            require(not self.preview, "Overlapping intake")
            require(receipt.get("returned", False) is pending.get("returned", False),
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
            self.preview, self.opened = info, pending["at"]
        elif name == "imprint_select":
            require(self.preview and self.preview["index"] == info["slot"], "No requested imprint replacement")
        elif name == "intake":
            require(self.preview == info, "Intake differs from preview")
            # A drawn button is not authorization to consume every eligible body.
            # Older journals lack this observation.
            if "singleReason" in receipt or "holdControl" in receipt:
                reason = receipt.get("singleReason")
                require(isinstance(reason, str) and reason and
                        (info["effect"] == "convert" or reason == info["effect"]), "Unexpected single reason")
                if "lockEstimate" in receipt:
                    estimate = receipt["lockEstimate"]
                    require(reason == "lock cost" and isinstance(estimate, dict)
                            and set(estimate) == {"donors", "locks", "releases"}
                            and all(number(n) for n in estimate.values())
                            and estimate["donors"] >= 4 and estimate["locks"] >= estimate["releases"]
                            and estimate["donors"] + estimate["locks"] < info["count"],
                            "Invalid absorption lock estimate")
                self.singles[reason] += 1
                if "holdControl" in receipt:
                    require(re.fullmatch(r"imprint_absorbAll_[1-7]", receipt["holdControl"]) and reason != "button",
                            "Invalid hold button observation")
                    self.with_button[reason] += 1
            self.add("individual", 1)
            self.add("individual_s", at - self.opened)
            self.removed.add(info["victim"])
            self.preview = self.opened = None
        elif name == "bulk_intake":
            taken = pending["hold"].close(receipt)
            self.add("groups", 1)
            self.add("grouped", taken)
            self.add("grouped_s", at - self.opened)
            self.removed.update(info["plan"]["victims"])
            self.preview = self.opened = None

    def add(self, key, value):
        self.total[key] += value
        self.wave[key] += value

    @staticmethod
    def metrics(values):
        out = {k: values[k] for k in ("individual", "groups", "grouped", "locks", "unlocks")}
        for key in ("individual_s", "grouped_s", "lock_s"):
            out[key] = round(values[key], 3)
        out["grouped_with_locks_s"] = round(values["grouped_s"] + values["lock_s"], 3)
        return out

    def close_wave(self):
        metrics = self.metrics(self.wave)
        self.wave.clear()
        return metrics

    def report(self, pending):
        values = self.metrics(self.total)
        require(len(self.removed) == values["grouped"] + values["individual"], "Duplicate donor receipt")
        values.update(mode="hold" if self.enabled else "individual", skipped=dict(self.skipped))
        if self.singles:
            require(sum(self.singles.values()) == values["individual"], "Incomplete individual decisions")
            values.update(individual_reasons=dict(self.singles), individual_with_hold_control=dict(self.with_button))
        if pending and "hold" in pending:
            proof = pending["hold"]
            values["unfinished"] = dict(observed=proof.taken, remaining=len(proof.remaining))
        return values
