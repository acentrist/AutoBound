"""Allocate spare receipts in order to at most six archers, keeping the original W reserves separate."""

from __future__ import annotations

from collections import Counter

from autobound.catalog.analyze import require
from autobound.mechanics import rules
from autobound.mechanics.journey import road


def allocate(run, catalog):
    """A fixed-stream material screen, without resampling draws, promotions or fights."""
    limits = catalog["constants"]["imprint"]["slots"]
    goals = catalog["constants"]["evolution"]["rankThresholds"]
    signatures = catalog["signature_queries"]
    require(
        limits["advanced"] == 2 and limits["rare"] == 3 and run["limit"] == 8, "Recheck roster capacity"
    )
    require(
        (
            signatures["W"]["advanced"],
            signatures["W"]["legendary"],
            signatures["A"]["advanced"],
            signatures["W"]["normal"],
        )
        == ("bash", "earthquake", "blind", "brace"),
        "Check control signatures",
    )
    protected = {r["reserve"] for r in run["rows"] if r.get("reserve")}
    team = []
    ledger = []
    charged = set()
    activated = False
    skipped = Counter()

    def record(u, a, event):
        uid = u["id"]
        require(uid not in protected and uid not in charged, "Double use or reserved body")
        charged.add(uid)
        ledger.append(
            {
                "wave": wave,
                "recipient": a["id"],
                "input": uid,
                "symbol": u["symbol"],
                "grade": u["grade"],
                "operation": event,
                **{k: a[k] for k in ("level", "bash", "earthquake", "blind")},
            }
        )

    for row in run["rows"]:
        wave = row["wave"]
        # Begin after a Prism W receipt, even if the later fighter is not yet promoted.
        for _, u in road.acquired(row):
            sym, grade = u["symbol"], u["grade"]
            if sym == "W" and grade == "prism":
                activated = True
            if u["id"] in protected:
                skipped[grade] += 1
                continue
            if not activated or u["level"] != 1 or u["imprints"]:
                continue
            if (
                sym == "A"
                and grade in ("advanced", "rare")
                and len(team) < 6
                and not any(t["id"] == "32" for t in u["traits"])
            ):
                a = {
                    "id": u["id"],
                    "wave": wave,
                    "grade": grade,
                    "level": 1,
                    "goal": goals[grade]["3"],
                    "bash": 0,
                    "earthquake": 0,
                    "blind": 0,
                    "ready": None,
                }
                team.append(a)
                record(u, a, "keep")
                continue
            # Never spend a donor before the recipient exists. Ignore any unspent material.
            effect = signatures[sym][grade]
            if effect == "earthquake":
                eligible = [a for a in team if a[effect] == 0]
            elif effect == "bash":
                eligible = [a for a in team if a[effect] < 5]
                if not eligible:
                    eligible = [a for a in team if a["level"] < a["goal"]]
            elif effect == "blind":
                eligible = [a for a in team if a["grade"] == "rare" and a[effect] < 5]
            elif effect == "brace":
                # Convert a different signature only if every slot is occupied.
                eligible = [
                    a
                    for a in team
                    if a["level"] < a["goal"]
                    and sum(bool(a[k]) for k in ("bash", "earthquake", "blind")) == limits[a["grade"]]
                ]
            else:
                continue
            if not eligible:
                continue
            a = min(eligible, key=lambda x: (x.get(effect, 0), x["wave"], x["id"]))
            convert = effect == "brace" or a[effect] == 5
            if not convert:
                a[effect] += 1
            lunchbox = next((int(t["value"]) for t in u["traits"] if t["id"] == "12"), 0)
            a["level"] += rules.absorb_gain(
                1, lunchbox=lunchbox, converted_grade=grade if convert else None
            )
            if not a["ready"] and a["level"] >= a["goal"] and a["bash"] == 5 and a["earthquake"]:
                a["ready"] = wave
            record(u, a, "convert" if convert else effect)
    ready = [a["ready"] for a in team if a["ready"]]
    require(not charged.intersection(protected) and len(charged) == len(ledger), "Invalid bridge ledger")
    result = {
        "reserved_excluded": dict(sorted(skipped.items())),
        "excluded_ids": sorted(protected),
        "ready_count": len(ready),
        "all_six_by": max(ready) if len(ready) == 6 else None,
        "paid_slots_with_carry_and_one_reserve": len(team) + 2,
        "input_count": len(charged),
        "cost": dict(sorted(Counter(f"{r['symbol']}_{r['grade']}" for r in ledger).items())),
        "recipients": team,
    }
    return result, ledger
