"""Checks for Stage 1 team composition, enemy modifiers and machine actions."""
from __future__ import annotations

from itertools import combinations, product
from math import floor

from autobound.mechanics import rules


def teams(c, d, catalog):
    factions = catalog["factions"]
    c.check("join", "faction_teams", sorted(d["faction_teams"]), sorted(factions))
    for name, record in d["faction_teams"].items():
        spec = factions[name]
        for mode in ("duplicate", "distinct"):
            c.check("team", name+"/"+mode, len(record[mode]), len(record["ids"]))
            for n, row in enumerate(record[mode], 1):
                path = f"{name}/{mode}/{n}"
                count = n if mode == "distinct" else 1
                tier = sum(count >= k for k in spec["thresholds"])
                value = spec["values"][tier-1] if tier else 0
                synergy = dict(count=count)
                if tier:
                    synergy.update(value=value, tierIndex=tier, required=spec["thresholds"][tier-1])
                c.fields("team", path, row, dict(total=n, count=count, synergy=synergy, owner=record["ids"][0],
                         basic=100, skill=100+(value if name == "arcane" else 0),
                         healing=1+(value/100 if name == "holy" else 0)))
                if name == "abyss":
                    c.fields("team", path, row, {"first": 1, "next": 1+value/100, "time": 5 if tier else 0})
                if name == "empire":
                    shield = floor(row["maxhp"]*value/100+.5)
                    left = max(0, shield-10)
                    c.fields("team", path, row, dict(shield=shield or None, left=left or None,
                             absorbed=[max(0, 10-shield), min(10, shield)], overflow=[1000-left, left]))
                if name == "forest":
                    for i, sample in enumerate(row["forest"]):
                        gain = floor(row["maxhp"]*value/100+.5) if i == 1 else 0
                        c.fields("team", path+f"/{i}", sample, dict(out=gain, after=sample["before"]+gain))
                if name == "undead":
                    for i, multiplier in enumerate(row["aura"]):
                        c.check("team", path+f"/{i}", multiplier, 1+min(10, i)*value/100)
                if name == "tribe":
                    c.fields("team", path, row, dict(aspd=value/100 or None, weakened=value/200 or None))
                if name == "engineer":
                    c.check("team", path+"/gear", row["gear"], [[0, 0], [1, 0, 1], [1, 1, 1]][tier])
                if name == "outlaw":
                    for hp, amount in row["hits"].items():
                        c.check("team", path+"/"+hp, amount, 100+(value if int(hp) <= 400 else 0))

    for total, samples in d["miracle"].items():
        n = int(total)
        rate = factions["celestial"]["values"][n-2]/100
        for i, trial in enumerate(samples):
            path = f"{total}/{i}"
            c.check("miracle", path+"/seraph", "A09" in trial["ids"], False)
            if trial["used"]:
                c.check("miracle", path+"/count", len(trial["returned"]), n-1)
                for j, ally in trial["returned"].items():
                    c.fields("miracle", path+"/"+j, ally, dict(alive=True, hp=round(ally["maxhp"]*rate)))
                    c.check("miracle", path+"/delay", ally["tick"]-trial["tick"], 138)
        c.check("miracle", total+"/activation", any(v["used"] for v in samples), True)


def bosses(c, d, catalog):
    effect = catalog["imprints"]["majesty"]["levels"][4]["stats"]
    for key, block in d["boss_combat"].items():
        base = block["none"]["start"]
        boss = key != "Goblin"
        c.check("boss", key+"/class", bool(base.get("isBoss")), boss)
        c.check("boss", key+"/majesty", block["majesty"]["lowestMax"],
                floor(base["maxhp"]*(1-effect["hpDebuff"])+.5))
        c.check("boss", key+"/attack", block["majesty"]["after"]["dmg"],
                floor(base["dmg"]*(1-effect["atkDebuff"])+.5))
        for name, trial in block.items():
            path = key+"/"+name
            if "chill" in trial:
                c.fields("boss", path+"/chill", trial["chill"], dict(dur=2, slowFrac=.225 if boss else .45))
            if "poison" in trial:
                c.fields("boss", path+"/poison", trial["poison"], dict(dur=2.5 if boss else 5, maxHPFrac=.02))
            if key.startswith("wave"):
                wave = int(key[4:])
                c.fields("boss", path, trial, dict(wave=wave, poisonScale=d["waves"][wave-1]["poison"]))
                c.fields("boss", path+"/gate", trial["gate"], dict(gatekeeper=True, step=d["waves"][wave-1]["bossStep"]))
                c.check("boss", path+"/kinds", sorted(trial["elite"]["kinds"]), ["berserk", "charger", "ironclad"])


