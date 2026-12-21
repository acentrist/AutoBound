"""Test faction marks, gear and overlapping debuffs against actual follower attacks."""

import argparse
from collections import defaultdict
from pathlib import Path

from autobound.core.records import digest, require, write, write_csv
from autobound.studies import private_study as study
from autobound.workspace import source_file

ARMS = {
    "reference": ("A03 A03", None, False),
    "grudge": ("A07 W07", "abyss", False),
    "finish1": ("D02 D02", "outlaw", False),
    "finish": ("D02 H02", "outlaw", False),
    "finish6": ("D02 H02 S02 W02 S06 A05", "outlaw", False),
    "speed_one": ("A02 A02", "tribe", False),
    "speed_two": ("A02 H04", "tribe", False),
    "heart_one": ("A06 A06", "engineer", True),
    "heart_two": ("A06 D04", "engineer", True),
    "marks_out": ("A04 D05", None, False),
    "marks": ("A04 D05", None, False),
    "marks_heart": ("A04 D05", None, True),
}
SOURCES = ("Strategy/00_setup.lua", "Effects/10_contact.lua", "Synergy/90_follow.lua")
OUTPUTS = ("synergy.json", "thresholds.csv", "follower_hits.csv", "multipliers.csv")


def config(files):
    require(
        files["study"] == "synergy"
        and files["build"] == "27477013"
        and not ({"spec", "clock"} & files.keys()),
        "Wrong contact settings",
    )
    for key in SOURCES:
        require(
            files[key] == digest(source_file(key)), "Changed faction experiment at " + key
        )
    require(
        not any(key.startswith(("Expedition/", "Tempo/", "Sprint/")) for key in files),
        "Mixed experiments",
    )
    return len(ARMS)


def validate(raw):
    require(set(raw) == set(ARMS), "Missing study arms")
    ref = raw["reference"]
    for key, (owners, group, heart) in ARMS.items():
        r = raw[key]
        require("error" not in r, key + " " + r.get("error", ""))
        require(
            r["wave"] == 1000
            and r["target"]["isBoss"]
            and r["seed"] == 2417
            and r["ticks"] == 1350
            and r["hits"]
            and r["id"] == key,
            "Incomplete W1000 contact " + key,
        )
        require(
            r["owners"] == ["W09", *owners.split()] and r.get("group") == group,
            "Team changed " + key,
        )
        require(
            (r["gear"] or []) == ([{"id": "48", "level": 1}] if heart else []),
            "Unexpected gear " + key,
        )
        if group:
            require(
                r["factions"][group] == len(set(owners.split())),
                "Unexpected faction count " + key,
            )
        require(r["target"] == ref["target"], "Changed gatekeeper " + key)
        before, after = r["before"], r["recruit"]
        require(
            not after.get("trait")
            and before["index"] == after["index"] == len(owners.split()) + 2
            and all(
                before[x] == after[x] == ref["recruit"][x]
                for x in ("base", "kind", "shadowTier", "gift")
            )
            and after["stats"] == ref["recruit"]["stats"],
            "Changed recruitment fixture " + key,
        )
        for field in ("kind", "dmg", "atkPeriod"):
            require(
                r["follower"][field] == ref["follower"][field],
                "Unmatched follower " + key + " " + field,
            )
        require(
            all(
                h["overtime"] == 1
                and h["n"] > 0
                and h.get("basicAttack")
                and 1 <= h["tick"] <= r["ticks"]
                and h["bullet"]
                == (h["effects"].get("deadlyBulletVulnerability", {}).get("dur", 0) > 0)
                and h["seal"] == (h["effects"].get("_condemningSealT", 0) > 0)
                for h in r["hits"]
            ),
            "Confounded hit " + key,
        )
        expected = [41, 40, 39, 100] + ([100] if key == "grudge" else [])
        require(
            [d["percentage"] for d in r["thresholds"]] == expected,
            "Changed threshold sweep",
        )
    require(len({d["n"] for d in ref["hits"]}) == 1, "Unstable reference damage")


def rows(raw):
    validate(raw)
    thresholds, hits, grouped = [], [], defaultdict(list)
    reference = raw["reference"]["hits"][0]["n"]
    for key in ARMS:
        r = raw[key]
        group = r.get("group")
        count = r["factions"].get(group) if group else None
        for d in r["thresholds"]:
            for role in ("paid", "follower", "unrelated"):
                x = d[role]
                thresholds.append(
                    {
                        "case": key,
                        "types": count,
                        "hp_pct": d["percentage"],
                        "seconds": d.get("remaining", 0),
                        "source": role,
                        "grudge": x["grudge"],
                        "finish_per_100": x["finish"],
                    }
                )
        for d in r["hits"]:
            active = (
                " ".join(x for x in ("low", "grudge", "bullet", "seal") if d[x])
                or "none"
            )
            hits.append(
                {
                    "case": key,
                    "types": count,
                    "tick": d["tick"],
                    "active": active,
                    "attack": r["follower"]["dmg"],
                    "damage": d["n"],
                    "faction_per_100": d["finish"],
                    "ratio": d["n"] / reference,
                }
            )
            grouped[key, active].append(d["n"])
    summary = []
    for (key, active), values in grouped.items():
        r = raw[key]
        summary.append(
            {
                "case": key,
                "active": active,
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "ratio": sum(values) / (reference * len(values)),
                "total_swings": len(r["hits"]),
                "total_damage": sum(h["n"] for h in r["hits"]),
                "window_ratio": sum(h["n"] for h in r["hits"])
                / sum(h["n"] for h in raw["reference"]["hits"]),
                "owner_speed": r["paid"].get("_factionAspdBonus", 0),
                "follower_speed": r["follower"].get("_factionAspdBonus", 0),
            }
        )
    return thresholds, hits, summary


def analyze(folder):
    files, info, raw = study.load_capture(folder, "synergy")
    info["conditions"] = config(files)
    tables = rows(raw)
    write(folder / OUTPUTS[0], raw)
    for name, table in zip(OUTPUTS[1:], tables, strict=True):
        write_csv(folder / name, table)
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    result = analyze(args.folder)
    print(result["conditions"], "W1000 follower cases")
    if args.archive:
        print(study.archive(args.folder, analyze, OUTPUTS))
