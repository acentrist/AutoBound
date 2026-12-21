"""Tests of target selection, changing recipients and undead reinforcement."""
from __future__ import annotations

from math import floor, hypot

COURIER = ("ferret_courier", "ferret_express")
FIELD = ("healing_field", "healing_sanctuary")
UNDEAD = ("call_of_the_dead", "legion_of_the_dead")
ASSIGNED = (10, 55, 100, 127, 211, 350, 500, 1000, 1001, 1002, 1003, 2000, 5000)
SUMMON_STATS = {
    "call_of_the_dead": ((130, 20, 55, .6), (50, 12, 45, 1.2), (60, 16, 55, 1.0)),
    "legion_of_the_dead": ((75, 21, 50, 1.0), (84, 23, 55, 1.0), (182, 29, 55, .6)),
}


def support_cases():
    for skills, treatments in ((COURIER, "hold swap cap tie ready disabled lateral"),
                               (FIELD, "unequal full edge wide far lateral changed step_out")):
        for skill in skills:
            for treatment in ("base", "reverse", "dead", *treatments.split()):
                yield f"{skill}/{treatment}"


def legion_cases():
    for skill in UNDEAD:
        for mask in range(8):
            yield f"{skill}/{mask}/0"
        for power in ASSIGNED:
            yield f"{skill}/0/{power}"


def distance(source, target):
    return hypot(source["x"]-target["x"], source["y"]-target["y"])


def choose_courier(actors):
    """Ranks current eligible partners, excluding the caster."""
    eligible = []
    for i, actor in enumerate(actors[1:], 2):
        sk = actor.get("skill")
        if not sk or not actor["alive"] or sk["ready"] or sk["cdT"] >= sk["cd"]:
            continue
        eligible.append((sk["cdT"]-sk["cd"], distance(actors[0], actor), i))
    return [p[-1] for p in sorted(eligible)]


def heal_pulse(actors, limit, frac, radius):
    others = [(x["hp"]/x["maxhp"], i) for i, x in enumerate(actors[1:], 2)
              if x["alive"] and distance(actors[0], x) <= radius]
    out = []
    for _, i in sorted(others)[:limit]:
        patient = actors[i-1]
        desired = patient["maxhp"] * frac
        amount = min(desired, patient["maxhp"]-patient["hp"])
        patient["hp"] += amount
        out.append(dict(target=i, wanted=desired, actual=amount))
    return out


def check_field(c, key, row, runtime):
    mode = row["mode"]
    roster = [dict(v) for v in row["allies"]]
    c.check("field", key+"/count", row["ticks"], 260)
    c.check("field", key+"/other", bool(row["launch"] or row["delivery"]), False)
    pulses = (21, 96, 171) if row["rank"] == 2 else (17, 94, 171)
    expected = []
    for index, tick in enumerate(pulses):
        if index == 1:
            if mode == "changed":
                roster[3]["hp"] = 40
            if mode == "step_out":
                roster[1]["x"] = 510
        hits = heal_pulse(roster, runtime["maxTargets"], runtime["healFrac"], runtime["range"])
        expected.extend(dict(tick=tick, **h) for h in hits)
    c.check("field", key+"/count", len(row["heals"]), len(expected))
    for j, (event, effect) in enumerate(zip(row["heals"], expected)):
        c.fields("field", f"{key}/{j}", event, effect)
    c.check("field", key+"/sum", row["healed"], sum(h["actual"] for h in expected))


