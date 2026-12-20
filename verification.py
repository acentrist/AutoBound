"""Offline checks of measured Stage 1 contracts. Report small, addressable counterexamples."""
from __future__ import annotations

from itertools import combinations
from math import ceil, fsum

import rules


def sequence(value):
    if value == {}:
        return []
    if not isinstance(value, list):
        raise ValueError("Expected a Lua sequence")
    return value


def awakening(c, d, catalog):
    pools = catalog["awakening_owners"]
    params = d["awakening_parameters"]
    c.check("join", "awakening_parameters", sorted(params), sorted(pools))
    for owner, block in params.items():
        legal = sorted(pools[owner]["candidates"])
        c.check("choice", owner, sorted(block), legal)
        for ability, rows in block.items():
            spec = catalog["awakenings"][ability]
            unique = set()
            c.check("choice", f"{owner}/{ability}", len(rows), 3)
            for i, rec in enumerate(rows):
                key = f"{owner}/{ability}/{i+1}"
                c.fields("choice", key, rec, dict(level=i+1, stage=i+1))
                if i == 0:
                    c.check("choice", key+"/first", rec["added"], ability)
                c.check("choice", key+"/legal", rec["added"] in legal and rec["added"] not in unique, True)
                unique.add(rec["added"])
                p = spec.get("params", {})
                c.check("parameter", key+"/keys", sorted(rec["params"]), sorted(p))
                c.fields("parameter", key, rec["params"],
                         {k: v[i] if isinstance(v, list) else v for k, v in p.items()})
                arrays = [v for v in p.values() if isinstance(v, list)]
                if "values" in spec:
                    c.check("parameter", key+"/value", rec.get("value"), spec["values"][i])
                elif len(arrays) == 1:
                    c.check("parameter", key+"/value", rec.get("value"), arrays[0][i])
    c.check("choice", "gates", len(d["awakening_gate"]), 38)
    for row in d["awakening_gate"]:
        level, stage = row["level"], row["stage"]
        pending = stage < sum(level >= n for n in (30, 60, 100))
        key = f"{level}/{stage}"
        c.fields("gates", key, row, dict(pending=pending, started=not pending,
                                        mode="spin" if pending else "battle"))
        c.check("gates", key+"/actor", "actor" in row, not pending)
        c.check("gates", key+"/choice", "next" in row, pending)


def economy(c, d, catalog):
    quests = catalog["quests"]
    c.check("join", "quest_matrix", sorted(d["quest_matrix"]), sorted(quests))
    for uid, machines in d["quest_matrix"].items():
        q = quests[uid]
        target = q["target"]
        c.check("quest", uid+"/machines", sorted(machines), ["blast", "nudge"])
        for machine, trial in machines.items():
            key = f"{uid}/{machine}"
            c.check("quest", key, trial["baseline"], True)
            c.check("assignment", key+"/count", len(trial["assignment"]), 24)
            for row in trial["assignment"]:
                w = row["assignedWave"]
                end = ceil(w/10)*10
                deadline = None if q.get("gate") else w+q["within"]-1 if q.get("within") else end
                c.fields("assignment", key+"/"+str(w), row,
                         dict(cycleEnd=end, target=target, deadline=deadline, machine=machine))
            for field, cases in trial["conditions"].items():
                for row in cases:
                    value = row["input"]
                    c.check("condition", f"{key}/{field}/{value}", row["matched"],
                            rules.quest_field(q, machine, field, value))
            for row in trial["progress"]:
                v = row["input"]
                start = min(target, max(v, 0))
                for mode, actual, expected in [("set", row, start), ("add", row["afterAdd"], min(target, start+1)),
                                                ("reset", row["afterReset"], 0)]:
                    c.fields("progress", f"{key}/{v}/{mode}", actual,
                             dict(current=expected, completed=expected == target, failed=False))
    c.check("join", "stone_draws", sorted(d["stone_draws"]), sorted(catalog["stones"]))
    for k, sample in d["stone_draws"].items():
        definition = d["stone_rules"]["stones"][k]
        probabilities = dict(definition["effective"], special=definition.get("special", 0))
        bins = sample["bins"]
        counts = {grade: round(p*bins) for grade, p in probabilities.items() if p}
        special = counts.get("special", 0)
        c.fields("integral", k, sample, dict(bins=10000, mismatches=0, units=counts, lines=counts,
                 symbols={"W": bins-special, **({"Joker": special} if special else {})}))
        c.check("integral", k+"/key", sample["pack"]["key"], definition["key"])
        for i, row in enumerate(sample["boundaries"]):
            c.fields("boundary", f"{k}/{i}", row,
                     dict(chance=probabilities[row["grade"]], symbol="Joker" if row["grade"] == "special" else "A"))


