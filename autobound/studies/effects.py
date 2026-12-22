"""Isolated Stage 1 status, pulse and follower measurements using native callbacks."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

from autobound.core.records import digest, load, require, write, write_csv
from autobound.policy.roster_index import DEFAULT, SOURCE, catalog
from autobound.studies import private_study
from autobound.workspace import source_file

SOURCES = ("Effects/10_contact.lua", "Effects/20_followers.lua", "Effects/90_study.lua")
OUTPUTS = (
    "effects.json",
    "contacts.csv",
    "hits.csv",
    "relay.csv",
    "pulses.csv",
    "multipliers.csv",
)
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
        require(files[key] == digest(source_file(key)), "Changed effect fixture " + key)
    return sum(map(len, DESIGN.values()))


def loadout(item, items):
    if item == "none":
        return []
    v = items[item]
    require(
        v["maxLevel"] == len(v["prices"]) and str(v["maxLevel"]) in v["effects_en"],
        "Check item cap " + item,
    )
    return [{"id": item, "level": v["maxLevel"]}]


def validate(raw):
    items = catalog(load(DEFAULT / SOURCE))["items_stage1"]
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
            expected = loadout(gear, items)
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


def pulse(r, key):
    """Classify measured pre-mitigation inputs by source and type, independent of the expected ratio."""

    def match(t):
        if key == "W06":
            return t.get("burn") and t.get("dot")
        if key in ("S02", "S07"):
            return t.get("bleed") and t.get("dot")
        if key == "poison":
            return not t["owner"]
        if key == "ruin":
            # W09 in this fixture also attacks at 100% and uses its own skill.
            # The untagged repeated small inputs precede Phantom's first contact.
            return (
                t["owner"]
                and not (t.get("basicAttack") or t.get("battleSkillDamage"))
                and t["n"] < r["atk"]
            )
        raise ValueError("Unknown pulse")

    hits = [t["n"] for t in r["inputs"] if match(t)]
    require(
        len(hits) >= 2 and len(set(hits)) == 1 and hits[0] > 0,
        "Ambiguous " + key + " pulse",
    )
    return hits[0], len(hits)


def pulse_rows(raw):
    for w in (1, 1000):
        for tag in VARIED:
            x = [
                raw["contacts"][f"{w}/{tag}" + suffix] for suffix in ("", "/hp", "/atk")
            ]
            require(
                all(
                    (r["kind"], r["ticks"], r["owner"], r.get("mark"))
                    == (x[0]["kind"], 520, x[0]["owner"], x[0].get("mark"))
                    for r in x
                ),
                "Mismatched contact " + tag,
            )
            (a, n), (b, m), (c, j) = [pulse(r, tag) for r in x]
            yield {
                "wave": w,
                "case": tag,
                "enemy": x[0]["kind"],
                "attack": x[0]["atk"],
                "max_hp": x[0]["cap"],
                "base": a,
                "hp_x100": b,
                "attack_x2": c,
                "hp_ratio": b / a,
                "attack_ratio": c / a,
                "base_count": n,
                "hp_count": m,
                "attack_count": j,
            }


def multiplier_rows(raw):
    labels = {
        "A04": "deadlyBulletVulnerability",
        "D05": "_condemningSealT",
        "D06": "_frostSpikeFreezeT",
        "A03": "galeBowSlow",
    }
    source = raw["followers"]
    for k, x in sorted(source.items()):
        gear = "item" in x
        control = "gear/none" if gear else x["owner"] + "/out"
        old = source[control]
        require(
            x["ticks"] == old["ticks"] == 1350
            and all(t["basicAttack"] for t in x["hits"]),
            "Unmatched follower sample " + k,
        )
        base = {t["n"] for t in old["hits"]}
        require(len(base) == 1 and min(base) > 0, "Nonconstant baseline")
        reference = next(iter(base))
        label = None if gear else labels[x["owner"]]
        for active in [None] if gear else [False, True]:
            hits = [
                t["n"] for t in x["hits"] if gear or (label in t["active"]) == active
            ]
            total = sum(hits)
            yield {
                "case": k,
                "reference": control,
                "effect": label,
                "active": active,
                "swings": len(hits),
                "raw_reference": reference,
                "mean_damage": total / len(hits) if hits else None,
                "ratio": total / (reference * len(hits)) if hits else None,
                "all_swings": len(x["hits"]),
                "total": sum(t["n"] for t in x["hits"]),
                "reference_swings": len(old["hits"]),
                "reference_total": reference * len(old["hits"]),
                "lifetime": x["states"].get(label, {}).get("count") if label else None,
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
    for name, fn in zip(
        OUTPUTS[1:],
        (contact_rows, hit_rows, relay_rows, pulse_rows, multiplier_rows),
        strict=True,
    ):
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