def tribes(c, d, catalog):
    endless = catalog["endless"]
    types = endless["TRIBE_TRAITS"]
    target = sorted(x+"|"+y for x, y in product(types, repeat=2))
    c.check("join", "tribes", sorted(d["tribe_effects"]), target)
    for key, t in d["tribe_effects"].items():
        active = list(dict.fromkeys(key.split("|")))
        wave = rules.wave(151, active, endless)
        c.fields("tribe", key, t, dict(active=active, raw=key.split("|"), hp=wave["enemyHp"], attack=wave["enemyAttack"]))
        for k, actual in t["sums"].items():
            c.check("tribe", key+"/"+k, actual, sum(types[a].get(k, 0) for a in active))
        c.check("tribe", key+"/rate", t["attackRate"], 1+t["sums"]["aspd"])
        for flag, samples in t["hits"].items():
            c.check("tribe", key+"/"+flag+"/count", len(samples), 12)
            dot = flag in {"dot", "burn", "bleed", "indirect", "reflected", "poison", "damageOverTime"}
            for i, sample in enumerate(samples):
                name = "dotTaken" if dot else ("meleeTaken" if i < 6 else "rangedTaken")
                c.check("tribe", f"{key}/{flag}/{i}", sample, 100*(1+t["sums"][name]))

    for depth, row in enumerate(d["door_choices"], 1):
        offered = row["offer"]["doors"]
        c.check("doors", f"{depth}/count", len(offered), 3)
        c.check("doors", f"{depth}/picks", row["picks"], rules.depth(depth)["picks"])
        c.check("doors", f"{depth}/clamp", row["invalid"], [offered[0], offered[2], offered[2]])
        for j, v in enumerate(row["choices"]):
            choice = offered[j]
            a, b = choice["body"], choice["gear"]
            c.fields("doors", f"{depth}/{j}", v, dict(selected=choice, body=a, gear=b, encoded=a+"|"+b,
                     repeatAllowed=False, tribes=list(dict.fromkeys([a, b]))))
            c.check("doors", f"{depth}/{j}/reward", choice["reward"] in endless["DOOR_REWARDS"], True)

def elites(c, d, catalog):
    table = d["elite_effects"]
    ids = sorted(catalog["elites"])
    c.check("join", "elite", sorted(table["single"]), ids)
    c.check("join", "elite pairs", sorted(table["pairs"]), sorted(a+"+"+b for a, b in combinations(ids, 2)))

    def test(label, keys, hp, v):
        incoming = 40 if "charger" in keys else 20
        expected = min(1000, hp+int((incoming+20)*.3)) if "vampire" in keys else hp
        regen = "regen" in keys
        enraged = "berserk" in keys and expected <= 500
        indirect = 100 if "statue" in keys else 300
        direct = min(indirect, 180) if "ironclad" in keys else indirect
        c.fields("elite", label, v, dict(dot=indirect, incoming=incoming, again=20, hp0=expected,
                 hp19=expected, hp20=min(1000, expected+4*regen), hp30=min(1000, expected+44*regen),
                 rate=1.4 if enraged else 1, attack=80 if enraged else 50, gold=25 if "gilt" in keys else 0,
                 goldAgain=0))
        for name in ("first", "next"):
            allowed = {0} if name == "first" and "wraith" in keys else {direct}
            if "shade" in keys:
                allowed.add(0)
            hit = d["shade_hits"][label] if "shade" in keys else v
            c.check("elite", label+"/"+name, hit[name] in allowed, True)
        c.check("elite", label+"/spawn", len(v["children"]), 2 if "splitter" in keys else 0)
        for child in v["children"]:
            c.fields("elite", label+"/child", child, dict(endlessSplitChild=True, hp=250, maxhp=250))
        if "frost" in keys:
            c.fields("elite", label+"/slow", v["slow"], dict(dur=2, slowFrac=.2))
        if "venom" in keys:
            c.check("elite", label+"/poison", v["poison"]["n"], 2)
            c.check("elite", label+"/dps", v["poison"]["first"]["dps"], incoming*.2)

    test("none", set(), 500, table["control"])
    for key, block in table["single"].items():
        for h, v in block.items():
            test(key+"/"+h, {key}, int(h), v)
    for key, v in table["pairs"].items():
        test(key, set(key.split("+")), 500, v)
    for h, v in table["gates"].items():
        test("gate/"+h, {"ironclad", "berserk", "charger"}, int(h), v)
    for flag, n in d["shade_trials"].items():
        c.check("shade", flag+"/mass", n["hit"]+n["miss"], n["trials"])
        if flag != "directDamage":
            c.check("shade", flag+"/dot", n["miss"], 0)


