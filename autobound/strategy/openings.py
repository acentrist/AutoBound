"""Evaluate the short, matched Stage 1 opening interventions."""

import csv
from collections import Counter
from statistics import median

from autobound.catalog.analyze import require
from autobound.strategy import balance

ARMS = {
    "both": set(),
    "stop": {"earthquake"},
    "quake": {"timeless"},
    "neither": {"timeless", "earthquake"},
}
LABELS = (217, 223, 227, 229, 233, 239, 241, 251)
DERIVED = {"openings", "contrasts", "training", "audit"}


def check_line(panel):
    arm = panel["arm"]
    expected = []
    require(len(panel["line"]) == len(panel["units"]) == 8, "Incomplete opening roster")
    for index, (before, after) in enumerate(zip(panel["units"], panel["line"]), 1):
        final = before["final"]
        kept = []
        for effect in final["imprints"]:
            if effect["id"] in ARMS[arm]:
                expected.append((index, effect["id"], effect["level"]))
            else:
                kept.append(effect)
        require(dict(final, imprints=kept) == after, "Control changed another attribute")
    actual = [(e["index"], e["id"], e["level"]) for e in balance.array(panel["removed"])]
    require(sorted(actual) == sorted(expected), "Removal receipt mismatch")


def encounter(b):
    return [
        {
            "kind": q["kind"],
            "hp": q["maxhp"],
            "attack": q["dmg"],
            "elites": q["elites"],
            "tick": q["start"],
            "x": q["x"],
            "y": q["y"],
        }
        for q in b["foes"]
    ]


def placement(b):
    return {k: {x: v for x, v in value.items() if x != "final"} for k, value in b["friends"].items()}


def read_row(key, q):
    label, arm = key.split("/")
    w = q["battle"]
    require(
        q["arm"] == arm and q["map"] == 42 and q["seed"] == 217 and w["seed"] == int(label),
        "Mismatched opening labels",
    )
    require(
        w["w"] == 581
        and w["prior"] == 0
        and w["skipped"]
        and w["can"]
        and w["manual"]
        and w["preparation"]["finished"] == 580
        and w["gear"] == q["gear"]
        and w["owned"] == q["paid"] <= w["capacity"]
        and not w["pre"]["followers"]
        and w["start"] == 7
        and 0 < w["t"] <= 1800,
        "Opening setup mismatch",
    )
    check_line(q)
    result = w.get("result")
    if result:
        require(result["waveId"] == 581, "Wrong opening result")
        outcome = "won" if result["victory"] and not w["over"] else "lost"
    elif w["over"] or w["final"] <= 0:
        outcome = "lost"
    else:
        require(w["mode"] == "battle" and w["t"] == 1800, "Short or interrupted opening")
        outcome = "censored"
    foes = balance.array(w["foes"])
    require(
        foes
        and sum(e["actions"] for e in foes) == w["checks"]
        and sum(e["miss"] for e in foes) == w["miss"] <= w["checks"],
        "Incomplete enemy data",
    )
    require(sum(v["count"] for v in w["onset"].values()) == w["hits"], "Missing hurt callback")
    team = w["onset"].get("team", {})
    falls = sum(v["final"].get("_battleDeaths", 0) for v in w["friends"].values() if "rosterIndex" in v)
    charge = [e for e in foes if e["kind"] == "Charge Orc"]
    return {
        "label": int(label),
        "arm": arm,
        "ticks": w["t"],
        "seconds": (result or {}).get("duration", w["elapsed"]),
        "outcome": outcome,
        "hp": w["final"],
        "team_hits": team.get("count", 0),
        "falls": falls,
        "first_team_hit": team.get("first"),
        "stop_ticks": w.get("stop", 0),
        "enemies": len(foes),
        "observed_enemy_ticks": sum(e["endTick"] - e["start"] + 1 for e in foes),
        "controlled": sum(e["locked"] for e in foes),
        "unreached": sum("firstAny" not in e for e in foes),
        "exposure": sum(e["exposed"] for e in foes),
        "ever_blind": sum("firstBlind" in e for e in foes),
        "ever_stunned": sum("firstStun" in e for e in foes),
        "charge": len(charge),
        "charge_blind": sum("firstBlind" in e for e in charge),
        "charge_exposure": sum(e["exposed"] for e in charge),
        "draws": w["randomCalls"],
    }


