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
    report = {"baseline": controls, "repeats": {}}
    for owner, cases in d["equipment_repeats"].items():
        pairs = report["repeats"][owner] = {}
        for mode, records in cases.items():
            baseline = controls[owner][mode]
            pairs[mode] = {arm: [k for k, v in summarize(sample).items() if baseline[k] != v]
                           for arm, sample in records.items()}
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
                    result = dict(delta=changes, effects=s["effects"], ticks=s["ticks"],
                                  seed=row["seed"], draws=row["randomCalls"],
                                  draw_difference=row["randomCalls"]-d["combat_controls"][owner][mode]["randomCalls"],
                                  repeat_changes=report["repeats"][owner][mode]["repeatSeed"])
                    if kind == "item":
                        result["requests"] = sum(row["requests"].values())
                        if len(row["stock"]) > 1:
                            result["temporary"] = row["stock"][1:]
                    else:
                        result["options"] = row["options"]
                    group[name] = result
    return report


def validate_loadouts(c, d, catalog):
    repeats = d["equipment_repeats"]
    owners = ["W09", "A10", "M09", "S10", "H09", "D09"]
    c.check("control", "owners", sorted(d["combat_controls"]), sorted(owners))
    c.check("control", "repeats", sorted(repeats), sorted(owners))
    for owner, cases in d["combat_controls"].items():
        c.check("control", owner+"/modes", sorted(cases), ["crowd", "death", "pressure", "single"])
        c.check("control", owner+"/repeats", sorted(repeats[owner]), sorted(cases))
        for kind, sample in cases.items():
            key = owner+"/"+kind
            c.fields("control", key, sample, dict(actor=owner, rank=3, seed=993))
            arena_check(c, key, sample, kind)
            for arm, seed in (("repeatSeed", 993), ("otherSeed", 997)):
                repeat = repeats[owner][kind][arm]
                c.fields("control", key+"/"+arm, repeat, dict(actor=owner, rank=3, seed=seed))
                c.check("control", key+"/"+arm+"/calls", repeat["randomCalls"] > 0, True)
                arena_check(c, key+"/"+arm, repeat, kind)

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
                    c.fields("equipment", key, sample, dict(actor=owner, rank=3, seed=993))
                    arena_check(c, key, sample, mode)
                    if name == "item":
                        c.fields("equipment", key+"/item", sample["stock"][0], dict(id=id_, lv=i))
                        c.check("equipment", key+"/options", list(sample["options"]), [])
                    else:
                        c.check("equipment", key+"/option", [x["id"] for x in sample["options"]], [id_])


def skill_observations(data, catalog):
    """Separate owner mapping and active-state transitions from the unit's meters."""
    table = {key: dict(owners=[], primary=[], encounters=[]) for key in catalog["skills"]}
    for form, entry in sorted(data["forms"].items()):
        for key in entry["skills"]:
            table[key]["owners"].append(form)
        t = data["combat_samples"][form]
        if not t.get("primary"):
            continue
        key = t["primary"]
        report = table[key]
        report["primary"].append(form)
        for mode, sample in (("single", t), ("group", t.get("group"))):
            if not sample:
                continue
            casts = sample["casts"]
            transitions = [v["tick"] for v in casts if v["entered"]]
            drops = [v["tick"] for v in casts if v["cooldownDrop"]]
            hits = [v["tick"] for v in sample["damageEvents"] if v.get("skill", 0) > 0]
            x = dict(code=form, mode=mode, ticks=sample["ticks"], stop=sample["stop"],
                     entered=transitions, cooldown_drops=drops, first_meter_tick=min(hits, default=None),
                     skill=sample["finish"].get("_battleSkillDamageDealt", 0),
                     heal=sample["finish"].get("_battleHealed", 0),
                     peak_allies=sample["peakAllies"], runtime=sample["skill"])
            report["encounters"].append(x)
    for key, x in table.items():
        if key in data["conditional_samples"]:
            r = data["conditional_samples"][key]
            x["conditional"] = dict(mode=r["mode"], ticks=r["ticks"], peaks=r["peakAllies"],
                                    skill=r["finish"]["_battleSkillDamageDealt"], heal=r["finish"]["_battleHealed"],
                                    rising_hp_events=sum(t["hp"] > t["prior"] for t in r["rises"]),
                                    cooldown_gains=len(r["credits"]),
                                    calls=r["counts"])
    return table


def validate_skills(c, data, catalog):
    """Cross-check the runtime constructed by every primary form against its catalog."""
    c.check("skill", "coverage", sorted(data["skill_observations"]), sorted(catalog["skills"]))
    c.check("skill", "conditions", sorted(set(data["conditional_samples"])-set(catalog["skills"])), [])
    for key, row in data["skill_observations"].items():
        c.check("skill", key+"/primary", bool(row["primary"]) and set(row["primary"]) <= set(row["owners"]), True)
        expected = catalog["skills"][key]["runtime"]
        # A numeric top-level value is the default when runtime.duration is absent.
        # The symbolic "shield_animation" value in this build produces zero.
        duration = expected.get("duration", catalog["skills"][key].get("duration"))
        attrs = dict(_skillDataId=key, kind=expected["kind"], cd=expected["cooldown"],
                     dur=duration if isinstance(duration, (int, float)) else 0)
        c.check("skill", key+"/owners", {v["code"] for v in row["encounters"] if v["mode"] == "single"}
                == set(row["primary"]), True)
        attrs.update({k: expected.get(k) for k in ("maxTargets", "releaseFrame", "range", "dmgMul")})
        for test in row["encounters"]:
            name = "/".join([key, test["code"], test["mode"]])
            c.fields("skill_runtime", name, test["runtime"], attrs)
            c.check("skill_runtime", name+"/reference", test["code"] in row["primary"], True)
            for event in ("entered", "cooldown_drops"):
                times = test[event]
                c.check("skill_runtime", name+"/"+event, times == sorted(set(times)) and
                        all(1 <= tick <= test["ticks"] for tick in times), True)
            c.check("skill_runtime", name+"/damage", test["skill"] >= 0 and test["heal"] >= 0, True)
            if test["first_meter_tick"] is not None:
                c.check("skill_runtime", name+"/first", 1 <= test["first_meter_tick"] <= test["ticks"], True)
        if "conditional" in row:
            c.check("skill", key+"/conditional", data["conditional_samples"][key]["id"], key)
