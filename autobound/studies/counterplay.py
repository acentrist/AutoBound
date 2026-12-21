"""One W1000 gatekeeper per intervention, with paid inputs sourced from W950."""

from __future__ import annotations

import argparse
import copy
import math
from pathlib import Path

from autobound.core.records import digest, load, require, write, write_csv
from autobound.policy.policy_replay import observations
from autobound.policy.roster_index import lua_value
from autobound.studies import private_study
from autobound.workspace import source_file

SOURCE = source_file("Counterplay/supply.json")
ARMS = ["keep", "repeat", "timeless", "block", "deadeye"]
WARM_ARMS = ARMS + ["heart"]
COLD_PROGRAM = "dd6e1a510263afefe2464681291afd38592ab54a4581bb21a6253d891d350c23"
OUTPUTS = ("study.json", "gate.csv")
STATS = ("hp", "maxhp", "dmg", "atkPeriod", "x", "y")
CONDITIONS = (
    "Counterplay/90_cases.lua",
    "Succession/10_fixture.lua",
    "Strategy/00_setup.lua",
    "Strategy/50_checkpoints.lua",
)


def supply(path):
    """Include measured paid inputs only. No W950 outcome, follower, or later observation."""
    for event in observations(path):
        if event["run"] != 3:
            continue
        r = event["value"]
        if event["kind"] == "begin":
            require(
                r["config"] == {"policy": "hammer", "label": 947, "waves": 1000}
                and r["map"] == 44,
                "Unexpected source",
            )
        if event["kind"] == "wave" and r["wave"] == 950:
            bodies = [u for u in r["field"] if not u.get("follower")]
            stats, positions = [], []
            for j, u in enumerate(bodies):
                f, p = r["fighters"][j], r["roles"][j]
                require(u["id"] == f["id"] == p["id"], "Wrong roster order")
                stats.append({k: f[k] for k in STATS})
                positions.append([p["x"], p["y"]])
            return {
                "build": "27477013",
                "map": 44,
                "label": 947,
                "source": 950,
                "measured": 1000,
                "arms": ARMS,
                "bodies": bodies,
                "positions": positions,
                "stats": stats,
                "gear": r["equipment"],
                "held": r["held"],
            }
    raise ValueError("Missing W950")


def verify_supply(data):
    require(
        data["build"] == "27477013"
        and data["map"] == 44
        and data["label"] == 947
        and data["source"] == 950
        and data["measured"] == 1000
        and data["arms"] == ARMS,
        "Different comparison design",
    )
    require(
        [u["owner"] for u in data["bodies"]]
        == ["A03", "W09", "A03", "A03", "A03", "A09", "A03", "A03"],
        "Roster drift",
    )
    require(
        len(data["stats"])
        == len(data["positions"])
        == len(data["held"])
        == len(data["gear"])
        == 8,
        "Incomplete supply",
    )
    require(
        data["bodies"][1]["imprints"][1] == {"id": "poison", "level": 3},
        "Missing poison slot",
    )
    require(data["bodies"][2]["id"] == 169, "Different second archer")
    require(
        all(
            o["level"] >= 2
            and o["rank"] == 3
            and len(o["traits"]) == 3
            and o["awakened"] == len(o["chosen"])
            for o in data["bodies"]
        ),
        "Invalid admission",
    )
    require(
        [u["id"] for u in data["bodies"]] == [47, 71, 169, 170, 188, 201, 242, 2096],
        "Wrong paid identities",
    )
    require(
        data["positions"] == [[s["x"], s["y"]] for s in data["stats"]],
        "Positions differ from W950 entry",
    )
    require(
        all(
            all(math.isfinite(s[k]) and s[k] > 0 for k in STATS)
            and s["hp"] == s["maxhp"]
            for s in data["stats"]
        ),
        "Invalid W950 baseline",
    )
    require(
        len(set(data["held"])) == len({i["id"] for i in data["gear"]}) == 8,
        "Duplicate core or gear",
    )
    for unit in data["bodies"]:
        marks = unit["imprints"]
        require(
            len(marks)
            == len({m["id"] for m in marks})
            == (2 if unit["grade"] == "advanced" else 5)
            and all(1 <= m["level"] <= 5 for m in marks),
            "Invalid paid hand",
        )