def summarize(rows):
    return {
        "observations": len(rows),
        "outcomes": dict(Counter(row["outcome"] for row in rows)),
        "base_held": sum(row["hp"] == 7 for row in rows),
        "clean": sum(row["team_hits"] == 0 for row in rows),
        "total_hurts": sum(row["team_hits"] for row in rows),
        "total_falls": sum(row["falls"] for row in rows),
        "unreached": sum(row["unreached"] for row in rows),
        "exposure": sum(row["exposure"] for row in rows),
        "observed_enemy_ticks": sum(row["observed_enemy_ticks"] for row in rows),
        "median_ticks": median(row["ticks"] for row in rows),
        "no_gap": sum(row["exposure"] == 0 and row["unreached"] == 0 for row in rows),
        "charge": sum(row["charge"] for row in rows),
        "charge_blind": sum(row["charge_blind"] for row in rows),
        "charge_exposure": sum(row["charge_exposure"] for row in rows),
    }


def normalized(panel, catalog):
    require(set(panel) == {f"{i}/{arm}" for i in LABELS for arm in ARMS}, "Incomplete opening panel")
    first = panel[f"{LABELS[0]}/both"]
    training = balance.cost(first, catalog)
    rows = []
    for label in LABELS:
        base = panel[f"{label}/both"]["battle"]
        for arm in ARMS:
            key = f"{label}/{arm}"
            q = panel[key]
            b = q["battle"]
            require(
                q["units"] == first["units"] and balance.cost(q, catalog) == training, "Training differs"
            )
            require(
                placement(b) == placement(base) and b["field"] == base["field"],
                "Different opening placements",
            )
            require(
                b["source"] == base["source"]
                and b["hosts"] == base["hosts"]
                and encounter(b) == encounter(base),
                "Opening enemies differ",
            )
            rows.append(read_row(key, q))
    comparisons = {arm: summarize([r for r in rows if r["arm"] == arm]) for arm in ARMS}
    d = catalog["imprints"]["earthquake"]["levels"]
    facts = [p["stats"] for p in d]
    comparisons["earthquake"] = facts
    checks = {
        "Constant Earthquake stun and chance": all(
            q["chance"] == 0.12 and q["stunDur"] == 0.8 for q in facts
        ),
        "Earthquake cooldown": [x["icd"] for x in facts] == [7, 7, 6.5, 6.5, 6],
        "Time stop appears only in its arms": all(
            (r["stop_ticks"] > 0) == (r["arm"] in ("stop", "both")) for r in rows
        ),
        "Reference recipe": training["grants"] == 146 and training["prisms"] == 28,
    }
    changes = [k for k, ok in checks.items() if not ok]
    return {
        "training": training,
        "openings": rows,
        "contrasts": comparisons,
        "audit": {
            "checks": len(checks),
            "changed": len(changes),
            "review": changes,
            "matched_labels": list(LABELS),
            "matched_arm_count": len(rows),
        },
    }


def table(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def guide(meta, data):
    lines = [
        f"# W581 opener · Steam build {meta['steam_build']}",
        "",
        (
            "Private Stage 1, map 42, full research, no followers. Train on stream 217. "
            "Remove the specified imprints after promotion, without reallocating their cost. "
            "Blind, Bash, gear and the remaining signatures stay in place. "
            "The eight labels use matching rosters, placement and observed enemy arrivals within each comparison. "
            "The public draw sequence may diverge once a treatment changes actions."
        ),
        "",
        (
            "Stop at the first result or update 1,800. Censored means still fighting, with no conclusion about victory. "
            "A fall can be followed by a revival. Exposure counts enemy updates without Blind, stun or time stop "
            "after the first such effect on that enemy. Enemies never reached are counted separately. "
            "Totals over different observation times are descriptive."
        ),
        "",
        "| Active signatures under test | Still fighting | Lost | Won | Full base HP | No roster hit | Roster hits | Falls | Never controlled | Exposed enemy updates |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm, title in zip(ARMS, ("Both", "Timeless only", "Earthquake only", "Neither")):
        r = data["contrasts"][arm]
        result = r["outcomes"]
        lines.append(
            f"| {title} | {result.get('censored', 0)} | {result.get('lost', 0)} | {result.get('won', 0)} | "
            f"{r['base_held']} | {r['clean']} | {r['total_hurts']} | {r['total_falls']} | {r['unreached']} | {r['exposure']} |"
        )
    lines.extend(
        [
            "",
            (
                "See openings.csv for individual observations, contrasts.json for Charge Orc coverage and "
                "Earthquake statistics, training.json for the unmasked roster and audit.json for changed assumptions. "
                "Raw measurements are in raw/results.jsonl.gz."
            ),
            "",
        ]
    )
    return "\n".join(lines)
