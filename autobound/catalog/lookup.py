"""Map English gameplay identifiers in installed Lua methods to catalog entries.

Signatures and literal references help locate a mechanic after an update.
They cannot establish a branch ran. Dynamic counters use distinct names.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict

TABLES = dict(skill="skills", core="cores", awakening="awakenings", item="items_stage1",
              imprint="imprints", stone="stones", faction="factions")

FIXED = {
    "A01": {"ground_99.99": 100, "ground_100": 105, "vertical_100": 105},
    "A02": {"ground_45": 116, "vertical_45": 116, "ground_45.01": 100},
    "A08": dict(range=112), "A09": dict(period=1/.9),
    "A27": dict(charge=30, released=30, remaining=0),
    "H01": dict(allySpeed=1.10), "H11": dict(cost=90), "J05": dict(range=110),
    "M15": dict(heals=2, healSingle=1, healDouble=1.3),
    "M18": dict(heals=4, healSingle=.8, healDouble=.8),
    "M19": dict(firstShield=0, summonX=480, shield=8, thirdX=256, thirdShield=0),
    "M20": dict(familiar=1.15), "S09": dict(range=108), "W15": dict(range=112),
    "D02": dict(casting=120), "H09": dict(slow1=.2), "H12": dict(protected=.94),
    "H19": dict(cleansed=1), "H20": dict(stab=20, transferred=1), "H22": dict(shields=150),
    "J11": dict(fallback=.6), "J12": dict(sent=.5), "J13": dict(speed=120),
    "J14": dict(capacity=2, extra=.6), "M01": dict(passive=.9, silence=.9),
    "M14": dict(shared=40), "S11": dict(effective=70, pierce=.4), "S25": dict(spear=12),
    "W17": dict(effective=70, pierce=.4), "W25": dict(sent=.4),
}


def differences(pair):
    control, selected = (pair[name]["measurements"] for name in ("control", "selected"))
    return {k: dict(control=control[k], selected=v, delta=v-control[k])
            for k, v in selected.items() if v != control[k]}


def known_keys(catalog):
    aliases = defaultdict(set)
    for category, file in TABLES.items():
        for key, entry in catalog[file].items():
            if category in ("item", "core", "stone"):
                strings = [entry.get("key")]
            else:
                strings = [key]
            if category == "skill":
                strings += [entry.get("runtime", {}).get("kind")]
            for text in strings:
                if isinstance(text, str) and len(text.encode()) >= 3:
                    aliases[text].add(f"{category}:{key}")
    return aliases


def summarize(data, catalog):
    records = {f"{kind}:{identity}": dict(methods={}) for kind, file in TABLES.items() for identity in catalog[file]}
    for name, fn in data["callback_links"].items():
        for literal, ids in fn["references"].items():
            for key in ids:
                records[key]["methods"].setdefault(name, []).append(literal)
    for key, row in records.items():
        kind, ident = key.split(":", 1)
        row["method_count"] = len(row["methods"])
        if kind == "skill":
            owners = {}
            for code, form in data["forms"].items():
                if ident not in form["skills"]:
                    continue
                sample = data["combat_samples"][code]
                owners[code] = {"primary": sample.get("primary") == ident,
                                "actor_cast_events": len(sample["casts"])}
            row["forms"] = owners
            row["conditional_sample"] = ident in data["conditional_samples"]
        if kind == "awakening":
            seen = {}
            row["changes"] = {}
            for owner, trials in data["awakening_observations"].items():
                choice = trials["choices"].get(ident)
                if choice:
                    seen[owner] = {k: v["queries"] for k, v in choice.items()}
                    for name, mode in data["awakening_ranges"][owner][ident].items():
                        seen[owner][name] = sum(mode["calls"].values())
                    pair = data["awakening_effects"][owner][ident]
                    seen[owner]["probes"] = sum(pair["selected"]["reads"].values())
                    row["changes"][owner] = differences(pair)
            row["lookups"] = seen
            row["has_lookups"] = sum(any(v.values()) for v in seen.values())
            row["no_lookups"] = sorted(k for k, v in seen.items() if not any(v.values()))
        if kind == "imprint":
            row["direct_donor"] = ident in data["imprint_paths"]
    return records


def validate(c, data, catalog):
    names = known_keys(catalog)
    ids = {f"{k}:{key}" for k, file in TABLES.items() for key in catalog[file]}
    result = data["identifier_index"]
    c.check("identifier", "registry", sorted(result), sorted(ids))
    ranges = data["awakening_ranges"]
    effects = data["awakening_effects"]
    c.check("effects", "owners", sorted(effects), sorted(catalog["awakening_owners"]))
    c.check("effects", "size", (len(effects), sum(map(len, effects.values()))), (62, 699))
    for owner, choices in effects.items():
        c.check("effects", owner, sorted(choices), sorted(catalog["awakening_owners"][owner]["candidates"]))
        for key, pair in choices.items():
            prefix = f"{owner}/{key}"
            c.check("effects", prefix + "/arms", sorted(pair), ["control", "selected"])
            base = pair["control"]
            for mode, row in pair.items():
                path = prefix + "/" + mode
                c.fields("effects", path, row, dict(actor=owner, hit=mode == "selected", dmg=base["dmg"]))
                c.check("effects", path + "/error", "error" in row, False)
                values = row["measurements"]
                c.check("effects", path + "/fields", sorted(values), sorted(base["measurements"]))
                c.check("effects", path + "/values", len(values) >= 30 and all(
                    type(x) in (float, int) and math.isfinite(x) for x in values.values()), True)
                c.check("effects", path + "/reads", all(v > 0 and k.split("/")[-1] in {"has", "level", "value", "param"}
                         for k, v in row["reads"].items()), True)
            c.fields("effects", prefix + "/fixed", pair["selected"]["measurements"], FIXED.get(key, {}))
            c.check("effects", prefix + "/changes", result["awakening:"+key]["changes"][owner], differences(pair))
    c.check("ranges", "owners", sorted(ranges), sorted(catalog["awakening_owners"]))
    for owner, choices in ranges.items():
        c.check("ranges", owner, sorted(choices), sorted(catalog["awakening_owners"][owner]["candidates"]))
        for key, modes in choices.items():
            c.check("ranges", owner+"/"+key, sorted(modes), ["escort", "range", "surround"])
            for mode, row in modes.items():
                path = "/".join((owner, key, mode))
                c.fields("ranges", path, row, dict(owner=owner, stage=1))
                c.check("ranges", path+"/steps", 0 < row["ticks"] <= 900, True)
                c.check("ranges", path+"/first", sorted(row["first"]), sorted(row["calls"]))
                c.check("ranges", path+"/counts",
                        all(x > 0 and k in {"has", "param", "value", "level"}
                            for col in ("calls", "other") for k, x in row[col].items()), True)
                c.check("ranges", path+"/times", all(1 <= v <= row["ticks"] for v in row["first"].values()), True)
                c.check("ranges", path+"/events", all(0 <= row[k] <= row["ticks"] for k in ("attacks", "hurt")), True)
                c.check("ranges", path+"/actors", row["maxAllies"] >= (4 if mode == "escort" else 1), True)
    for method, details in data["callback_links"].items():
        c.check("identifier", method, bool(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*(?:\.[a-zA-Z_]\w*)+", method)), True)
        c.check("identifier", method+"/signature", type(details.get("arguments")) is int
                and details["arguments"] >= 0 and type(details.get("vararg")) is bool, True)
        for text, values in details["references"].items():
            c.check("identifier", method+"/"+text, values, sorted(names[text]))
            for key in values:
                c.check("identifier", method+"/"+key, text in result[key]["methods"][method], True)
    for key, row in result.items():
        if key.startswith("awakening:"):
            candidate = key.removeprefix("awakening:")
            owners = sorted(i for i, v in catalog["awakening_owners"].items() if candidate in v["candidates"])
            c.check("identifier", key+"/owners", sorted(row["lookups"]), owners)
            c.check("identifier", key+"/balance", len(row["no_lookups"]) + row["has_lookups"], len(owners))
        elif key.startswith("skill:"):
            c.check("identifier", key+"/links", bool(row["forms"]), True)
    for key in ("installed.slot.onSpinEnd", "installed.field.onAbsorb", "core.offer", "awakening.offer"):
        c.check("identifier", key+"/present", key in data["callback_links"], True)