def bulk(c, d, catalog):
    rule = d["mass_order"]
    c.check("mass_order", "priority", rule["ranks"], {k: i for i, k in enumerate(rules.BULK_ORDER, 1)})
    c.fields("mass_order", "constants", rule["constants"],
             dict(FASTEST_STEP=.28, FIRST_STEP=.5, HOLD_DELAY=.45, SPEEDUP=.92, VEIL_SECONDS=.45))
    c.check("mass_order", "self", rule["self"], False)
    for kind, cases in rule["flags"].items():
        excluded = kind in {"isGuardianGolem", "isShadowMinion", "_camelProxy", "_camelSeated", "spawnHold"}
        c.check("mass_order", kind, cases, [True, not excluded and kind != "absorbLocked"]+[not excluded]*3)
    c.check("mass_order", "size", len(rule["groups"]), 96)
    for j, group in enumerate(rule["groups"]):
        c.check("mass_order", j, len(group["orders"]), len(group["units"])+1)
        for sel, order in enumerate(group["orders"]):
            c.check("mass_order", f"{j}/{sel}", order, rules.bulk_order(group["units"], sel))
    for case, row in d["mass_sequence"].items():
        initial = row["initial"]
        levels = {v["id"]: v["level"] for v in initial["imprints"]}
        enabled = len(levels) == 5
        donors = [x for x in row["donors"] if not x["locked"]] if enabled else []
        c.fields("mass_sequence", case, row, dict(full=enabled, started=enabled, count=len(donors)))
        if case == "release":
            donors = donors[:1]
        remaining = list(range(1, 11))
        c.check("mass_sequence", case+"/steps", len(row["steps"]), len(donors))
        lv = initial["absorbLV"]
        frames = list(rules.bulk_schedule(len(donors)))
        for i, (v, event, frame) in enumerate(zip(donors, row["steps"], frames)):
            path = f"{case}/{i}"
            key = v["signature"]
            upgrade = key in levels and levels[key] < 5
            if upgrade:
                levels[key] += 1
            gain = rules.absorb_gain(v["absorbLV"], converted_grade=None if upgrade else v["grade"])
            lv += gain
            remaining.remove(v["id"])
            c.fields("mass_sequence", path, event, dict(tick=frame["tick"], count=len(remaining),
                     gain=gain, level=lv, removed=v["id"], imprints=levels.copy()))
            if i+1 < row["count"]:
                c.fields("mass_sequence", path+"/timer", event["hold"], frame["hold"])
        c.check("mass_sequence", case+"/remaining", row["remaining"], remaining)
        c.check("mass_sequence", case+"/final", row["final"]["absorbLV"], lv)
        c.check("mass_sequence", case+"/imprints", {x["id"]: x["level"] for x in row["final"]["imprints"]}, levels)
        if enabled:
            c.check("mass_sequence", case+"/end", row["stopped"], 45 if case == "release" else frames[-1]["tick"])


