"""Isolated Stage 1 status, pulse and follower measurements using native callbacks."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import private_study
from campaign_report import write_csv
from expedition import HERE, digest, require
from expedition_store import write

SOURCES = ("Effects/10_contact.lua", "Effects/20_followers.lua", "Effects/90_study.lua")
OUTPUTS = ("effects.json", "contacts.csv", "hits.csv", "relay.csv")
ACTORS = [
    "W06",
    "S02",
    "S07",
    "A04",
    "A03",
    "D05",
    "D06",
    "D07",
    "M03",
    "H09",
    "J01",
    "A05",
]
IMPRINTS = ["poison", "ruin", "shrink", "chill", "fear", "bash", "blind", "earthquake"]
VARIED = ["W06", "S02", "S07", "ruin", "poison"]
CONTACTS = {
    f"{w}/{key}{arm}"
    for w in (1, 1000)
    for key in ACTORS + IMPRINTS
    for arm in (("", "/hp", "/atk") if key in VARIED else ("",))
}
FOLLOWERS = {
    f"{owner}/{arm}" for owner in ("A03", "A04", "D05", "D06") for arm in ("in", "out")
} | {"gear/none", "gear/44", "gear/48", "gear/53"}
RELAY = {"101", "151", "301", "1001"}
DESIGN = {"contacts": CONTACTS, "followers": FOLLOWERS, "relay": RELAY}


def config(files):
    require(
        files["study"] == "effects" and "spec" not in files and "clock" not in files,
        "Unexpected effect schedule",
    )
    require(
        not any(k.startswith(("Expedition/", "Tempo/", "Sprint/")) for k in files),
        "The contact study cannot enter a campaign",
    )
    for key in ("Strategy/00_setup.lua", *SOURCES):
        require(files[key] == digest(HERE / key), "Changed effect fixture " + key)
    return sum(map(len, DESIGN.values()))


def validate(raw):
    require(set(raw) == set(DESIGN), "Wrong set of studies")
    for topic, keys in DESIGN.items():
        require(set(raw[topic]) == keys, "Missing conditions for " + topic)
        for key, r in raw[topic].items():
            require("error" not in r, f"{topic} {key} {r.get('error')}")
            require(r["ticks"] > 0, "No simulation " + key)
            if topic != "followers":
                require(str(r["wave"]) == key.split("/")[0], "Wrong wave")
                scale = 1.036 ** -max(0, r["wave"] - 150)
                require(
                    math.isclose(r["scale"], scale, rel_tol=1e-10, abs_tol=0),
                    "Poison factor changed",
                )
    for key, r in raw["contacts"].items():
        wave, tag, *suffix = key.split("/")
        require(r["boss"] == (wave == "1000"), "Wrong enemy class " + key)
        require((r.get("mark") or r["owner"]) == tag, "Wrong owner or imprint " + key)
        require(r["cap"] == (1e10 if suffix == ["hp"] else 1e8), "Wrong health " + key)
        require(
            r["atk"] == (2000 if suffix == ["atk"] else 1000), "Wrong attack " + key
        )
    for key, r in raw["followers"].items():
        if key.startswith("gear/"):
            gear = key.split("/")[1]
            require(
                r["owner"] == "A03" and r["mode"] == "in" and r["item"] == gear,
                "Wrong item test",
            )
            expected = (
                []
                if gear == "none"
                else [{"id": gear, "level": {"44": 1, "48": 2, "53": 2}[gear]}]
            )
            require((r["gear"] or []) == expected, "Unconfirmed item " + key)
            ref = raw["followers"]["gear/none"]
        else:
            require(
                key == r["owner"] + "/" + r["mode"] and not r["gear"],
                "Follower arm changed",
            )
            ref = raw["followers"][r["owner"] + "/out"]
        require(
            r["target"]["isBoss"] and r["wave"] == 1000 and r["hits"],
            "Missed follower swings",
        )
        require(all(h["mult"] == 1 for h in r["hits"]), "Unexpected overtime")
        for field in ("kind", "attack", "period", "target", "seal", "bonus"):
            require(r.get(field) == ref.get(field), "Unmatched follower " + field)
        require(
            bool(r.get("seal")) == (r["owner"] in ("D05", "D06")),
            "Unexpected Seal Assault",
        )
    for key, r in raw["relay"].items():
        require(
            r["fraction"] == 0.02 and r["ratio"] == 1, "Wrong transfer level " + key
        )


def contact_rows(raw):
    for key, r in sorted(raw["contacts"].items()):
        amounts = Counter(x["n"] for x in r["inputs"])
        yield {
            "case": key,
            "wave": r["wave"],
            "boss": r["boss"],
            "kind": r["kind"],
            "owner": r["owner"],
            "imprint": r.get("mark"),
            "attack": r["atk"],
            "max_hp": r["cap"],
            "updates": r["ticks"],
            "enemy_casts": len(r["casts"]),
            "hurts": len(r["hurts"]),
            "skill_starts": len(r["starts"]),
            "input_counts": json.dumps(amounts, sort_keys=True),
            "applied": " ".join(sorted(r["states"])),
            "loss": r["cap"] - r["final"],
        }


def hit_rows(raw):
    for key, r in sorted(raw["followers"].items()):
        for h in r["hits"]:
            yield {
                "case": key,
                "recruit": r["kind"],
                "tick": h["tick"],
                "attack": h["attack"],
                "resolved": h["n"],
                "basic": bool(h.get("basicAttack")),
                "active": " ".join(sorted(h["active"])),
            }


def relay_rows(raw):
    for key in sorted(RELAY, key=int):
        r = raw["relay"][key]
        doses = [t["damage"] for t in r["schedule"]]
        yield {
            "wave": r["wave"],
            "donor": r["kind"],
            "recipient": r["recipient"],
            "donor_hp": r["cap"],
            "poison_factor": r["scale"],
            "unscaled": r["fraction"] * r["cap"],
            "expected_scaled": r["fraction"] * r["cap"] * r["scale"],
            "scheduled": len(doses),
            "first": doses[0] if doses else None,
            "inputs": len(r["hits"]),
            "first_input": r["hits"][0]["n"] if r["hits"] else None,
        }


def analyze(folder):
    files, info, raw = private_study.load_capture(folder, "effects")
    info["conditions"] = config(files)
    validate(raw)
    write(folder / OUTPUTS[0], raw)
    for name, fn in zip(OUTPUTS[1:], (contact_rows, hit_rows, relay_rows), strict=True):
        write_csv(folder / name, list(fn(raw)))
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--archive", action="store_true")
    args = p.parse_args()
    info = analyze(args.source)
    print(f"{info['conditions']} supplied effect contacts, build {info['build']}.")
    if args.archive:
        print(private_study.archive(args.source, analyze, OUTPUTS))


if __name__ == "__main__":
    main()
