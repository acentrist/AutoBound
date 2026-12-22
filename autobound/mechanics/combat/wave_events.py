"""Independent Stage 1 checks for threat previews, entry, breaches and overtime."""
from __future__ import annotations

from math import floor

from autobound.mechanics import rules


def validate(c, d):
    c.check("capacity", "states", len(d["core_capacity"]), 11)
    for i, row in enumerate(d["core_capacity"]):
        c.fields("capacity", i, row, dict(count=i, used=i, limit=8, full=i >= 8,
                 button="capacity" if i >= 8 else "normal"))
    c.check("sudden_death", "series", len(d["sudden_death"]), 1000)
    for i, row in enumerate(d["sudden_death"], 1):
        c.fields("sudden_death", i, row, rules.threat(i, row["enemies"], d["enemies"]))
    for w, row in d["wave_entry"].items():
        n = row["start"]
        tick = 340 if int(w) % 10 == 5 else 1
        c.fields("wave_entry", w, row, dict(enter=tick, clock=tick*.95/60,
                 mode="spin" if w == "1" else "battle"))
        calls = ["noteSpawn"]*n+["decorateWave"]
        if w == "1":
            calls.extend(["onEnemyDeath", "b.endBattle"])
            c.check("wave_entry", w+"/wait", row["trace"][-1]["t"]-row["trace"][-2]["t"], 47)
        c.check("wave_entry", w+"/events", [x["k"] for x in row["trace"]], calls)
    for w, row in d["wave_ledger"].items():
        c.fields("wave_ledger", w, row, dict(blank=0, count=3, once=16, twice=28, fresh=28, reset=0, newCount=1))
        for i, p in enumerate(row["values"]):
            amount = rules.progress(p["x"], row["mobs"])
            c.fields("wave_ledger", f"{w}/{i}", p, dict(p=amount, dead=amount,
                     max=rules.progress(p["x"], [200, 200, 300])))
        for r in row["gold"]:
            c.fields("wave_ledger", w+"/"+str(r["value"]), r, dict(after=0, first=max(0, floor(r["value"])), second=0))
    for key, group in d["wave_results"].items():
        w = int(key)
        door = w >= 40 and w % 10 == 0
        depth = w//10-3 if door else None
        for value, row in group.items():
            n = int(value)
            path = key+"/"+value
            c.fields("wave_results", path, row, dict(depth=depth, after=None, again=None, offerDepth=depth,
                     chosenDepth=depth, choices=3 if door else None))
            c.fields("wave_results", path+"/payload", row["payload"],
                     dict(coins=n, gold=n, essence=n, waveId=w, victory=True))
    overtime(c, d)
    breaches(c, d)


def overtime(c, d):
    for w, records in d["overtime"].items():
        for mode, series in records.items():
            for v in series:
                expected = rules.overtime(int(w), v["t"], endless=mode != "absent",
                                          battle=mode not in ("spin", "pause"))
                c.fields("overtime", f'{w}/{mode}/{v["t"]}', v, dict(enabled=mode != "absent", **expected))
    for w, tests in d["overtime_hits"].items():
        for trial in tests:
            key = f'{w}/{trial["t"]}'
            pre = trial["pre"]
            c.fields("overtime_hits", key, pre, dict(hp=23, dmg=9, maxhp=70))
            c.check("overtime_hits", key+"/unramped", trial["unramped"], rules.overtime(int(w), trial["t"])["unramped"])
            hp = pre["hp"]
            heal = 0
            for h in trial["hits"]:
                bounds = rules.overtime(int(w), h["dt"])
                m = bounds["mul"]
                taken = min(hp, floor(m*trial["enemy"]["dmg"]+.5)) if h["taken"] else 0
                damage = floor(m*pre["dmg"]+.5) if h["damage"] else 0
                next_heal = 25*bounds["heal"] if taken and taken < hp and not heal else 0
                hp += next_heal-taken
                heal += next_heal
                c.fields("overtime_hits", key+"/"+str(h["j"]), h, dict(heal=heal, hp=hp, taken=taken,
                         loss=taken-next_heal, damage=damage, meter=pre["dmg"] if damage else 0))
            c.check("overtime_hits", key+"/termination", hp <= 0 or len(trial["hits"]) == 5, True)


def breached(wave, n, hp=7, shield=False, guarantee=False):
    """Detached empty-roster fixture. No campaign game-over handler runs here."""
    sudden = wave % 5 == 0
    free = n > 0 and wave <= 4 and not shield
    damage = 0 if sudden else n-int(free)
    return dict(baseHP=0 if sudden else hp-damage, _earlyBaseShieldUsed=shield or free,
                _comebackGuaranteedSpinUsed=guarantee or damage > 0,
                _comebackGuaranteedSpinPending=not guarantee and damage > 0, mode="spin")


def breaches(c, d):
    c.check("breaches", "thresholds", len(d["breach_upgrades"]), 48)
    for i, row in enumerate(d["breach_upgrades"]):
        saved = row["shield"] and row["wave"] <= 4
        c.check("breaches", f"hp/{i}", row["initial"], 5+row["hpBonus"])
        c.fields("breaches", f"gated/{i}", row["after"],
                 dict(baseHP=row["initial"]-2+saved, _earlyBaseShieldUsed=saved, mode="spin",
                      _comebackGuaranteedSpinUsed=row["lever"], _comebackGuaranteedSpinPending=row["lever"]))

    def check(w, key, row):
        expected = breached(w, row["count"], row["initial"], row["shield"], row["guarantee"])
        c.fields("breaches", key, row["finish"], expected)
        c.check("breaches", key+"/buffer", row["log"][-1]["buffer"], 0)
        if w % 5 == 0:
            c.check("breaches", key+"/end", row["last"]+1, 158)
    for name, size in (("breach_counts", 7), ("breach_flags", 144)):
        for w, rows in d[name].items():
            c.check("breaches", name+"/"+w+"/rows", len(rows), size)
            for j, row in enumerate(rows, 1):
                key = f"{name}/{w}/{j}"
                if size == 7:
                    c.check("breaches", key+"/count", row["count"], j)
                check(int(w), key, row)
    c.check("breaches", "empty", len(d["empty_roster"]), 41)
    for w, row in enumerate(d["empty_roster"], 1):
        check(w, f"empty/{w}", row)
    for start, rows in d["consecutive_breaches"].items():
        previous = dict(baseHP=7, _earlyBaseShieldUsed=False, _comebackGuaranteedSpinUsed=False,
                        _comebackGuaranteedSpinPending=False)
        for w, row in enumerate(rows, 1):
            path = f"sequence/{start}/{w}"
            c.fields("breaches", path, row, dict(ok=True, w=w))
            c.fields("breaches", path+"/before", row["pre"], previous)
            previous = breached(w, row["n"], previous["baseHP"], previous["_earlyBaseShieldUsed"],
                                previous["_comebackGuaranteedSpinUsed"])
            c.fields("breaches", path+"/after", row["post"], previous)
            del previous["mode"]
            previous["_comebackGuaranteedSpinPending"] = False
