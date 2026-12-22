"""Class manuals, Versatile and initialization of current and maximum HP."""
from __future__ import annotations

from math import floor

CLASSES = dict(zip("WASMHD", ("31", "32", "33", "34", "35", "36")))
FIELDS = {"31": ("maxHpBonus",), "32": ("aspdBonus",), "33": ("atkBonus",),
          "34": ("atkBonus", "aspdBonus"), "35": ("maxHpBonus", "atkBonus"), "36": ("atkBonus",)}
ASSIGNMENTS = ("none", "26", "01", "0126", "02", "0226", "03", "0326", "32", "2632", "3226")


def training_cases(forms):
    """The global panel covers every class. Focused crosses include uneven levels."""
    tests = set()
    for code in forms:
        for trait in ("none", "26"):
            tests.add(f"{code}/333333/fwd/{trait}")
    for s in CLASSES:
        for suffix in ("prism/3.1.1", "normal/1"):
            for trait in ASSIGNMENTS:
                def add(levels, order="fwd"):
                    tests.add(f"{s}/{suffix}/{levels}/{order}/{trait}")
                add("000000")
                for lv in "1234":
                    add(lv*6)
                    if trait in ("none", "26"):
                        add(lv*6, "rev")
                        for pos in range(6):
                            add("0"*pos+lv+"0"*(5-pos))
                for mixed in ("123412", "432143"):
                    add(mixed)
                    add(mixed, "rev")
    return tests


def level_bonus(item, key, lv):
    if not 1 <= lv <= item["maxLevel"] + 1:
        raise ValueError("Manual level outside the measured range")
    if lv > item["maxLevel"]:
        return item["gearLevel"][key]
    return item[key][lv-1]


def training(form, levels, traits, items):
    """For this test panel, traits 01, 02 and 03 receive the first variant.

    Apply the manuals in class order. Preserve the initial missing amount due
    to an HP trait after each increase to the maximum.
    """
    if len(levels) != 6 or any(d not in "01234" for d in levels):
        raise ValueError("Expected six digits from 0 to 4, for items 31 to 36")
    if traits not in ASSIGNMENTS:
        raise ValueError("Unknown trait assignment")
    def nearest(value):
        return floor(value+.5)
    ids = [traits[i:i+2] for i in range(0, len(traits), 2)] if traits != "none" else []
    start = form["hp"]
    hp = nearest(start * (1.08 if "02" in ids else 1.50 if "32" in ids else 1))
    deficit = hp-start
    atk = form["dmg"]*(1.06 if "01" in ids else 1.35 if "32" in ids else 1)
    speed = (1.04 if "03" in ids else 1)/form["atkPeriod"]
    trace, reads, gear = [], {}, []
    for item, digit in zip(FIELDS, levels, strict=True):
        lv = int(digit)
        if not lv:
            continue
        gear.append(dict(id=item, level=lv))
        if "26" not in ids and CLASSES.get(form["sym"]) != item:
            continue
        params = {k: level_bonus(items[item], k, lv) for k in FIELDS[item]}
        reads.update({item+"/"+k: lv for k in params})
        hp = nearest(hp*(1+params.get("maxHpBonus", 0)))
        atk *= 1+params.get("atkBonus", 0)
        speed *= 1+params.get("aspdBonus", 0)
        trace.append(dict(item=item, level=lv, maxhp=hp, dmg=atk, aspd=speed))
    state = dict(hp=hp-deficit, maxhp=hp, dmg=atk, atkPeriod=1/speed, atkTicks=nearest(60/speed))
    return dict(actor=state, reads=reads, gear=gear, traits=ids, deficit=deficit, trace=trace)


def check_training(c, data, catalog):
    forms = data["forms"]
    items = catalog["items_stage1"]
    rows = data["manuals"]
    c.check("manuals", "panel", sorted(rows), sorted(training_cases(forms)))
    for k, row in rows.items():
        code, levels, order, traits = k.rsplit("/", 3)
        f = forms[code]
        pred = training(f, levels, traits, items)
        c.fields("manuals", k+"/begin", row["actor"], pred["actor"])
        c.fields("manuals", k+"/4ticks", row["after"], pred["actor"])
        c.fields("manuals", k, row["actor"],
                 {j: f.get(j) for j in ("speed", "distance", "owner", "sym", "grade")})
        c.check("manuals", k+"/rank", row["actor"].get("rank", 1), f["rank"])
        inv = pred["gear"] if order == "fwd" else pred["gear"][::-1]
        c.fields("manuals", k, row, dict(seed=683, reads=pred["reads"], reverse=order=="rev",
                                         gear=inv or {}, traits=pred["traits"] or {}))


