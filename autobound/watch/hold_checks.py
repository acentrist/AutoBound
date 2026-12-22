"""Replay one native hold using the recorded field and the measured transfer rules."""
from __future__ import annotations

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