def upgrades(c, d, catalog):
    tree = d["upgrade_tree"]
    c.check("upgrades", "links", tree["unlocks"], catalog["unlock_links"])
    c.check("upgrades", "requirements", len(tree["requirements"]), 8)
    for name, x in tree["requirements"].items():
        nodes = x["nodes"]
        c.check("upgrades", name+"/unique", len(set(nodes)), len(nodes))
        c.check("upgrades", name+"/required", 0 < x.get("need", len(nodes)) <= len(nodes), True)
    c.check("quest_room", "join", sorted(d["quest_room"]), sorted(catalog["quests"]))
    for key, entry in d["quest_room"].items():
        event = catalog["quests"][key].get("event")
        c.check("quest_room", key+"/event", entry.get("event"), event)
        limited = event in {"rank2", "rank3", "imprint3", "imprint4", "imprint5", "imprints2"}
        c.check("quest_room", key+"/roster", len(entry["rooms"]), 11)
        for n, rows in enumerate(entry["rooms"]):
            expected = [max(cap, n) if limited else "unlimited" for cap in range(11)]
            c.check("quest_room", f"{key}/{n}", rows, expected)


def previews(c, d, catalog):
    c.check("mirror", "boardCount", len(d["mirror_fill"]), 9)
    for code, tests in d["mirror_fill"].items():
        inputs = {(t["rise"], t.get("row"), t["extra"]) for t in tests}
        c.check("mirror", code+"/inputs", inputs == set(product([False, True], [None, 1, 2, 3], range(11))), True)
        for i, t in enumerate(tests):
            key = f"{code}/{i}"
            row = t.get("row")
            query = (code, t["rise"], row, t["extra"], t["mirror"])
            plan, cells, focus = rules.blast_predict(*query)
            live, _, _ = rules.blast_predict(*query, default="?")
            c.check("mirror", key+"/columns", sorted(t["mirror"].values()), ["D", "M"])
            c.fields("mirror", key, t, dict(available=False, cached=True, draws=2, plan=plan, targets=cells,
                     ok=True, reason="started", spore=focus, again=0,
                     cart=150 if row is None and code.count("W") >= 4 else 0))
            c.fields("mirror", key+"/event", t["event"], dict(resolved=True, rise=t["rise"],
                     removed=len(cells), primaryRemoved=len(cells), selectedCount=len(cells), targetCells=cells))
            c.check("mirror", key+"/slot", len(t["after"]) == 9 and all(
                a == "?" or a == b for a, b in zip(live, t["after"])), True)
    for name, row in d["nudge_preview"].items():
        n = 0 if name in {"off", "stone", "alreadyWon"} else row["n"]
        bonus = n if name in {"rebound", "reboundUp", "doubleCandle"} else 0
        c.fields("preview", name, row, dict(previews=n, again=n, started=n, caught=n,
                 rebound=bonus, seconds=bonus, followed=bonus, reentrant=0))
        c.check("preview", name+"/columns", sum(row["cols"].values()), n)
        c.check("preview", name+"/incoming", sum(row["firsts"].values()), n)
        c.check("preview", name+"/follow", sum(row["extras"].values()), bonus)
        if name not in {"absent", "wrong", "cycle"}:
            c.check("preview", name+"/agreement", row["hits"], n)
            c.check("preview", name+"/wild", row["wild"], row["firsts"].get("Joker", 0))
        for j, trace in enumerate(row["traces"]):
            col = trace["col"]
            step = -1 if name in {"up", "reboundUp"} else 1
            board = "WWAAMWHDW"
            for part in ("first", "second") if bonus else ("first",):
                event = trace[part]
                incoming = event["incoming"].replace("Joker", "J")
                positions = list(board[col-1::3])
                if name == "cycle":
                    c.check("preview", name+str(j)+"/cycle", incoming, positions[-1])
                shifted = (positions[1:]+[incoming]) if step == -1 else ([incoming]+positions[:-1])
                new = list(board)
                new[col-1::3] = shifted
                board = "".join(new)
                c.fields("preview", f"{name}/{j}/{part}", event, dict(grid=board, col=col, spent=part == "first"))