def bloom_eligible(skill):
    """Classifier for the 125 current primary skills. No cast is implied."""
    if not skill:
        return False
    rt = skill.get("runtime", {})
    effects = skill.get("effects", {})
    cap = skill.get("maxTargets", rt.get("maxTargets"))
    kind = skill["category"]
    return (isinstance(cap, (int, float)) and cap >= 2 and "enemy" in skill["target"]
            and ("attack" in kind or "aoe" in kind) and "summon" not in kind and "heal" not in kind
            and not any(v.get(k) for v in (effects, rt) for k in ("shieldMaxHpRatio", "shieldDuration")))


def watchtower_eligible(form):
    # This matches the *indexed forms*, not arbitrary custom units or summons.
    return form["role"] == "archer" and form["distance"] > 100


def golem(roster, prep):
    """One row = base HP, base ATK, optional flag, current HP, max HP, and current ATK."""
    stats = []
    blocked = {"isSummon", "isClone", "isShadowMinion", "isGuardianGolem", "isUndyingSoul"}
    if not prep:
        blocked.update(("fallen", "dying", "hostile"))
    for row in roster:
        flag = row[2] if len(row) > 2 else None
        if flag in blocked:
            continue
        hp, dmg = row[4:6] if len(row) > 3 and (not prep or flag == "plain") else row[:2]
        stats.append((hp, dmg))

    def best(i, factor):
        ranked = sorted((row[i] for row in stats), reverse=True)[:3]
        mean = sum(ranked) / max(1, len(ranked))
        return max(1, floor(mean*factor + .5))

    return dict(hp=best(0, .90), dmg=best(1, .40))


def active_range(form):
    # M01 alone changes range between direct construction and 15 updates.
    return 150 if form.get("owner") == "M01" else form["distance"]


def check_tower(c, key, form, row, item):
    eligible = watchtower_eligible(form)
    modes = ["default", "gear"] + (["outside", "remove", "absent"] if eligible else [])
    c.check("watchtower", key, sorted(row), sorted(modes))
    normal = dict(distance=active_range(form), hp=form["hp"], maxhp=form["hp"], dmg=form["dmg"])
    for name, t in row.items():
        ref = key+"/"+name
        level = {"gear":2, "absent":0}.get(name, 1)
        can = eligible and level > 0
        sat = can and name != "outside"
        on = sat and name != "remove"
        c.fields("watchtower", ref, t, dict(preparedRange=normal['distance'], eligible=eligible, level=level, mode=name, can=can, seed=153,
                 first=[2] if on else [1, 2], alone=[1] if on else [1, 2], final=[1, 2]))
        if level:
            c.fields("watchtower", ref, t, dict(seated=sat, second=not sat, occupied=on))
        if name == "remove":
            c.check("watchtower", ref+"/unboard", t["removed"], True)
        c.fields("watchtower", ref+"/end", t["finish"], dict(normal, mounted=False))
        if not on:
            c.fields("watchtower", ref+"/start", t["start"], dict(normal, mounted=False))
            continue
        extra = item["rangeBonus"] if level == 1 else item["gearLevel"]["rangeBonus"]
        hp = normal["maxhp"]*.6
        state = dict(normal, mounted=True, distance=normal["distance"]+extra)
        for step, loss in (("start", 0), ("middle", 10)):
            c.fields("watchtower", ref+"/"+step, t[step], state)
            c.fields("watchtower", ref+"/"+step+"/tower", t[step]["tower"],
                     dict(destroyed=False, hp=hp-loss, range=extra))
        c.fields("watchtower", ref, t, dict(small=0, large=1010-hp))


EXCLUDED = ("isSummon", "isClone", "isShadowMinion", "isFireSpirit", "isFlameSpirit",
            "isHusk", "isUndyingSoul", "_itemOwner")
