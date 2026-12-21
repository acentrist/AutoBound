"""Typed contrasts for first-choice awakenings on detached Stage 1 actors.

A requested hit can still be resisted. A prepared numerical parameter can be
unused. Keep each observation at its measurement boundary. In particular a
callback ID, an owner lookup or an extra RNG draw never counts as a change.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from autobound.mechanics.verification import sequence

CHANNELS = {
    "probe": "Control removed after admission, isolated effect callback",
    "prepared": "Numeric or boolean field in the skill configuration before updates",
    "contact": "Opening state or effect on the controlled contact sequence",
    "native": "Native attack sequence with enemy positions and HP held fixed",
    "delivery": "Native attack, heal, buff, targeting or readiness test under controlled inputs",
    "diagonal": "Second S12 attack sequence, enemies on a diagonal",
}
IN_BATTLE = {"A23", "D19", "H17", "M27", "M28", "S12"}


def same(a, b):
    if type(a) in (int, float) and type(b) in (int, float):
        return math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-12)
    return type(a) is type(b) and a == b


def contrast(a, b):
    changed = {}
    for name in sorted(a.keys() | b.keys()):
        x, y = a.get(name), b.get(name)
        if not same(x, y):
            # Missing and false differ. Never turn a missing field into zero.
            row = changed[name] = dict(control=x, selected=y)
            if type(x) in (int, float) and type(y) in (int, float):
                row["delta"] = y - x
    return changed


def measurements(probe, actor, delivery=None):
    values = {"probe": probe["measurements"],
              "prepared": {k.removeprefix("runtime."): v for k, v in actor["runtime"].items()},
              "contact": actor["values"]}
    for channel in ("native", "diagonal"):
        if channel in actor:
            values[channel] = actor[channel]["outcomes"]
    if delivery is not None:
        values["delivery"] = delivery["outcomes"]
    return values


def match(probe, pair, delivery=None):
    arms = ("control", "selected")
    if delivery is not None and set(delivery) != set(arms):
        raise ValueError("Missing experimental arm in awakening delivery")
    a, b = (measurements(probe[k], pair[k], delivery[k] if delivery else None) for k in arms)
    if set(a) != set(b):
        raise ValueError("Missing experimental arm in awakening responses")
    effects = {}
    for channel in a:
        if channel != "prepared" and set(a[channel]) != set(b[channel]):
            raise ValueError(f"Inconsistent {channel} fields in awakening responses")
        change = contrast(a[channel], b[channel])
        if change:
            effects[channel] = change
    return dict(skill=pair["selected"].get("skill"), changes=effects,
                changed=sum(map(len, effects.values())), measured=sum(len(a[k].keys() | b[k].keys()) for k in a))


def summarize(data, catalog):
    rows = {}
    for key, definition in sorted(catalog["awakenings"].items()):
        owners = {}
        channels = Counter()
        for owner, pool in sorted(data["awakening_responses"].items()):
            if key not in pool:
                continue
            row = match(data["awakening_effects"][owner][key], pool[key], data["awakening_delivery"].get(key))
            owners[owner] = row
            channels.update(row["changes"].keys())
        rows[key] = dict(candidate=key, name=definition["name_en"],
                         first=definition["texts_en"]["1.text"], pairs=len(owners),
                         changed=sum(v["changed"] > 0 for v in owners.values()),
                         channels=dict(channels), owners=owners)
    return rows


def scalars(t):
    return isinstance(t, dict) and all(
        isinstance(k, str) and (type(x) is bool or (type(x) in (int, float) and math.isfinite(x)))
        for k, x in t.items())


# These controlled numbers are regression tests of the adapters. The
# observations, including zero responses, are always read from the input.
CONTACT = {
    "A05": {"aloneRelease": (100, 108)}, "A07": {"aimRange": (140, 122)},
    "A13": {"projectile": (0, 30)}, "A15": {"sent": (0, 30)},
    "A16": {"markDamage": (100, 110)}, "A17": {"pathHit": (0, 50)},
    "A18": {"knock": (0, 10)}, "A22": {"shieldEnd": (0, 400), "shieldSecond": (0, 400)},
    "A24": {"revivalHP": (3000, 3000), "revivalShield": (0, 600)},
    "D04": {"addhit": (0, 8)}, "D05": {"counter": (100, 106)},
    "D13": {"drainSelf": (600, 540), "drainShared": (0, 60)},
    "D15": {"sealTeam": (100, 105)}, "D16": {"sealGuard": (1, .85)},
    "D18": {"shieldEnd": (0, 300), "shieldSecond": (0, 300)},
    "D21": {"markDamage": (100, 108)}, "D23": {"pull": (0, 10)},
    "D24": {"eventSpell": (100, 110)}, "D25": {"judgment": (0, 60)},
    "D26": {"eventSpell": (100, 115)},
    "H02": {"movingGuard": (1, .96)}, "H04": {"engagedHit": (100, 110)},
    "H05": {"follow": (0, 20)}, "H14": {"wings6": (0, 6), "wings7": (0, 0), "wings8": (0, 1)},
    "H21": {"flurry": (False, True)}, "H26": {"partnerSpeed": (0, .15), "partnerDuration": (0, 3)},
    "H27": {"partnerShield": (0, 40), "ownerShield": (0, 40)},
    "J01": {"rivalSpeed": (1, .9)}, "J02": {"charged": (1, .95)},
    "J04": {"follow": (0, 5)}, "J08": {"redirectPower": (0, 60)},
    "J09": {"charmDamage": (100, 110)}, "J10": {"charmGuard": (1, .85)},
    "J15": {"originalShield": (0, 5.6)},
    "M08": {"scale": (1, 1.1)}, "M11": {"expiry": (0, 50)},
    "M12": {"weakened": (1, .94)}, "M13": {"relayHP": (1500, 1560)},
    "M22": {"summonHit": (100, 106)}, "M23": {"guarding": (1, .9)},
    "M24": {"protected": (1, .92)}, "M31": {"orb": (0, 20)},
    "M36": {"summonHit": (100, 108)}, "S06": {"addhit": (0, 10)},
    "S13": {"consumed": (0, 25)}, "S14": {"bleed.dmg": (100, 105), "bleed.dur": (4, 2),
                                            "bleed.tickInterval": (1, .5)},
    "S15": {"eventSpell": (100, 140)},
    "S16": {"block2": (500, 500), "block3": (500, 100), "block4": (500, 500),
            "linkActive": (500, 100), "linkAgain": (500, 500)},
    "S18": {"guarded": (1, .9)}, "S19": {"pull": (0, 8)},
    "S20": {"pathHit": (0, 40)}, "S21": {"eventSpell": (100, 125)},
    "S22": {"returnHealth": (2000, 2150)}, "S23": {"guarded": (1, .85)},
    "S24": {"eventSpell": (100, 110)}, "S27": {"guarded": (1, .92)},
    "W06": {"personalLoss": (0, 12), "transit": (100, 88)},
    "W10": {"emergency": (0, 500)}, "W13": {"protection": (1, .9)},
    "W14": {"projectile": (0, 15)}, "W16": {"spread": (0, 10)},
    "W20": {"oath": (2000, 2200)}, "W21": {"burn": (0, 5)},
    "W24": {"extra": (0, 30)}, "W26": {"sharedGuard": (0, 200)},
    "W28": {"leftOver": (0, .6)}, "W29": {"fraction2": (0, .2), "intact1": (False, True)},
}


def validate(c, data, catalog):
    rows = data["awakening_responses"]
    result = data["awakening_deltas"]
    c.check("response", "owners", sorted(rows), sorted(catalog["awakening_owners"]))
    c.check("response", "choices", sorted(result), sorted(catalog["awakenings"]))
    c.check("response", "total", sum(len(v) for v in rows.values()), 699)
    for owner, choices in rows.items():
        c.check("response", owner, sorted(choices), sorted(catalog["awakening_owners"][owner]["candidates"]))
        for key, pair in choices.items():
            tag = owner + "/" + key
            c.check("response", tag + "/cases", sorted(pair), ["control", "selected"])
            row = result[key]["owners"][owner]
            c.check("response", tag + "/contrast", row, match(
                data["awakening_effects"][owner][key], pair, data["awakening_delivery"].get(key)))
            # Strict coverage on this build. If a new build removes a response,
            # preserve the raw pair in review and investigate the changed input.
            c.check("response", tag + "/observed", row["changed"] > 0, True)
            for i, name in enumerate(("control", "selected")):
                arm = pair[name]
                path = tag + "/" + name
                c.fields("response", path, arm, dict(actor=owner, level=i, stage=i, has=bool(i), seed=781))
                c.check("response", path + "/skill", arm.get("skill"), row["skill"])
                c.check("response", path + "/draws", type(arm["randomCalls"]) is int and arm["randomCalls"] > 0, True)
                c.check("response", path + "/calls", all(v > 0 and re.fullmatch(
                    r"[A-Za-z0-9]+/(has|level|param|value)", k) for k, v in arm["reads"].items()), True)
                c.check("response", path + "/runtime", scalars(arm["runtime"]), True)
                c.check("response", path + "/prefix", all(k.startswith("runtime.") for k in arm["runtime"]), True)
                v = arm["values"]
                c.check("response", path + "/values", scalars(v) and len(v) >= 80, True)
                c.fields("contact", path, v, {k: numbers[i] for k, numbers in CONTACT.get(key, {}).items()})
                if key == "A11":
                    c.check("contact", path, v["projectile"], i * {"A01": 30, "A03": 25.5, "A07": 18}[owner])
                if key == "D14":
                    for n in (15, 45, 105, 135):
                        d = (n - 10*i)**2
                        c.fields("contact", path, v, {"native"+str(n): d, "squared"+str(n): d, "angled"+str(n): d+2500})
                if key == "D06":
                    for n in (499, 500, 501, 1000):
                        expected = 1 - .1*i*(n >= 500)
                        for prefix in ("impact", "bare", "tagged", "sum", "half", "first", "changed"):
                            c.check("contact", path+"/"+prefix+str(n), v[prefix+str(n)], expected)
                        c.check("contact", path+"/single"+str(n), v["single"+str(n)], 1 - .1*i*(n >= 1000))
                if key == "W04":
                    c.fields("contact", path, v, {"hitAt40": 100 + 10*i, "hitAt40.01": 100})
                if key == "W11":
                    c.fields("contact", path, v, {"guardAt40": 1 - .1*i, "guardAt40.01": 1})
                for channel in ("native", "diagonal"):
                    expected = key in IN_BATTLE if channel == "native" else key == "S12"
                    c.check("contact", path + "/" + channel, channel in arm, expected)
                    if not expected:
                        continue
                    native = arm[channel]
                    prefix = path + "/" + channel
                    values = native["outcomes"]
                    c.check("contact", prefix + "/scalars", scalars(values), True)
                    c.check("contact", prefix + "/seed", native["seed"], 781)
                    c.check("contact", prefix + "/events", sorted(native["first"]), sorted(native["observed"]))
                    c.check("contact", prefix + "/timestamps", 1 <= native["updates"] <= 1150 and all(
                        1 <= v <= native["updates"] and native["observed"][k] >= 1 for k, v in native["first"].items()), True)
                    if key == "D19":
                        c.check("contact", prefix + "/delay", values["delay"], native["first"]["second"] - native["first"]["primary"])
                        c.check("contact", prefix + "/immediate", values["delay"] == 0, bool(i))
                    elif key == "S12":
                        c.check("contact", prefix + "/request", values["firstRequest"] in (0, i*8), True)
                    else:
                        c.fields("contact", prefix, values, {
                            "A23": {"firstRequest": i*50, "strikes": 1+i},
                            "H17": {"firstRequest": i*50},
                            "M27": {"maxHP": 170 + 1000*i},
                            "M28": {"fireball": 50*i, "maxHP": 170},
                        }[key])
    validate_delivery(c, data)
    validate_rain(c, data)
    for key, record in result.items():
        c.check("response", key + "/all", record["changed"], record["pairs"])
        c.check("response", key + "/owners", sorted(record["owners"]), sorted(o for o in rows if key in rows[o]))


# Regression anchors for the controlled cast scene. Counts outside these
# boundaries can vary, particularly for repeated casts or moving projectiles.
DELIVERY = {
    "A19": {"firstDamage": (140, 115)},
    "A20": {"firstDamage": (60, 65), "baseTargets": (4, 1), "released": (5, 5)},
    "A21": {"firstDamage": (60, 63), "fall": (.55, .55/1.2), "gap": (.16, .16/1.2)},
    "A26": {"firstDamage": (300, 390)},
    "D20": {"duration": (3, 3.5)},
    "D22": {"firstDamage": (180, 220)},
    "D27": {},
    "H16": {"firstDamage": (160, 160), "targets": (4, 5)},
    "H18": {"charge": (4, 2), "aspd": (.25, .12)},
    "H23": {"stored": (300, 300), "heals": (3, 1), "healing": (300, 330)},
    "H24": {"cage": (750, 1000)},
    "H25": {"firstDamage": (140, 110), "burstHits": (2, 3)},
    "M32": {"firstDamage": (180, 220), "heals": (2, 1)},
    "M33": {"copies": (2, 1), "ratio": (.8, 1.2), "slots": (2, 1)},
    "M34": {"cooldown": (9, 8), "beganOnFirstUpdate": (False, True)},
    "M35": {"cooldown": (8, 7), "refilledBy123": (False, True), "requested": (2, 2)},
    "S17": {"firstDamage": (150, 190), "burstHits": (2, 1)},
    "S26": {"firstDamage": (130, 160)},
    "W19": {"shared": (2000, 2100), "members": (3, 4)},
    "W23": {"firstTarget": (9, 1)},
    "W27": {"firstDamage": (300, 340)},
    "W30": {"swords": (3, 4)},
}


def validate_delivery(c, data):
    source = data["awakening_delivery"]
    c.check("dispatch", "keys", sorted(source), sorted(DELIVERY))
    for key, pair in source.items():
        rec = data["awakening_deltas"][key]
        c.check("dispatch", key+"/arms", sorted(pair), ["control", "selected"])
        c.check("dispatch", key+"/owner", rec["pairs"], 1)
        owner, = rec["owners"]
        effect = rec["owners"][owner]
        c.check("dispatch", key+"/contrast", "delivery" in effect["changes"], True)
        for i, arm in enumerate(("control", "selected")):
            tag, row = key+"/"+arm, pair[arm]
            c.fields("dispatch", tag, row, dict(seed=781, owner=owner, level=i, stage=i, skill=effect["skill"]))
            first, counts, end = row["first"], row["events"], row["updates"]
            z = row["outcomes"]
            c.check("dispatch", tag+"/events", sorted(first), sorted(counts))
            c.check("dispatch", tag+"/orders", 1 <= end <= 520 and all(
                1 <= first[k] <= end and type(n) is int and n >= 1 for k, n in counts.items()), True)
            c.check("dispatch", tag+"/values", scalars(z), True)
            c.fields("dispatch", tag, z, {name: levels[i] for name, levels in DELIVERY[key].items()})
            hits, heals = sequence(row["hits"]), sequence(row["heals"])
            for name, events, upper in (("hit", hits, 9), ("heal", heals, 4)):
                path = tag + "/" + name
                c.check("dispatch", path+"/size", counts.get(name, 0), len(events))
                c.check("dispatch", path+"/onset", first.get(name), events[0]["tick"] if events else None)
                c.check("dispatch", path+"/entries", all(
                    1 <= ev["id"] <= upper and 1 <= ev["tick"] <= end and ev["amount"] > 0 for ev in events), True)
                ticks = [ev["tick"] for ev in events]
                c.check("dispatch", path+"/order", ticks, sorted(ticks))
            opening = [e for e in hits if e["tick"] == first.get("hit")]
            c.fields("dispatch", tag, z, dict(
                hits=len(hits), heals=len(heals), damage=math.fsum(v["amount"] for v in hits),
                healing=math.fsum(v["amount"] for v in heals), targets=len({v["id"] for v in hits}),
                firstDamage=hits[0]["amount"] if hits else 0, firstTarget=hits[0]["id"] if hits else 0,
                burstHits=len(opening), firstBurst=math.fsum(v["amount"] for v in opening)))
            if key == "M34":
                c.check("dispatch", tag+"/copy", first["charge"], 1 if i else 11)
            elif key == "M35":
                c.check("dispatch", tag+"/vacancy", first["refill"] <= 123, bool(i))
            elif key == "M33":
                c.check("dispatch", tag+"/copies", counts["charge"], z["copies"])
            elif key == "H23":
                c.check("dispatch", tag+"/recipient", [e["id"] for e in heals], [4] if i else [4, 3, 2])
        if key == "D27":
            x, y = (pair[k]["outcomes"] for k in ("control", "selected"))
            c.check("dispatch", key+"/radius", y["openingRadius"], x["openingRadius"]*1.05)


def rain_summary(source):
    """Keep a failure to launch distinct from misses after launch."""
    def one(x):
        arrows = sequence(x["arrows"])
        hits = sequence(x["hits"])
        return dict(start=x.get("started"), cast=x.get("cast"), launched=x["launched"],
                    landed=sum("land" in v for v in arrows),
                    connection="".join("+" if v.get("struck") else "-" if "land" in v else "?" for v in arrows),
                    assigned=[v.get("initial") for v in arrows], targeted=[v.get("target") for v in arrows],
                    hits=len(hits), targets=len({v["target"] for v in hits}),
                    retargets=x["retarget"], damage=x["sum"])
    rows = {}
    for label, pair in sorted(source.items()):
        x = pair["control"]
        a, b = (one(pair[k]) for k in ("control", "selected"))
        rows[label] = dict(near=x["inside"], immune=x["immune"], spacing=x["spacing"], released=x["free"],
                           control=a, selected=b, difference=b["damage"]-a["damage"])
    return rows


def validate_rain(c, data):
    trials = data["arrow_rain"]
    keys = [f"{n}/{i}/{dx}/{m}" for n in (1, 3, 9) for i in ("false", "true")
            for dx in (6, 18) for m in ("fixed", "released")]
    c.check("rain", "grid", sorted(trials), sorted(keys))
    c.check("rain", "summary", data["arrow_conditions"], rain_summary(trials))
    for label, pair in trials.items():
        near, immune, spacing, mode = label.split("/")
        c.check("rain", label, sorted(pair), ["control", "selected"])
        for i, arm in enumerate(("control", "selected")):
            tag = label + "/" + arm
            x = pair[arm]
            c.fields("rain", tag, x, dict(inside=int(near), immune=immune=="true", spacing=int(spacing),
                                          free=mode=="released", seed=781, level=i, stage=i, owner="A07"))
            arrows, calls, hits = (sequence(x[k]) for k in ("arrows", "calls", "hits"))
            c.check("rain", tag+"/count", len(arrows), x["launched"])
            c.check("rain", tag+"/sum", sum(y["damage"] for y in hits), x["sum"])
            c.check("rain", tag+"/strikes", calls, [y["land"] for y in arrows if y.get("struck")])
            c.check("rain", tag+"/damage", [y["at"] for y in hits], calls)
            c.check("rain", tag+"/targets", [y["target"] for y in hits],
                    [y["target"] for y in arrows if y.get("struck")])
            c.check("rain", tag+"/amount", [y["damage"] for y in hits], [60+5*i]*len(hits))
            c.fields("rain", tag, x, dict(launched=5, cap=1 if i else 4, fall=.55, gap=.16))
            c.check("rain", tag+"/release", 0 < x.get("started", 0) <= x.get("cast", 0) <= x["elapsed"] <= 410, True)
            for j, arrow in enumerate(arrows, 1):
                path = tag + "/" + str(j)
                c.check("rain", path+"/id", arrow["index"], j)
                c.check("rain", path+"/times",
                        x["cast"] <= arrow.get("aim", 0) <= arrow.get("land", 0) <= x["elapsed"], True)
                c.check("rain", path+"/aim", 1 <= arrow["initial"] <= int(near), True)
                c.check("rain", path+"/target", arrow.get("lost") or 1 <= arrow["target"] <= int(near), True)
            if near == "1" and mode == "fixed":
                c.check("rain", tag+"/single", len(hits), 5 if immune == "true" else 1)