def absorptions(c, d, catalog):
    capacities = catalog["constants"]["imprint"]["slots"]
    sig = d["signatures"]
    c.check("join", "imprint_mapping", sorted(set(catalog["imprints"]) - set(d["imprint_paths"])),
            ["amplify", "fortify"])
    c.check("join", "imprint_paths", len(d["imprint_paths"]), 31)
    c.check("join", "choices", sorted(d["imprint_choices"]), sorted(capacities))
    c.check("join", "conversion", sorted(d["absorb_conversion"]), sorted(rules.CONVERT))
    prism = {u["owner"]: u for u in d["forms"].values() if u.get("owner") and u["grade"] == "prism"}
    c.check("join", "prism_five", sorted(d["prism_five"]), sorted(prism))
    for uid, profile in d["absorb_growth"].items():
        for sample in profile:
            step = sample["n"]
            key = f"{uid}/{step}"
            c.check("transfer", key, sample["lv"], step+1)
            c.fields("transfer", key, sample["after"], rules.after_absorb(sample["base"], 1, step+1))
    trial = d["absorb_inputs"]
    for grade, cases in trial["levels"].items():
        for row in cases:
            n = row["level"]
            gain = rules.absorb_gain(n)
            c.fields("donor", f"{grade}/{n}", row, dict(gain=gain, bonus=n//3, after=gain+1))
    for row in trial["imprints"]:
        n, count = row["level"], row["count"]
        c.fields("donor", f"{n}/{count}", row, dict(gain=rules.absorb_gain(10, [n]*count), bonus=n*count))
    for key, cases in trial["traits"].items():
        for row in cases:
            bonus = int(row["value"]) if key == "12" else 0
            c.fields("donor", f"{key}/{bonus}", row, dict(gain=rules.absorb_gain(1, lunchbox=bonus),
                                                         bonus=bonus, after=2+bonus))
    for grade, rec in d["absorb_conversion"].items():
        c.fields("conversion", grade, rec["r"], dict(convertAvailable=True, convertBonus=rules.CONVERT[grade]))
        c.check("conversion", grade+"/gain", rec["r"]["after"]["absorbLV"],
                1+rules.absorb_gain(1, converted_grade=grade))
    for grade, actions in d["imprint_choices"].items():
        cap = capacities[grade]
        for mode, sample in actions.items():
            key = grade+"/"+mode
            result = sample["result"]
            original = sample["before"]
            after = result["after"]
            c.fields("full", key, result, dict(needsChoice=True, maxSlots=cap, left=2 if mode == "cancel" else 1))
            c.check("full", key+"/mode", result["action"]["kind"], "replace")
            c.check("full", key+"/cap", len(original["imprints"]), cap)
            expected = list(original["imprints"])
            if mode == "replace":
                expected[cap-1] = result["pending"]
            c.check("full", key+"/slots", after["imprints"], expected)
            gain = {"cancel": 0, "convert": 2, "replace": 1}[mode]
            c.check("full", key+"/level", after["absorbLV"], original["absorbLV"]+gain)
            if mode == "cancel":
                c.check("full", key+"/kept", after, original)
    for group in ("imprint_paths", "prism_five"):
        for uid, record in d[group].items():
            single = group == "imprint_paths"
            if single:
                expected = sig[record["sym"]][record["grade"]]["plain"]
                c.check("signature", uid, uid, expected)
                order = [uid]*6
            else:
                order = [sig[s]["normal"]["plain"] for s in "AWSMD" for _ in range(5)]
            c.check("chain", uid+"/length", len(record["steps"]), len(order))
            count = {}
            prior = record["initial"]
            for n, (step, imprint) in enumerate(zip(record["steps"], order), 1):
                grade = record["grade"] if single else "normal"
                key = f"{uid}/{n}"
                old = count.get(imprint, 0)
                count[imprint] = min(old+1, 5)
                slot = list(count).index(imprint)+1
                action = "max" if old == 5 else "upgradeLevel" if old else "insert"
                c.fields("chain", key, step["action"], dict(kind=action, slot=slot))
                c.fields("chain", key, step["pending"], dict(id=imprint, level=1, maxLevel=5, rarity=grade))
                c.fields("chain", key, step, dict(maxSlots=5, left=len(order)+1-n, totalAbsorbLvGain=1,
                                               convertBonus=rules.CONVERT[grade] if old == 5 else 0, needsChoice=False))
                now = step["after"]
                lv = prior["absorbLV"]+rules.absorb_gain(1, converted_grade=grade if old == 5 else None)
                c.fields("chain", key, now, dict(absorbLV=lv, maxImprintSlots=5, _absorbLvApplied=lv))
                c.fields("chain_stats", key, now["stats"],
                         rules.after_absorb(prior["stats"], prior["absorbLV"], lv))
                c.check("chain", key+"/stack", [(x["id"], x["level"]) for x in now["imprints"]], list(count.items()))
                stats = catalog["imprints"][imprint]["levels"][count[imprint]-1]["stats"]
                c.check("chain", key+"/stats", now["imprints"][slot-1]["stats"], stats)
                prior = now
            if not single:
                c.fields("prism", uid, record["actor"], dict(skill=prism[uid]["primary"], grade="prism",
                         absorbLV=26, rank=3, maxhp=prior["stats"]["hp"], dmg=prior["stats"]["atk"],
                         imprints=prior["imprints"]))


def payouts(c, d, catalog):
    proof = d["jackpot_payout"]
    c.check("jackpot", "targets", sorted(proof["patterns"]), sorted(rules.SYMBOLS))
    for sym, rows in proof["patterns"].items():
        c.check("jackpot", sym+"/count", len(rows), 512)
        for mask, row in enumerate(rows):
            code = "".join("J" if (mask >> i) & 1 else sym for i in range(9))
            c.fields("jackpot", sym+"/"+str(mask), row, dict(code=code, grid=True, flag=True, repeatClaim=False,
                                                            **rules.payout(code)))
    for code, rows in proof["subsets"].items():
        c.check("subsets", code, len(rows), 256)
        for i, row in enumerate(rows):
            expected = rules.payout(code, i)
            rev = rules.payout(code, i, reverse=True)
            c.fields("subsets", f"{code}/{i}", row, dict(mask=i, **expected, reversed=rev["prism"],
                                                        reverseAward=rev["award"]))
    for code, row in proof["cases"].items():
        lines, flag = rules.evaluate(code)
        c.fields("jackpot", code, row, dict(grid=flag, flag=flag, repeatClaim=False, **rules.payout(code)))
        c.check("jackpot", code+"/steps", sequence(row["steps"]), [dict(lineId=k, sym=v) for k, v in lines.items()])
    for code, cases in d["jackpot_x2"].items():
        claim = rules.payout(code)
        for row in cases:
            gold = row["gold"]
            paid = gold == 200
            mult = int(paid) + 1
            key = f"{code}/{gold}"
            c.fields("x2", key, row, dict(armed=True, cost=200, payment=paid, paid=paid, consumed=True,
                                         multiplier=mult, jackpot=claim["award"], index=claim["prism"]))
            c.check("x2", key+"/count", len(row["spawn"]), mult if claim["prism"] else 0)
            for unit in sequence(row["spawn"]):
                c.fields("x2", key, unit, dict(grade="prism", gradeChance=0, specialJackpot5th=True))
    for i, row in enumerate(d["jackpot_nudge"]):
        linked = row["candle"] == row["column"]
        candle = linked and row["direction"] == 1 and not row["cycle"]
        v = row["received"]
        expected = rules.nudge(row["before"], row["column"], row["direction"], row["cycle"],
                               "J" if v == "Joker" else v)
        before = rules.evaluate(row["before"])[0]
        after = rules.evaluate(expected)[0]
        rewards = sorted(set(after) - set(before))
        claim = rules.payout(expected, sum(1 << (n-1) for n in rewards))
        c.fields("nudge_event", i, row, dict(linked=linked, started=True, resolved=True, after=expected,
                     gold=0 if row["cycle"] else 50, paid=list(before), incoming="Joker" if candle else None,
                     award=claim["award"], index=claim["prism"]))
        c.check("nudge_event", str(i)+"/rewards", sequence(row["rewards"]), rewards)
        if candle:
            c.check("nudge_event", str(i)+"/incoming", v, "Joker")
    for symbol, rec in d["bloodline"].items():
        valid = symbol in rules.SYMBOLS
        chosen = symbol if valid else "M"
        c.check("bloodline", symbol+"/initial", rec["first"].get("_bloodlinePendingSym"), symbol if valid else None)
        c.check("bloodline", symbol+"/stored", rec["second"].get("_bloodlinePendingSym"), chosen)
        for key, value in [("spin", chosen), ("next", None), ("later", None), ("newWave", "H")]:
            c.fields("bloodline", symbol+"/"+key, rec[key], dict(fixed=3 if value else 0,
                                                                forced=[value]*3 if value else None))
    weights = catalog["constants"]["slot"]["symbolWeights"]
    for target, cases in d["crown_weights"].items():
        for ban, row in cases.items():
            key = f"{target}/{ban}"
            c.fields("weights", key, row, dict(crown=target in weights, ban=ban in weights,
                                              banned=ban if ban in weights else None, onNext=None))
            c.fields("weights", key, row["projection"], rules.projected(weights, target))
            c.check("weights", key+"/mass", fsum(row["projection"].values()), 1)


def inventories(c, d, catalog):
    defs = catalog["cores"]
    profiles = d["core_pairs"]
    def compatible(a, b):
        machines = {defs[s].get("machine") for s in (a, b)}
        return machines != {"nudge", "blast"}

    pairs = [a+"+"+b for a, b in combinations(sorted(defs), 2) if compatible(a, b)]
    c.check("join", "core_pairs", sorted(profiles["pairs"]), pairs)
    c.check("join", "core_spins", sorted(d["core_spins"]), sorted(defs))
    c.check("join", "core_singles", sorted(profiles["singles"]), sorted(defs))
    for uid, core in d["core_spins"].items():
        c.fields("core", uid, core, dict(active=1, owned=True, key=defs[uid]["key"]))
        c.check("core", uid+"/stone", core["cases"]["stone"]["modifiers"], {})
        c.check("core", uid+"/sequence", len(core["sequence"]), 13)
    for key, record in [*profiles["singles"].items(), *profiles["pairs"].items()]:
        ids = key.split("+")
        forward = record if len(ids) == 1 else record["forward"]
        if len(ids) > 1:
            c.check("core_order", key, forward, record["reverse"])
        for i in range(1, 7):
            diff = rules.core_delta(ids, i)
            actual = forward.get(str(i), {})
            c.check("spin_effect", key+"/"+str(i), sorted(actual), sorted(diff))
            c.fields("spin_effect", key+"/"+str(i), actual, diff)
    items = catalog["items_stage1"]
    random = {i for i, spec in items.items() if spec["key"] == "PeddlersPack"}
    known = sorted(set(items)-random)
    c.check("join", "item_pairs", sorted(d["item_pairs"]), ["+".join(s) for s in combinations(known, 2)])
    c.check("join", "item_opening", sorted(d["item_opening"]), sorted(rules.SYMBOLS))
    for key, trial in d["item_pairs"].items():
        c.check("item_order", key, trial["forward"], trial["reverse"])
    for sym, group in d["item_opening"].items():
        c.check("join", sym+"/items", sorted(group["items"]), known)
        for key, samples in group["items"].items():
            c.check("item_opening", sym+"/"+key, len(samples), items[key]["maxLevel"])
    for key, group in d["peddler_samples"].items():
        for row in group if isinstance(group, list) else group.values():
            c.check("item_opening", key+"/temporary", len(row.get("temporary", [])), 2)
            for value in row.get("temporary", []):
                c.check("item_opening", key+"/pool", value in items, True)
    c.check("join", "trait_opening", sorted(d["trait_opening"]), sorted(catalog["traits"]))
    for key, rows in d["trait_opening"].items():
        c.check("trait_opening", key, len(rows), len(catalog["traits"][key]["variants"]))


def combat(c, d, catalog):
    forms = d["forms"]
    c.check("join", "combat_samples", sorted(d["combat_samples"]), sorted(forms))
    c.check("join", "rank_counts", [sum(u["rank"] == i for u in forms.values()) for i in (1, 2, 3)],
            [31, 62, 62])
    for code, sample in d["combat_samples"].items():
        u = forms[code]
        c.fields("combat", code, sample, dict(requestedRank=u["rank"], actorRank=u["rank"], primary=u.get("primary")))
        c.check("combat", code+"/nonnegative", all(x["total"] >= 0 for x in sequence(sample["damageEvents"])), True)
        c.check("combat", code+"/ticks", sample["ticks"] > 0, True)
    for name, trial in d["hit_traces"].items():
        events = trial["deltas"]
        damage = sorted({e["damage"] for e in events if e["damage"]})
        loss = sorted({e["loss"] for e in events if e["loss"]})
        shield = sum(e["shield"] for e in events)
        boosted = name in ("fist", "both", "reverse")
        c.check("hit", name+"/damage", damage, [124, 174] if name == "titan" else [10 if boosted else 9])
        c.check("hit", name+"/loss", loss, [4, 6] if name == "titan" else [6])
        c.check("hit", name+"/shield", shield, 12 if name in ("shield", "both", "reverse") else 0)


def validate(c, data, catalog):
    for group in (awakening, economy, absorptions, payouts, inventories, combat):
        group(c, data, catalog)
