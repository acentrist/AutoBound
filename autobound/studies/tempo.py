"""Measure battle speed on a supplied Stage 1 fixture, never as a continuous clear."""

from __future__ import annotations

import argparse
import csv
import math
import re
from pathlib import Path

from autobound.campaign.expedition import arr
from autobound.core.records import require, write
from autobound.studies import private_study as study

OUTPUTS = ("timing.csv", "timing.json")
SUPPLY = {
    "A/advanced": 42,
    "A/prism": 1,
    "D/normal": 5,
    "D/prism": 3,
    "D/rare": 5,
    "H/normal": 33,
    "M/normal": 4,
    "W/legendary": 7,
    "W/prism": 1,
}


def parse_speed(spec):
    match = re.fullmatch(
        r"(get|step|native|profile|jit):([1-9][0-9]{0,2}(?:\.[0-9]{1,6})?)", spec
    )
    require(match is not None, "Unknown intervention " + spec)
    mode, rate = match[1], float(match[2])
    require(
        1 <= rate <= 100 and (mode not in ("profile", "jit") or rate == 1),
        "Invalid speed " + spec,
    )
    require(mode != "native" or rate in (1, 2, 3), "Button level must be 1, 2 or 3")
    return mode, rate


def schedule(files):
    require(
        files["study"] == "tempo", "Clock overrides require the isolated tempo suite"
    )
    require(
        type(files["wave"]) is int and 1 <= files["wave"] <= 1000,
        "Invalid fixture wave",
    )
    require(1 <= files["battle_limit"] <= 1_000_000, "Invalid tick limit")
    result = [parse_speed(spec) for spec in files["spec"].split(",")]
    require(result[:2] == [("get", 1), ("get", 1)], "Start with two get:1 controls")
    if any(mode == "jit" for mode, _ in result):
        require(
            result[:3] == [("get", 1)] * 3, "JIT comparison needs two warm controls"
        )
    return result


def initial(r):
    q = r["battle"]
    allies = {
        k: {name: value for name, value in fighter.items() if name != "final"}
        for k, fighter in q["friends"].items()
    }
    return (r["start"], q["pre"], q["field"], q["source"], q["hosts"], allies)


def enemy_stats(q):
    fields = ("kind", "isBoss", "maxhp", "dmg", "_baseDmg", "_baseMaxHP", "elites")
    return [tuple(e.get(k) for k in fields) for e in arr(q["foes"])]


def events_match(r, baseline):
    def checkpoints(item):
        return [{k: v for k, v in p.items() if k != "memoryKB"} for p in item["points"]]

    return (
        initial(r) == initial(baseline)
        and r["battle"] == baseline["battle"]
        and checkpoints(r) == checkpoints(baseline)
    )


def validate(row, case, wave, limit):
    q, setup = row["battle"], row["start"]
    require((row["mode"], row["rate"]) == case, "Tempo schedule mismatch")
    require(
        q["w"] == wave and q["skipped"] and not q["prior"], "Wrong encounter origin"
    )
    require(
        q["seed"] == setup["seed"] == 217 and setup["map"] == 42,
        "Wrong encounter input",
    )
    require(
        q["can"] and q["owned"] == q["capacity"] == 8 and q["start"] == 7,
        "Admission drift",
    )
    require(
        [x["owner"] for x in setup["roster"]] == ["A09"] + ["A03"] * 7,
        "Supplied lineup drift",
    )
    require(
        setup["supply"] == SUPPLY and setup["held"] == ["10"],
        "Supplied materials changed",
    )
    for i, u in enumerate(setup["roster"]):
        expected = (
            {"blind": 5, "earthquake": 1}
            if i
            else {
                "overlord": 3,
                "majesty": 1,
                "transfer": 4,
                "execute": 5,
                "relentless": 5,
            }
        )
        require(
            u["rank"] == 3
            and u["level"] == (15 if i else 29)
            and len(u["imprints"]) == len(expected)
            and {x["id"]: x["level"] for x in u["imprints"]} == expected,
            "Different clock fixture",
        )
    require(len(setup["gear"]) == 8 and q["gear"] == setup["gear"], "Equipment changed")
    require(not arr(q["pre"]["followers"]), "Unexpected prior followers")
    require(
        row["ticks"] == q["t"] and 0 < q["t"] <= limit and row["wall"] > 0,
        "Invalid timing",
    )
    require(
        all(type(row[k]) is int and row[k] >= 0 for k in ("reads", "privateReads")),
        "Invalid read count",
    )
    require(all(0 < p["tick"] <= q["t"] for p in row["points"]), "Bad checkpoint")
    if "result" in q:
        require(
            q["result"]["waveId"] == wave and q["result"]["duration"] > 0,
            "Bad settlement",
        )
    else:
        require(
            q["t"] == limit or q.get("over") or q["mode"] != "battle",
            "Unexplained cutoff",
        )
    if row["mode"] == "profile":
        p = row["profile"]
        require(
            p["count"] == sum(p["states"].values()), "Profiler sample count mismatch"
        )
    compiler_check(row)