def config(files):
    require(
        files["study"] == "counterplay"
        and files["build"] == "27477013"
        and "spec" not in files
        and "clock" not in files,
        "Unknown fixed experiment",
    )
    cold = files["Counterplay/90_cases.lua"] == COLD_PROGRAM
    for k in (*CONDITIONS, "Counterplay/supply.json"):
        if cold and k == "Counterplay/90_cases.lua":
            continue
        require(files[k] == digest(source_file(k)), "Changed source " + k)
    verify_supply(load(SOURCE))
    return len(ARMS if cold else WARM_ARMS)


def expected(data, arm):
    require(arm in WARM_ARMS, "Unknown intervention")
    bodies = copy.deepcopy(data["bodies"])
    if arm in ["timeless", "block"]:
        bodies[1]["imprints"][1] = {"id": arm, "level": 5}
    if arm == "deadeye":
        bodies[2]["owner"] = "A04"
    return bodies


def loadout(data, arm):
    gear = copy.deepcopy(data["gear"])
    if arm == "heart":
        require(gear[6] == {"id": "11", "level": 2}, "Missing Healing Spring")
        gear[6] = {"id": "48", "level": 1}
    return gear


def deviations(stats, baseline):
    return [
        {"index": i + 1, "key": k, "target": x[k], "observed": y[k]}
        for i, (x, y) in enumerate(zip(baseline, stats, strict=True))
        for k in STATS
        if not math.isclose(x[k], y[k], rel_tol=1e-10, abs_tol=1e-6)
    ]


def admit(stats, base, arm, data):
    """Check the intervention against its expected scope at battle start."""
    require(
        len(stats) == 8
        and all(
            s["hp"] == s["maxhp"]
            and all(math.isfinite(s[k]) and s[k] > 0 for k in STATS)
            for s in stats
        ),
        "Invalid paid admission " + arm,
    )
    source = deviations(stats, data["stats"])
    require(not any(d["key"] in ("x", "y") for d in source), "Deployment drift " + arm)
    errors = deviations(stats, base)
    require(
        all(
            (arm == "deadeye" and d["index"] == 3)
            or (
                arm == "heart"
                and d["key"] in ("hp", "maxhp")
                and d["observed"] < d["target"]
            )
            for d in errors
        ),
        "Unplanned attribute change " + arm,
    )
    if arm == "deadeye":
        require(
            {"atkPeriod", "dmg"} <= {d["key"] for d in errors},
            "No change from switching class",
        )
    return source


def comparable(r, ref):
    q, old = r["gate"], ref["gate"]
    foe, before = q["foes"][0], old["foes"][0]
    return (
        all(
            foe.get(k) == before.get(k)
            for k in ("kind", "hp", "maxhp", "dmg", "elites", "x", "y")
        )
        and q["hosts"] == old["hosts"]
        and q["pre"]["followers"] == old["pre"]["followers"]
        and r["entrants"] == ref["entrants"]
        and all(
            q["friends"][str(i)][k] == old["friends"][str(i)][k]
            for i in range(9, 13)
            for k in (*STATS, "kind")
        )
    )


