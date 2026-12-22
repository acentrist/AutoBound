"""Natural Poison applications against one stationary target on the Stage 1 fixture."""
from __future__ import annotations

from math import ceil, floor


def fraction(level):
    if level not in range(1, 6):
        raise ValueError("Poison levels are 1 through 5")
    return (10+level*2)/1000


def pulse(cap, wave, level):
    """Damage sent to the modifier in these fixtures, before other sources of mitigation."""
    if cap <= 0 or wave < 1:
        raise ValueError("Expected a positive HP cap and wave")
    return floor(cap * fraction(level) * 1.036**-max(wave-150, 0) + .5)


def duration(level, boss):
    fraction(level)
    return (2, 2.5, 3, 4, 5)[level-1] / (2 if boss else 1)


def timeline(first, seconds, refresh=None, extended=None):
    """The status timer advanced by 19/1200 s per measured 1/60 s update."""
    if first < 1 or seconds <= 0:
        raise ValueError("Expected a positive start and duration")
    end = first+ceil(seconds*1200/19)
    if refresh is not None:
        if not first < refresh < end or extended is None or extended <= 0:
            raise ValueError("Refresh must occur on an active status")
        end = refresh+ceil(extended*1200/19)
    return end, [first+ceil(i*600/19) for i in range(1, (end-first)*19//600+1)]


def replaced(row):
    return row.get("second", {}).get("owner") == 2


def normalize(data):
    out = {}
    for key, samples in data["poison_pulses"].items():
        w, lv, other, delay = map(int, key.split("/"))
        for r in samples:
            if r["pulses"] == {}:
                r["pulses"] = []
            if r["hosts"] == {}:
                r["hosts"] = []
        starts = [r for r in samples if r.get("at")]
        converted = [r for r in samples if replaced(r)]
        first = starts[0] if starts else samples[0]
        next_values = [x["amount"] for r in converted for x in r["pulses"] if x["tick"] > r["later"]]
        out[key] = dict(wave=w, level=lv, next_level=other, delay=delay, cap=first["cap"],
                        scale=first["scale"], trials=len(samples), applications=len(starts),
                        replaced=len(converted), retained=sum(r.get("second", {}).get("owner")==1 for r in starts),
                        first_amount=pulse(first["cap"], w, lv), next_amount=next_values[0] if next_values else None,
                        observed_pulses=sum(len(r["pulses"]) for r in samples))
    data["poison_rules"] = out


def validate(c, data, catalog):
    levels = catalog["imprints"]["poison"]["levels"]
    for lv, r in enumerate(levels, 1):
        c.fields("poison", str(lv), r["stats"], dict(duration=duration(lv, False), chance=.25,
                 tickInterval=.5, maxHPFrac=fraction(lv), maxStacks=1))
    groups = data["poison_pulses"]
    expected = {f"{w}/{lv}/0/0" for lv in range(1, 6) for w in (1, 100, 150, 200, 250, 300, 500)}
    expected.update(f"{w}/{i}/{j}/13" for w in (1, 100) for i in range(1, 6) for j in range(1, 6))
    expected.update(f"{w}/{i}/{j}/37" for w in (100, 200) for i in (1, 5) for j in (1, 5))
    c.check("poison", "cases", sorted(groups), sorted(expected))
    for key, samples in groups.items():
        w, lv, other, delay = map(int, key.split("/"))
        stats = data["poison_rules"][key]
        c.check("poison", key+"/observed", stats["applications"] > 0, True)
        c.check("poison", key+"/refresh", bool(stats["replaced"]), bool(other))
        if other:
            c.check("poison", key+"/branches", stats["retained"]+stats["replaced"], stats["applications"])
        c.check("poison", key+"/retained", len(samples) == 5 if not other else 6 <= len(samples) <= 48, True)
        for j, r in enumerate(samples):
            name = f"{key}/{j}"
            c.fields("poison", name, r, dict(wave=w, lv=lv, other=other, delay=delay, boss=w>1,
                     seed=119+31*(j+1), scale=data["waves"][w-1]["poison"]))
            if not r.get("at"):
                c.check("poison", name+"/empty", r["pulses"], [])
                continue
            d1 = duration(lv, r["boss"])
            c.fields("poison", name+"/first", r["first"],
                     dict(dur=d1, timer=0, owner=1, stacks=1, maxHPFrac=fraction(lv)))
            swap = replaced(r)
            if r.get("second"):
                second = r["second"]
                delta = (r["later"]-r["at"])*19/1200
                c.fields("poison", name+"/second", second, dict(owner=1+int(swap), stacks=1, timer=delta%.5,
                         dur=duration(other, r["boss"]) if swap else d1-delta,
                         maxHPFrac=fraction(other if swap else lv)))
                c.check("poison", name+"/contacts", r["contacts"], 1)
            end, hits = timeline(r["at"], d1, r["later"] if swap else None,
                                 duration(other, r["boss"]) if swap else None)
            c.check("poison", name+"/expired", r.get("stop"), end)
            c.check("poison", name+"/hits", [x["tick"] for x in r["pulses"]], hits)
            for i, x in enumerate(r["pulses"]):
                active = other if swap and x["tick"] > r["later"] else lv
                amount = pulse(r["cap"], w, active)
                c.fields("poison_tick", f"{name}/{i}", x, dict(amount=amount, loss=amount))
        if stats["next_amount"] is not None:
            c.check("poison", key+"/after", stats["next_amount"], pulse(stats["cap"], w, other))