def check_courier(c, key, row, runtime):
    mode = row["mode"]
    actors = row["allies"]
    n, shift = runtime["maxTargets"], runtime["cooldownReduction"]
    targets = choose_courier(actors)
    c.fields("courier", key, row, dict(ticks=875, healed=0))
    c.check("courier", key+"/chosen", list(row["chosen"]), targets[:2])
    for i, v in enumerate(actors[1:], 2):
        sk = v.get("skill")
        remain = sk["cd"]-sk["cdT"] if i in targets else None
        c.fields("courier", f"{key}/{i}", v, dict(valid=i in targets, remaining=remain, lane=True))
    hits = row["delivery"]
    recipients = [3, 4][:n] if mode == "swap" else [2, 3][:n] if mode in ("hold", "cap") else []
    c.check("courier", key+"/applied", [h["who"] for h in hits], recipients)
    c.check("courier", key+"/launch", bool(row["launch"]), bool(targets))
    if targets:
        c.fields("courier", key+"/first", row["launch"][0], dict(tick=3, limit=n, shift=shift, who=targets[:n]))
    if recipients:
        states = [q["state"] for q in row["path"]]
        c.check("courier", key+"/trip", states, ["emerge","outbound","pickup"]+["return","give"]*n+["poof"])
    for h in hits:
        ref = f"{key}/{h['tick']}"
        expected = min(h["cd"], h["before"]+shift)
        c.fields("courier", ref, h, dict(ready=expected == h["cd"], requested=shift, after=expected))
        state = [v for v in row["path"] if v["tick"] <= h["tick"]][-1]
        c.check("courier", ref+"/state", state["state"], "give")
        c.check("courier", ref+"/arrived", state["target"], h["who"])


def minion_stats(skill, slot, stats, base):
    """Use the base form as reference and round once per summon stat."""
    hp, attack, reach, rate = SUMMON_STATS[skill][slot-1]
    health = floor(hp*max(1, stats["maxhp"]/base["maxhp"])+.5)
    damage = floor(attack*max(1, stats["dmg"]/base["dmg"])+.5)
    return dict(hp=health, maxhp=health, dmg=damage, distance=reach, atkPeriod=1/rate)


def check_legion(c, data, catalog):
    rows = data["legion"]
    c.check("legion", "panel", sorted(rows), sorted(legion_cases()))
    groups = catalog["module_tables"]["src.game.unit_abilities"]["call_of_the_dead"]["ROSTERS"]
    owners = {f["primary"]:f for f in data["forms"].values() if f.get("primary") in UNDEAD}
    for k, row in rows.items():
        name, mask, power = k.split("/")
        mask, power = int(mask), int(power)
        base = owners[name]
        runtime = catalog["skills"][name]["runtime"]
        roster = groups[runtime.get("roster", "lich")]
        missing = [i for i in (1,2,3) if mask & (1 << (i-1))]
        sequence = [1,2,3] + missing
        limit = runtime["refill"]
        start = [29, 578, 1127] if name == UNDEAD[0] else [19, 573, 1127]
        times = [start[0]] * runtime["summons"] + [start[1+j//limit] for j in range(len(missing))]
        c.fields("legion", k, row, dict(rank=base["rank"], skill=name, mask=mask, power=power,
                                        seed=997, ticks=120 if power else 1220))
        c.check("legion", k+"/removed", list(row["removed"]), missing)
        c.check("legion", k+"/bodies", len(row["team"]), len(sequence))
        for key, expected in (("release", sorted(set(times))), ("spawn", times)):
            c.check("legion", k+"/"+key, [e["t"] for e in row["events"] if e["name"]==key], expected)
        expected_hp, expected_atk = power or base["maxhp"], power or base["dmg"]
        if power == 1001:
            expected_hp = 17
        elif power == 1002:
            expected_atk = 12
        source = dict(hp=25 if power == 1003 else expected_hp, maxhp=expected_hp, dmg=expected_atk)
        c.fields("legion", k+"/caster", row["actor"], source)
        for i, (v, tick, slot) in enumerate(zip(row["team"], times, sequence), 1):
            c.fields("legion", k+f"/{i}/owner", v["source"], source)
            c.fields("legion", k+f"/{i}", v, dict(isSummon=True, at=tick, id=i, sym=roster[slot-1]["sym"],
                     **minion_stats(name, slot, source, base)))


def validate(c, data, catalog):
    c.check("support", "panel", sorted(data["support"]), sorted(support_cases()))
    for key, row in data["support"].items():
        name, treatment = key.split("/")
        c.fields("support", key, row, dict(skill=name, mode=treatment, seed=997,
                                           rank=2 if name in (FIELD[0], COURIER[0]) else 3))
        check = check_courier if name in COURIER else check_field
        check(c, key, row, catalog["skills"][name]["runtime"])
    check_legion(c, data, catalog)