def analyze(folder):
    files, info, raw = private_study.load_capture(folder, "counterplay")
    count = config(files)
    data = load(SOURCE)
    warm = count == len(WARM_ARMS)
    if warm:
        require(
            raw["warm"]["setup"]["waveId"] == 999
            and raw["warm"]["setup"]["victory"]
            and len(raw["warm"]["entrants"]) == 4,
            "Missing first W999",
        )
        raw = raw["trials"]
    require([r["arm"] for r in raw] == (WARM_ARMS if warm else ARMS), "Arm order")
    results = []
    for r in raw:
        arm = r["arm"]
        require("error" not in r, f"{arm}: {r.get('error')}")
        q = r["gate"]
        ref = raw[0]
        require(
            r["paid"] == expected(data, arm)
            and q["gear"] == loadout(data, arm)
            and r["held"] == data["held"],
            "Invalid paid field " + arm,
        )
        require(
            r["setup"]["victory"]
            and r["setup"]["waveId"] == 999
            and q["prior"] == 999
            and q["w"] == 1000
            and not q["skipped"]
            and q["start"] == 7
            and q["owned"] == 8
            and q["can"],
            "Missing admission " + arm,
        )
        require(
            q["seed"] == 8101
            and 0 < q["t"] <= 54000
            and len(q["foes"]) == 1
            and q["foes"][0]["isBoss"],
            "Unexpected fight " + arm,
        )
        require(q.get("result") or q["t"] == 54000, "Lost settlement")
        require(len(q["pre"]["followers"]) == 4, "Need four entrants")
        foe = q["foes"][0]
        battle = q.get("result", {})
        team = q["onset"].get("team", {})
        followers = q["onset"].get("shadow", {})
        old = ref["gate"]
        stats = [q["friends"][str(i)] for i in range(1, 9)]
        base = [old["friends"][str(i)] for i in range(1, 9)]
        source = admit(stats, base, arm, data)
        matched = comparable(r, ref)
        if battle:
            require(battle["waveId"] == 1000, "Wrong settlement")
        require(
            q.get("stop", 0) <= q["t"] and r["preStop"] <= q["t"], "Invalid stop count"
        )
        require(
            r["attacks"]["stopped"]
            <= sum(r["attacks"].values())
            <= q["damageKind"].get("shadow", {}).get("n", 0),
            "Unattributed swings",
        )
        results.append(
            {
                "arm": arm,
                "matched_entrants": matched,
                "same_recruits": r["entrants"] == ref["entrants"],
                "same_as_repeat": comparable(r, raw[1]),
                "paid_max_hp": sum(u["maxhp"] for u in stats),
                "follower_max_hp": sum(
                    q["friends"][str(i)]["maxhp"] for i in range(9, 13)
                ),
                "follower_atk": sum(q["friends"][str(i)]["dmg"] for i in range(9, 13)),
                "win": battle.get("victory"),
                "hp": q["final"],
                "base_drops": len(q["breaches"]),
                "duration": battle.get("duration"),
                "first_lock": foe.get("firstAny"),
                "first_blind": foe.get("firstBlind"),
                "after_lock_gap": foe["exposed"],
                "stop_ticks": q.get("stop", 0),
                "stop_intervals": q.get("stops", 0),
                "first_stop": r.get("firstStop"),
                "first_swing": r.get("firstSwing"),
                "last_swing": r.get("lastSwing"),
                "casts": sum(q["casts"].values()),
                "first_team": team.get("first"),
                "team_hits": team.get("count", 0),
                "follower_hits": followers.get("count", 0),
                "deaths": battle.get("allyDeaths"),
                "follower_share": q["damageKind"].get("shadow", {}).get("clipped", 0)
                / foe["maxhp"],
                "time_stop_attacks": r["attacks"]["stopped"],
                "ordinary_attacks": r["attacks"]["moving"],
                "observed_stats_diff": len(source),
            }
        )
    study = {
        "build": info["build"],
        "wave": 1000,
        "supplied": True,
        "source": 950,
        "warmed": warm,
        "controls_repeat": dict(raw[0], arm="repeat") == raw[1],
        "from_source": deviations(
            [raw[0]["gate"]["friends"][str(i)] for i in range(1, 9)], data["stats"]
        ),
        "results": results,
    }
    write(folder / "study.json", study)
    write_csv(folder / "gate.csv", results)
    info["study_data"] = study
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--lua", action="store_true")
    mode.add_argument("--archive", action="store_true")
    args = p.parse_args()
    if args.lua:
        src = load(SOURCE)
        verify_supply(src)
        with args.folder.open("x", encoding="utf-8", newline="\n") as f:
            f.write("Expedition.sample=" + lua_value(src) + "\n")
    elif args.archive:
        print(private_study.archive(args.folder, analyze, OUTPUTS))
    else:
        print(analyze(args.folder)["study_data"])


if __name__ == "__main__":
    main()