BLOOM_PANEL = ("twin_bolt", "triple_shot", "precision_shot", "earth_crush", "piercing_bullet",
               "flash_barrage", "arcane_orb", "celestial_arsenal", "storm_blade")


def check_gear(c, data, catalog):
    items = catalog["items_stage1"]
    opt = items["52"]
    ratios = [0, *opt["extraTargetDamageRatio"], opt["gearLevel"]["extraTargetDamageRatio"]]
    forms = data["forms"]
    skills = catalog["skills"]
    c.check("bloom", "grid", sorted(data["gear_forms"]), sorted(forms))
    for code, t in data["gear_forms"].items():
        f = forms[code]
        check_tower(c, code, f, t["tower"], items["29"])
        active = bloom_eligible(skills.get(f.get("primary")))
        c.check("bloom", code+"/levels", len(t["bloom"]), len(ratios))
        for lv, r in enumerate(t["bloom"]):
            ratio = ratios[lv] if active else 0
            flags = dict.fromkeys(EXCLUDED, 0) | {"isGuardianGolem":ratio} if ratio and lv == 1 else {}
            c.fields("bloom", f"{code}/{lv}", r, dict(level=lv, skill=f.get("primary"), ratio=ratio,
                     seed=153, flags=flags, initialRange=f["distance"], activeRange=active_range(f)))
    hits = data["bloom_hits"]
    expected = {f"{sk}/{mode}/{n}/{lv}" for sk in BLOOM_PANEL for mode in ("close","far")
                for n in (2, 7) for lv in range(4)}
    c.check("bloom_delivery", "panel", sorted(hits), sorted(expected))
    for key, v in hits.items():
        sk, layout, n, lv = key.split("/")
        n, lv = int(n), int(lv)
        ratio = ratios[lv] if bloom_eligible(skills[sk]) else 0
        c.fields("bloom_delivery", key, v, dict(skill=sk, n=n, lv=lv, ratio=ratio, seed=163, layout=layout))
        fired = (ratio > 0 and n == 7 and
                 (sk in {"twin_bolt","triple_shot","piercing_bullet","storm_blade"} or
                  layout == "close" and sk in {"earth_crush","arcane_orb"}))
        c.check("bloom_delivery", key+"/events", len(v["meter"]), int(fired))
        for charge in v["meter"]:
            moment = charge["at"]
            extras = [e for e in v["extra"] if e["at"] == moment and e["index"] > e["limit"]]
            c.check("bloom_delivery", key+"/extra", len(extras), 1)
            for extra in extras:
                damage = floor(extra["raw"] * ratio + .5)
                c.check("bloom_delivery", key+"/credit", charge["to"]-charge["from"], damage)
                hp = [r["loss"] for r in v["hp"] if r["at"] == moment and r["id"] == extra["id"]]
                c.check("bloom_delivery", key+"/target", hp, [damage])


def first_recovery(maxhp, missing, amount, overflow_ratio=.75, share=.30):
    """Opening budget, no lock, no pre-existing shield and space on the golem."""
    if min(maxhp, missing, amount, overflow_ratio, share) < 0 or missing > maxhp:
        raise ValueError("Invalid heal or HP")
    actual = min(amount, missing)
    shield = min((amount-actual)*overflow_ratio, .08*maxhp)
    return dict(healed=actual, shared=actual*share, shield=shield)


def golem_keys():
    names = {"variant", "contrast", "ties", "mixed", "dying", "isSummon", "isClone",
             "isShadowMinion", "isGuardianGolem", "isUndyingSoul", "isDecoyDummy", "isTower",
             "isHusk", "fallen", "hostile", "isFireSpirit", "isFlameSpirit"}
    names.update(f"line{k}" for k in range(9))
    names.update(f"varied{k}" for k in range(49))
    names.update(f"single{k}" for k in (1, 2, 3, 9, 10, 70, 100, 101, 110, 211, 520, 1000, 10000))
    return {k+"/"+phase for k in names for phase in ("false", "true")}


def shield_keys():
    modes = ("base gear fragile all_full double double2 faction secondary timing go_low absent reverse "
             "ties dead full hurt cost fade poison dot self indirect no_attacker").split()
    amounts = (0, 8, 20, 21, 22, 23, 24, 39, 41, 43, 200)
    return {f"{mode}/{lv}/{n}" for mode in modes for lv in range(1, 5)
            for n in (amounts if mode in ("base", "gear") else (60,))}


