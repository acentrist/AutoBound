"""Recompute what actually entered battle from the observed roster and receipt."""
from __future__ import annotations

import math
from functools import cache

from autobound.core.records import require
from autobound.policy import roster_index
from autobound.policy.stage1 import FIELD
from autobound.watch.input_checks import number
from autobound.watch.profile import PAID_SLOTS


@cache
def _field_guide():
    return roster_index.load_field_guide()


def unit_details(unit):
    """Use the admitted form and ordered marks. The signature is a separate donor property."""
    row = dict(character=unit.get("kind", ""), level="", rank="", awakenings="", slots="", imprints="")
    if unit.get("follower") or "rank" not in unit:
        return row
    book, labels = _field_guide()
    rank = unit["rank"]
    family = f"{unit['symbol']}/{unit['grade']}"
    key = (book["families"].get(family) if rank == 1 else unit.get("form") if rank == 2
           else book["owners"].get(unit.get("owner")))
    form = book["forms"].get(key)
    require(form and form["family"] == family and form["rank"] == rank, "Invalid unit form at entry")
    marks = unit["imprints"]
    require(len(marks) <= form["slots"] and all(m["id"] in labels for m in marks),
            "Unrecognized or excess imprint at entry")
    summary = " | ".join(f"{labels[m['id']]} Lv{m['level']}" for m in marks)
    row.update(character=form["name"], level=unit["level"], rank=rank, awakenings=unit.get("awakened", ""),
               slots=form["slots"], imprints=summary)
    return row


def positions(info, receipt):
    """Report each admitted unit's planned, settled and first combat positions."""
    if "positions" not in info and "atEntry" not in receipt:
        return []  # Early journals only recorded units that needed a move.
    plan = info.get("positions", [])
    actors = receipt.get("atEntry", [])
    require([p["id"] for p in plan] == [u["id"] for u in info["roster"]], "Wrong planned positions")
    require([p["id"] for p in actors] == receipt["ids"], "Wrong entry positions")
    indexed = {p["id"]: (u, p) for u, p in zip(info["roster"], plan)}
    rows = []
    for actual in actors:
        u, p = indexed[actual["id"]]
        coords = [p.get("x"), p.get("y"), p.get("placedX"), p.get("placedY"),
                  actual.get("x"), actual.get("y")]
        require(all(type(v) in (int, float) and math.isfinite(v) for v in coords), "Missing unit position")
        x, y, px, py, ax, ay = coords
        require(FIELD.contains(x, y), "Invalid formation target")
        rows.append(dict(wave=info["wave"], unit_id=p["id"], role=p["role"],
                         symbol=u.get("symbol", u.get("kind")), grade=u.get("grade", u.get("tier")),
                         owner=u.get("owner", ""), **unit_details(u), target_x=x, target_y=y, placed_x=px, placed_y=py,
                         entry_x=ax, entry_y=ay, displacement=round(math.hypot(px-x, py-y), 3),
                         entry_shift=round(math.hypot(ax-px, ay-py), 3)))
    return rows


def inspect(info, receipt):
    wave = info["wave"]
    roster, ids = info["roster"], receipt["ids"]
    require(len(roster) == info["units"] and len({u["id"] for u in roster}) == len(roster),
            "Roster at admission changed")
    entered = []
    costs = followers = dual = phantom = seraph = overlord = 0
    leader = None
    controls = set()
    for u in roster:
        if u.get("follower"):
            if u.get("boss") and u.get("leaves") == wave:
                require(wave % 10 == 0 and u["tier"] == "boss", "Unexpected follower expiry")
                continue
            followers += 1
        else:
            traits = {item["id"] for item in u["traits"]}
            costs += 0 if "14" in traits else 2 if "32" in traits else 1
            marks = {m["id"]: m["level"] for m in u["imprints"]}
            require(len(marks) == len(u["imprints"]) and all(number(v) and 1 <= v <= 5 for v in marks.values()),
                    "Invalid admission marks")
            require(number(u["level"]) and u["level"] > 0, "Invalid admission level")
            if u.get("owner") == "W09":
                phantom = max(phantom, u["level"])
            elif u.get("owner") == "A09":
                rank = marks.get("overlord", 0)
                if (rank, u["level"]) > (overlord, seraph):
                    leader, seraph, overlord = u["id"], u["level"], rank
            if (u.get("symbol") == "A" and u["grade"] in ("advanced", "rare", "prism")
                    and "blind" in marks and "earthquake" in marks):
                controls.add(u["id"])
        entered.append(u["id"])
    dual = len(controls - {leader})
    require(entered == ids and len(ids)-followers == receipt["fighters"], "Wrong admission identities")
    require(costs == info["paid"] <= PAID_SLOTS, "Unexpected slot use")
    expected = dict(phantom=phantom, seraph=seraph, overlord=overlord, followers=followers, dual=dual, paid=costs)
    require(receipt["lineup"] == expected, "Wrong observed formation")
    return dict(wave=wave, gold=info["gold"], essence=info["essence"], **expected, fighters=receipt["fighters"])


def encounter(wave):
    if wave >= 100 and wave % 50 == 0:
        return "gatekeeper"
    if wave % 10 == 0:
        return "boss"
    return "judgement" if wave % 10 == 5 else "ordinary"


def close(row, result, speeds, counts, interval, *, grouped=0):
    """Only a sealed battle receives a row. Missing victory evidence stays unknown."""
    notice = result.get("notice")
    path = " > ".join("unknown" if value == "unknown" else f"{value}x" for value in speeds)
    return dict(**row, encounter=encounter(row["wave"]),
                result="unknown" if not notice else "win" if notice["victory"] else "loss",
                hp=result["hp"], hp_drop=result["hpDrop"], shield=result["shield"],
                native_speeds=path or "unobserved", seconds=round(result["elapsed"], 3),
                spins=counts["spin"], stone_spins=counts["stone_spin"], nudges=counts["nudge"],
                intakes=counts["intake"]+grouped, purchases=counts["shop_buy"], actions=sum(counts.values()),
                preparation_seconds=round(interval-result["elapsed"], 3), total_seconds=round(interval, 3),
                lost_fighters=result["lost"], game_seconds=notice.get("duration", "") if notice else "")