def compiler_check(row):
    if row["mode"] != "jit":
        require("compiler" not in row, "Unplanned compiler switch")
        return
    state = row["compiler"]
    require(
        row["rate"] == 1
        and state["during"] is True
        and state["after"] is state["before"],
        "Compiler state did not match the experiment",
    )


def describe(i, r, baseline):
    q = r["battle"]
    outcome = q.get("result", {})
    elapsed = outcome.get("duration", q.get("elapsed", 0))
    require(math.isfinite(elapsed) and elapsed >= 0, "Invalid encounter time")
    wall = r["wall"]
    ref = baseline["battle"]
    comparable = initial(r) == initial(baseline)
    victory = outcome.get("victory")
    ref_win = ref.get("result", {}).get("victory")
    same_result = (
        comparable
        and victory is not None
        and victory == ref_win
        and q["final"] == ref["final"]
        and q["breaches"] == ref["breaches"]
        and enemy_stats(q) == enemy_stats(ref)
    )
    enemies = arr(q["foes"])
    return {
        "index": i,
        "mode": r["mode"],
        "rate": r["rate"],
        "wave": q["w"],
        "same_input": comparable,
        "same_foes": enemy_stats(q) == enemy_stats(ref),
        "same_result": same_result,
        "identical_observations": events_match(r, baseline),
        "victory": victory,
        "hp": q["final"],
        "breaches": len(q["breaches"]),
        "deaths": outcome.get("allyDeaths"),
        "followers": len(q["post"]["followers"]),
        "hurt": q["hits"],
        "first_foe_tick": min((e["start"] for e in enemies), default=None),
        "first_lock_tick": min(
            (e["firstAny"] for e in enemies if "firstAny" in e), default=None
        ),
        "gap_enemy_ticks": sum(e["exposed"] for e in enemies),
        "checks": q["checks"],
        "misses": q["miss"],
        "draws": q["randomCalls"],
        "reads": r["reads"] + r["privateReads"],
        "selected_level": r["speed"]["selected"],
        "level_matched": r["speed"]["selected"]
        == (r["rate"] if r["mode"] == "native" else 1),
        "speed_field": r["speed"]["selection"],
        "steps_calls": r["speed"]["steps"],
        "inner_updates": r["speed"]["inner"],
        "multiplier_calls": r["speed"]["multiplier"],
        "ticks": q["t"],
        "battle_s": elapsed,
        "wall_s": wall,
        "ticks_s": q["t"] / wall,
        "effective_dt": elapsed / q["t"],
        "clock_x": elapsed / wall,
        "same_result_wall_gain": baseline["wall"] / wall if same_result else None,
    }


def analyze(folder):
    files, info, data = study.load_capture(folder, "tempo")
    cases = schedule(files)
    rows = data["runs"]
    require(len(rows) == len(cases), "Incomplete timing comparison")
    summaries = []
    for i, (r, case) in enumerate(zip(rows, cases), 1):
        validate(r, case, files["wave"], files["battle_limit"])
        summaries.append(describe(i, r, rows[0]))
    # The first private battle can initialize shared caches. Keep the cold
    # reference and report the next reference separately in compiler studies.
    if any(x["mode"] == "jit" for x in rows):
        for summary, r in zip(summaries, rows, strict=True):
            summary["warm_match"] = events_match(r, rows[1])
            summary["compiler"] = r.get("compiler", {}).get("during", data["jit"][0])
        info["warm_controls_match"] = events_match(rows[1], rows[2])
    info.update(
        wave=files["wave"],
        supplied=True,
        jit=data["jit"],
        speed_api=data["speedAPI"],
        controls_match=summaries[1]["identical_observations"],
        trials=summaries,
        samples=[r["profile"] for r in rows if "profile" in r],
    )
    with (folder / "timing.csv").open("w", encoding="utf-8", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(summaries[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(summaries)
    write(folder / "timing.json", info)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--archive", action="store_true")
    action.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.archive:
        print(study.archive(args.folder, analyze, OUTPUTS))
        return
    info = (
        study.replay(args.folder, analyze, OUTPUTS)
        if args.replay
        else analyze(args.folder)
    )
    print(
        f"Supplied encounter W{info['wave']}. Matched controls {info['controls_match']}. JIT {info['jit'][0]}"
    )
    for r in info["trials"]:
        print(
            "{mode}:{rate:g}  {reads} reads  {ticks} ticks  {battle_s:.2f} battle s  {wall_s:.3f} wall s"
            "  {clock_x:.2f}x  won={victory}  same input={same_input}  match={identical_observations}".format(
                **r
            )
        )


if __name__ == "__main__":
    main()