def check_recovery(c, data, catalog):
    items = catalog["items_stage1"]
    constants = catalog["module_tables"]["src.game.combat"]["overflowing_chalice"]
    c.fields("chalice", "limits", constants, dict(RATE=.08, CAP=.15, HOLD=2, DURATION=5))
    c.fields("broken", "limits", items["04"], dict(shieldDuration=4, triggerCooldown=3))
    c.check("golem", "panel", sorted(data["golem_stats"]), sorted(golem_keys()))
    for key, v in data["golem_stats"].items():
        prep = key.endswith("/true")
        c.fields("golem", key, v, dict(prep=prep, **golem(v["roster"], prep)))
    c.check("chalice", "panel", sorted(data["shield_chain"]), sorted(shield_keys()))
    for key, v in data["shield_chain"].items():
        m, lv, amount = key.split("/")
        lv, amount = int(lv), int(amount)
        c.fields("chalice", key, v, dict(kind=m, level=lv, amount=amount, seed=454))
        tr = {x["key"]:x for x in v["trace"]}
        stages = ["before", "heal", "overflow", "regen", "second", "third"]
        if m == "timing":
            stages.extend(map(str, [1, 20, 40, 60, 80, 100, 120, 125, 126, 127, 128, 129, 140]))
        elif m == "fade":
            stages.append("fade")
        else:
            stages.extend(("firstHit", "hit", "tried"))
            if "window" in tr or m in {"double", "double2", "faction", "secondary"}:
                stages.extend(("window", "follow", "faction" if m=="faction" else "again"))
            else:
                stages.extend(("cooling", "cooled", "spend", "late"))
        c.check("chalice", key+"/sequence", [x["key"] for x in v["trace"]], stages)
        missing = 0 if m == "full" else 20
        hp = 173 if m == "fragile" else 200
        has = m not in {"absent", "hurt"}
        def parameter(i, k):
            d = items[i]
            return (d["gearLevel"] if m == "gear" else d)[k]
        heal = first_recovery(hp, missing, amount, parameter("23", "overflowRatio") if has else 0,
                              parameter("54", "healShare") if m != "absent" else 0)
        real, first = heal["healed"], heal["shield"]
        budget = hp*.08
        cap = hp*.15
        flow = {"heal":(first, budget-first), "overflow":(budget, 0), "regen":(budget, budget/2),
                "second":(1.5*budget, 0), "third":(cap, 2.5*budget-cap)}
        c.check("chalice", key+"/start", tr["before"]["a"]["hp"], hp-missing)
        c.check("chalice", key+"/heal", tr["heal"]["h"], real)
        c.check("chalice", key+"/late", tr["overflow"]["h"], missing-real)
        for label, (shield, left) in flow.items():
            moment = tr[label]
            ref = key+"/"+label
            unit = moment["a"]
            actual = real if label == "heal" else missing
            c.fields("chalice", ref, unit, dict(hp=hp-missing+actual, maxhp=hp))
            c.check("chalice", ref+"/held", moment["lock"], m == "hurt")
            if has and shield > 0:
                c.fields("chalice", ref, unit["chalice"],
                         dict(hp=shield, t=4.5 if label == "regen" else 5, origin="Chalice"))
                c.check("chalice", ref+"/left", unit["_chaliceBudget"], left)
            else:
                c.check("chalice", ref+"/missing", unit.get("chalice"), None)
            if m != "absent":
                base = 1 if m == "go_low" else 17
                c.fields("golem", ref, moment["go"],
                         dict(maxhp=57, hp=base+actual*parameter("54", "healShare"), isGuardianGolem=True))
            else:
                c.check("golem", ref, moment.get("go"), None)
        if m == "timing":
            for label in stages[6:]:
                t = tr[label]
                elapsed = t["waveTime"]
                c.check("chalice", key+"/"+label, t["lock"], elapsed < 2)
                c.check("chalice", key+"/"+label+"/until", t["a"]["_chaliceHurtUntil"], 2)
            c.check("chalice", key+"/boundary", tr["126"]["lock"] and not tr["127"]["lock"], True)
        elif m == "fade":
            c.check("chalice", key+"/expired", tr["fade"]["a"].get("chalice"), None)
        else:
            check_break(c, key, m, tr, items, lv, cap if has else 0)

        events = [e for e in v["events"] if e["kind"] == "break"]
        triggers = [e["origin"] for e in events]
        no_link = {"poison", "self", "absent", "indirect", "no_attacker", "timing", "fade", "hurt"}
        follow = {"faction":"Faction", "secondary":"Chalice", "double2":"Chalice", "double":"Chalice"}
        expected = [] if m in no_link else ["Chalice", follow.get(m, "BrokenShield")]
        c.check("broken", key+"/origin", triggers, expected)
        for event in v["events"]:
            if event["kind"] == "break":
                continue
            level = lv if event["kind"] == "04" else 2 if m == "gear" else 1
            c.check("broken", key+"/read", event["level"], level)
        c.check("broken", key+"/transfers", sum(e["kind"] == "04" for e in v["events"]),
                int(m not in no_link) + int(m == "secondary"))


