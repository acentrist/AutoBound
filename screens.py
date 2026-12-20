"""Inspect actor observations without equating a query with effect activation."""
from __future__ import annotations

from math import isfinite


METERS = {
    "damage": "_battleDamageDealt", "skill": "_battleSkillDamageDealt",
    "item": "_battleItemDamageDealt", "healing": "_battleHealed",
    "item_healing": "_battleHealedItem", "taken": "_battleTaken",
    "shield": "_battleTakenShield", "kills": "_battleKills"
}


def summarize(t):
    """One private battle. Max HP changes and teammate damage need separate columns."""
    a, b = t["initial"], t["finish"]
    diff = {k: b[attr]-a[attr] for k, attr in METERS.items()}
    return dict(**diff, ticks=t["ticks"], first_hit=t["firstHit"], hp=b["hp"],
                max_hp=b["maxhp"], opening_hp=a["hp"], opening_atk=a["dmg"], period=a["atkPeriod"],
                died=b["_battleDeaths"], recovered=t["revived"], lowest_hp=t["lowest"],
                ally_change=t.get("allyEnd", 0)-t.get("allyStart", 0), ally_damage=t.get("allyDamage", 0),
                net_loss=t["initialTotal"]-t["finalTotal"], max_reduction=t["initialMax"]-t["finalMax"],
                peak=t["peak"], effects=sorted(t["effects"]))


def summary_of_awakening(d):
    out = {}
    for owner, bundle in d["awakening_combat"].items():
        groups = {}
        for id_, raw in bundle["choices"].items():
            groups[id_] = {}
            for mode, row in raw.items():
                summary = summarize(row)
                lookups = row["lookups"][id_]
                summary.update(chosen=sorted(row["selected"]), queries=sum(lookups.values()),
                               value_queries=sum(v for k, v in lookups.items() if "_value" in k or "_param" in k))
                groups[id_][mode] = summary
        out[owner] = dict(choices=groups, boundary={m: summarize(t) for m, t in bundle["boundary"].items()})
    return out


def arena_check(c, key, t, kind):
    c.check("arena", key+"/ticks", 1 <= t["ticks"] <= 720, True)
    c.check("arena", key+"/hit", 0 <= t["firstHit"] <= t["lastHit"] <= t["ticks"], True)
    c.check("arena", key+"/growth", t["lowest"] <= min(t["initial"]["hp"], t["finish"]["hp"]), True)
    c.check("arena", key+"/samples", all(1 <= tick <= t["ticks"] for tick in t["effects"].values()), True)
    c.check("arena", key+"/meters", all(isfinite(t[s][name]) for s in ("initial", "finish")
                                        for name in METERS.values()), True)
    initial = 18000 if kind == "single" else 18054 if kind == "pressure" else 72000
    cap = 18540 if kind == "pressure" else initial
    c.fields("arena", key, t, dict(initialTotal=initial, initialMax=cap))
    c.check("arena", key+"/buddy", "allyStart" in t, kind == "pressure")


def validate_awakenings(c, d, catalog):
    data = d["awakening_combat"]
    owners = catalog["awakening_owners"]
    c.check("awake_battle", "owner_coverage", sorted(data), sorted(owners))
    for owner, groups in data.items():
        ids = owners[owner]["candidates"]
        c.check("awake_battle", owner, sorted(groups["choices"]), sorted(ids))
        c.check("awake_battle", owner+"/controls", sorted(groups["boundary"]), ["pressure", "single"])
        for first, sample in {"boundary": groups["boundary"], **groups["choices"]}.items():
            if first != "boundary":
                c.check("awake_battle", owner+"/"+first, sorted(sample), ["pressure", "single", "triple"])
            for mode, row in sample.items():
                path = "/".join((owner, first, mode))
                stage = 0 if first == "boundary" else 3 if mode == "triple" else 1
                lv = {0: 29, 1: 30, 3: 100}[stage]
                choices = [] if not stage else [x["added"] for x in d["awakening_parameters"][owner][first][:stage]]
                expected = {i: dict(has=True, level=stage) for i in choices}
                c.fields("awake_battle", path, row, dict(actor=owner, level=lv, endLevel=lv, rank=3,
                                                        stage=stage, selected=expected))
                c.check("awake_battle", path+"/ids", sorted(row["lookups"]), sorted(choices))
                arena_check(c, path, row, "pressure" if mode == "triple" else mode)


def summarize_loadouts(d):
    """The difference is against a separate battle with the same initial settings."""
    controls = {k: {mode: summarize(x) for mode, x in rows.items()} for k, rows in d["combat_controls"].items()}
    report = {"baseline": controls}
    for kind in ["item", "trait"]:
        results = {}
        report[kind] = results
        for id_, trials in d[kind+"_combat"].items():
            out = []
            results[id_] = out
            for cases in trials:
                if cases.get("unavailable"):
                    out.append(dict(unavailable=True))
                    continue
                group = {}
                out.append(group)
                for name, row in cases.items():
                    owner, mode = name.split("/")
                    base = controls[owner][mode]
                    s = summarize(row)
                    changes = {k: round(x-base[k], 8) for k, x in s.items() if k != "effects" and x != base[k]}
                    result = dict(delta=changes, effects=s["effects"], ticks=s["ticks"])
                    if kind == "item":
                        result["requests"] = sum(row["requests"].values())
                        if len(row["stock"]) > 1:
                            result["temporary"] = row["stock"][1:]
                    else:
                        result["options"] = row["options"]
                    group[name] = result
    return report


def validate_loadouts(c, d, catalog):
    for owner, cases in d["combat_controls"].items():
        for kind, sample in cases.items():
            key = owner+"/"+kind
            c.fields("control", key, sample, dict(actor=owner, rank=3))
            arena_check(c, key, sample, kind)

    for name, entries in (("item", catalog["items_stage1"]), ("trait", catalog["traits"])):
        samples = d[name+"_combat"]
        c.check("equipment", name, sorted(samples), sorted(entries))
        for id_, rows in samples.items():
            v = entries[id_]
            count = v["maxLevel"]+1 if name == "item" else len(v["variants"])
            c.check("equipment", name+"/"+id_, len(rows), count)
            for i, cases in enumerate(rows, 1):
                tag = f"{name}/{id_}/{i}"
                unavailable = name == "trait" and d["trait_opening"][id_][i-1].get("returned") is False
                c.check("equipment", tag+"/availability", bool(cases.get("unavailable")), unavailable)
                if unavailable:
                    continue
                c.check("equipment", tag+"/cases", len(cases) >= (3 if name == "item" else 2), True)
                for identity, sample in cases.items():
                    owner, mode = identity.split("/")
                    key = tag+"/"+identity
                    c.fields("equipment", key, sample, dict(actor=owner, rank=3))
                    arena_check(c, key, sample, mode)
                    if name == "item":
                        c.fields("equipment", key+"/item", sample["stock"][0], dict(id=id_, lv=i))
                        c.check("equipment", key+"/options", list(sample["options"]), [])
                    else:
                        c.check("equipment", key+"/option", [x["id"] for x in sample["options"]], [id_])