def machines(c, d, catalog):
    for code, rows in d["blast_actions"].items():
        n = code.count("W")
        jackpot = rules.evaluate(code)[1]
        for mode, row in rows.items():
            key = code+"/"+mode
            can = n >= 5 if mode == "burstberry" else not jackpot and (
                mode == "row" or n >= (3 if mode == "keg" else 2))
            c.fields("blast_action", key, row, dict(count=n, jackpot=jackpot, berry=n >= 5, can=n >= 2, started=can))
            if can:
                c.fields("blast_action", key+"/event", row["event"], dict(resolved=True, waveId=41))
                c.fields("blast_action", key, row, dict(cart=150 if n >= 4 and mode != "row" else 0, repeatCart=0))
                if mode != "row":
                    c.check("blast_action", key+"/spore", row.get("next"), None if mode in {"keg", "burstberry"} else "W")

    rows = d["hot_rows"]
    c.check("hot_rows", "count", len(rows), 7**3)
    for symbols in product("WAMSDHJ", repeat=3):
        row = "".join(symbols)
        targets = row.replace("J", "")
        active = len(targets) >= 2
        first = targets[:1] or "W"
        c.check("hot_rows", row+"/count", len(rows[row]), 3)
        for i, entry in enumerate(rows[row], 1):
            path = row+"/"+str(i)
            c.fields("hot_rows", path, entry, dict(armed=True, select=True, allowed=active,
                     marked=active, started=active, reason="started" if active else "not_blastable"))
            passed = (first, "A" if first == "W" else "W", None)[i-1]
            c.check("hot_rows", path+"/symbol", (entry.get("passed"), entry.get("spore")),
                    (passed, first if active else None))
            if active:
                c.fields("hot_rows", path+"/event", entry, dict(resolved=True, selected=len(targets),
                         removed=len(targets)))

    for key, v in d["setup_trials"].items():
        n = v["trials"]
        params = v["config"]
        c.check("setup", key+"/bet", params["double"], "07" in params["ids"])
        c.check("setup", key+"/cores", len(set(params["ids"])), 8)
        c.check("setup", key+"/population", v["active"]["n"]+v["fallback"]["n"], n)
        c.check("setup", key+"/bans", sum(v["bans"].values()), n)
        c.check("setup", key+"/draws", sum(v["targetCount"].values()), n)
        c.check("setup", key+"/eligible", sum(k for w, k in v["targetCount"].items() if int(w) >= 2), v["eligible"])
        c.fields("setup", key, params, dict(chili="41" in params["ids"], spore="45" in params["ids"]))
        c.fields("setup", key, v, dict(applied=v["blasts"], banIssues=0))
        c.check("setup", key+"/row", 0 <= v["rowBlasts"] <= v["extraRows"] <= (
            v["targetCount"].get("1", 0) if params["chili"] else 0), True)
        c.check("setup", key+"/attempts", v["blasts"]+sum(v["declined"].values()),
                (v["eligible"]+v["extraRows"]) if params["spore"] else 0)
        c.check("setup", key+"/pairs", 0 <= v["blasts"]-v["rowBlasts"] <= v["eligible"], True)
        c.check("setup", key+"/jokers", v["jokers"], {str(int(not params["second"])+int(params["offset"] == 4)): n})
        c.check("setup", key+"/blast", v["active"]["n"], v["blasts"])
        for group in ("active", "fallback"):
            row = v[group]
            prefix = key+"/"+group
            c.fields("setup", prefix, row, dict(total=row["direct"]+row["reroll"]+row["assisted"],
                     nudges=row["attempts"]))
            c.check("setup", prefix+"/bounds", row["total"] <= row["n"], True)
            for i, trace in enumerate(row["traces"]):
                step = trace["step"]
                c.check("setup", prefix+f"/{i}", set(trace["final"]) <= {params["target"], "J"} and params["target"] in trace["final"], True)
                c.check("setup", prefix+f"/{i}/direct", rules.evaluate(trace["first"])[1], step == "direct")
                if trace["ban"] != "none":
                    c.check("setup", prefix+f"/{i}/ban", trace["ban"] in trace["before"], True)


def validate(c, d, catalog):
    for check in (teams, bosses, tribes, elites, machines, previews, upgrades, bulk):
        check(c, d, catalog)