def check_break(c, key, m, tr, items, lv, hp):
    blocked = bool(hp) and m != "self"
    holds = blocked or m == "hurt"
    routed = blocked and m not in {"poison", "indirect", "no_attacker"}
    c.fields("broken", key+"/first", tr["firstHit"], dict(h=0 if blocked else 6, lock=holds))
    c.fields("broken", key+"/hit", tr["hit"], dict(h=56-hp if blocked else 50, lock=holds,
             cool=3 if routed else 0))
    c.fields("broken", key+"/tried", tr["tried"], dict(h=0, lock=holds))
    c.check("broken", key+"/still", tr["tried"]["a"].get("chalice", {}).get("hp"), hp if m == "self" else None)
    dest = "x" if m in {"ties","dead","all_full"} else "y"
    base = {"x":100, "y":391 if m == "fragile" else 400}[dest]
    power = base * level_bonus(items["04"], "shieldMaxHpRatio", lv)
    for actor in ("x", "y", "go"):
        t = tr["hit"].get(actor, {}).get("broken")
        if routed and actor == dest:
            c.fields("broken", key+"/"+dest, t, dict(hp=power, origin="BrokenShield", t=4))
        else:
            c.check("broken", key+"/"+actor, t, None)
    if m in {"faction", "secondary", "double", "double2"}:
        elapsed = {"double":0, "double2":2.999}.get(m, 3)
        final = tr["faction" if m == "faction" else "again"]
        c.check("broken", key+"/gate", tr["window"]["cool"], 3-elapsed)
        c.check("broken", key+"/after", final["cool"], 3 if m == "secondary" else 3-elapsed)
        c.fields("broken", key+"/refresh", final["y"]["broken"],
                 dict(hp=power, t=4 if m == "secondary" else 4-elapsed))
        new = final["y"]["broken"]["pool_id"] != tr["hit"]["y"]["broken"]["pool_id"]
        c.check("broken", key+"/pool", new, m == "secondary")
    else:
        c.check("broken", key+"/timer", tr["cooling"]["cool"], .01 if routed else 0)
        c.check("broken", key+"/cooled", tr["cooled"]["cool"], 0)
        c.fields("broken", key+"/return", tr["spend"], dict(h=100-power if routed else 100, cool=0))
        for unit in ("a","x","y"):
            c.check("broken", key+"/chain/"+unit, tr["spend"][unit].get("broken"), None)


def validate(c, data, catalog):
    check_training(c, data, catalog)
    check_gear(c, data, catalog)
    check_recovery(c, data, catalog)


def normalize(data):
    """Separate incidental random draw counts from rule comparisons.

    The controls still keep the original seed and every observation. The raw
    stream always includes the count. Random-number consumption can change
    between processes even when all measured outcomes are identical.
    """
    calls = {}
    for suite in ("manuals", "support", "legion", "shield_chain"):
        calls[suite] = {k:v.pop("randomCalls") for k,v in data[suite].items()}
    for code, row in data["gear_forms"].items():
        calls["tower/"+code] = {k:v.pop("randomCalls") for k,v in row["tower"].items()}
        calls["bloom/"+code] = [v.pop("randomCalls") for v in row["bloom"]]
    data["equipment_draws"] = calls
