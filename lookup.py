"""Map English gameplay identifiers in installed Lua methods to catalog entries.

Signatures and literal references help locate a mechanic after an update.
They cannot establish a branch ran. Dynamic counters use distinct names.
"""
from __future__ import annotations

from collections import defaultdict
import re

TABLES = dict(skill="skills", core="cores", awakening="awakenings", item="items_stage1",
              imprint="imprints", stone="stones", faction="factions")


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
            for owner, trials in data["awakening_observations"].items():
                choice = trials["choices"].get(ident)
                if choice:
                    seen[owner] = {k: v["queries"] for k, v in choice.items()}
                    for name, mode in data["awakening_ranges"][owner][ident].items():
                        seen[owner][name] = sum(mode["calls"].values())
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
