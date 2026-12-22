"""Recompute what actually entered battle from the observed roster and receipt."""
from __future__ import annotations

from autobound.core.records import require
from autobound.watch.input_checks import number


def inspect(info, receipt):
    wave = info["wave"]
    roster, ids = info["roster"], receipt["ids"]
    require(len(roster) == info["units"] and len({u["id"] for u in roster}) == len(roster),
            "Roster at admission changed")
    entered = []
    costs = followers = dual = phantom = seraph = overlord = 0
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
                if u["level"] > seraph:
                    seraph, overlord = u["level"], marks.get("overlord", 0)
            elif u["symbol"] == "A" and u["grade"] in ("advanced", "rare"):
                dual += int("blind" in marks and "earthquake" in marks)
        entered.append(u["id"])
    require(entered == ids and len(ids)-followers == receipt["fighters"], "Wrong admission identities")
    require(costs == info["paid"] <= 8, "Unexpected slot use")
    expected = dict(phantom=phantom, seraph=seraph, overlord=overlord, followers=followers, dual=dual, paid=costs)
    require(receipt["lineup"] == expected, "Wrong observed formation")
    return dict(wave=wave, gold=info["gold"], essence=info["essence"], **expected, fighters=receipt["fighters"])


def close(row, result, speeds, counts):
    """Only a sealed battle receives a row. Missing victory evidence stays unknown."""
    notice = result.get("notice")
    path = " > ".join("unknown" if value == "unknown" else f"{value}x" for value in speeds)
    return dict(**row, result="unknown" if not notice else "win" if notice["victory"] else "loss",
                hp=result["hp"], hp_drop=result["hpDrop"], shield=result["shield"],
                native_speeds=path or "unobserved", seconds=round(result["elapsed"], 3),
                spins=counts["spin"], stone_spins=counts["stone_spin"], nudges=counts["nudge"],
                intakes=counts["intake"], purchases=counts["shop_buy"], actions=sum(counts.values()))
