"""Offline checks of measured Stage 1 contracts. Report small, addressable counterexamples."""
from __future__ import annotations

from itertools import combinations
from math import ceil, fsum

from autobound.mechanics import rules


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


def recruitment(c, d, catalog):
    grade = d["grade_pity"]
    c.check("grade", "research combinations", len(grade["tables"]), 16)
    for i, series in enumerate(grade["tables"]):
        flags = series["flags"]
        c.check("grade", f"{i}/counters", len(series["draws"]), 394)
        for n, row in enumerate(series["draws"]):
            at = f"{i}/{n}"
            expected, rare, legend = rules.grade_boost(row["rare"], row["legendary"], flags["full"],
                                                      flags["rare"], flags["legendaryTier"])
            if n == 0:
                c.fields("grade", at, series, dict(rareStart=rare, legendaryStart=legend))
            changed = bool(rare and row["rare"] >= rare or legend and row["legendary"] >= legend)
            c.check("grade", at+"/override", row["changed"], changed)
            c.check("grade", at+"/mass", fsum(row["p"].values()), 1)
            for key, p in expected.items():
                actual = row["p"].get(key)
                c.check("grade", at+"/"+key, actual is not None and abs(p-actual) < 1e-12, True)
    for key, counters in grade["spawns"].items():
        top = key in ("legendary", "prism")
        c.fields("counter", key, counters,
                 dict(unitsSinceRare=0 if top or key == "rare" else 6, unitsSinceLegendary=0 if top else 8))
    for kind, trials in d["note_alignment"].items():
        for i, trial in enumerate(trials):
            n = 1 if kind == "stone" else i+1
            key = f"{kind}/{i}"
            c.fields("alignment", key, trial, dict(count=n, n=i, crown=False, missing=False, present=True))
            c.fields("alignment", key, trial["mods"], dict(fixed=3, jokers=1+int(n % 6 == 0), jokerChance=0.035))
    for code, choices in d["selection_rules"].items():
        for symbol, trial in choices.items():
            seen = symbol in rules.SYMBOLS and symbol in code
            c.fields("selection", f"{code}/{symbol}", trial, dict(
                crown=seen, ban=seen, banned=symbol if seen else None, kept=symbol if seen else None,
                reselect=True, newBan=not seen, banned2=None if seen else "W", nextBan=True, third="A"))


def trials(c, d, catalog):
    for suite in ("spin_trials", "spore_trials"):
        for key, series in d[suite].items():
            n = series["trials"]
            ids = series["ids"] or []
            fixed = 3 if "15" in ids else 0
            jokers = int("19" in ids)+int("14" in ids and series["priorPaid"] % 6 == 5)
            at = suite+"/"+key
            c.fields("draw", at, series, dict(conflicts=0, missing=0))
            c.fields("draw", at, series["modifiers"],
                     dict(jokers=jokers, fixed=fixed, rewardMul=1+int("07" in ids),
                          jokerChance=0.015*("13" in ids)+0.02*("22" in ids)))
            c.check("draw", at+"/cells", sum(series["draws"].values()), (9-jokers-fixed)*n)
            for group, expected in [("missCount", n), ("lines", n), ("forced", n*fixed), ("jokerCells", n*jokers),
                                     ("candle", n*int("39" in ids)), ("oneMiss", series["missCount"].get("1", 0))]:
                counts = series[group]
                c.check("draw", at+"/"+group, sum(counts if isinstance(counts, list) else counts.values()), expected)
            c.check("draw", at+"/ban", series["draws"].get(series.get("ban"), 0), 0)
            c.check("draw", at+"/hit", series["missCount"].get("0", 0), series["targetJackpot"]+series["allWild"])
            c.check("draw", at+"/eight", series["lines"].get("8", 0) >= series["anyJackpot"], True)
            c.check("draw", at+"/total", n-series["lines"].get("0", 0), series["anyWin"])
            if fixed:
                c.check("draw", at+"/target", series["targetJackpot"], series["anyJackpot"])
            a = series["assist"]
            c.fields("assisted", at, a, dict(changed=0, resolved=a["attempts"], candleMiss=0, candle=series["aligned"]))
            c.check("assisted", at+"/mass", a["resolved"], a["candle"]+sum(a["random"].values()))
            c.check("assisted", at+"/order", 0 <= a["prismSteps"] <= a["awards"] <= a["jackpots"] <= a["resolved"], True)
            c.check("assisted", at+"/joker", a["random"].get("Joker", 0)+a["random"].get("J", 0), 0)
            c.check("assisted", at+"/ban", a["random"].get(series.get("ban"), 0), 0)
    for key, sample in d["torch_trials"].items():
        c.fields("torch", key, sample, dict(protectedChanges=0, changed=0, nudges=sample["nudgeCalls"]))
        c.check("torch", key+"/rerolls",
                0 <= sample["prismSteps"] <= sample["rerollJackpots"] <= sample["resolved"] <=
                sample["queued"] <= sample["firstWins"] <= sample["trials"], True)
        c.check("torch", key+"/combined",
                sample["direct"]+sample["rerollJackpots"]+sample["nudgeJackpots"] <= sample["trials"], True)
        c.check("torch", key+"/nudge", 0 <= sample["nudgeSteps"] <= sample["nudgeJackpots"] <= sample["nudges"], True)
        for row in sequence(sample["samples"]):
            mask = sum(1 << (n-1) for n in sequence(row["rewards"]))
            c.check("torch", key+"/grid", rules.evaluate(row["after"])[1], True)
            c.check("torch", key+"/award", rules.payout(row["after"], mask)["award"], True)


def progression(c, d, catalog):
    thresholds = catalog["constants"]["evolution"]["rankThresholds"]
    c.check("join", "promotion_gate", sorted(d["promotion_gate"]), sorted(d["forms"]))
    for code, rows in d["promotion_gate"].items():
        form = d["forms"][code]
        rank = form["rank"]
        limit = 30 if rank == 3 else thresholds[form["grade"]][str(rank+1)]
        c.check("promotion", code, [r["level"] for r in rows], [limit-1, limit, limit+1, 100])
        for row in rows:
            lv = row["level"]
            start = lv < limit
            c.fields("promotion", f"{code}/{lv}", row, dict(prior=1, actual=lv, rank=rank, began=start,
                     mode="battle" if start else "spin", promotion=rank < 3 and not start,
                     awakening=rank == 3 and not start))
            if start:
                c.fields("promotion", f"{code}/{lv}/actor", row["actor"], dict(rank=rank, absorbLV=lv))
    items = catalog["items_stage1"]
    shop = d["shop_rules"]
    c.check("shop", "weights", len(shop["weights"]), 1000)
    for w, weights in enumerate(shop["weights"], 1):
        c.check("shop", w, weights, rules.shop_weights(w))
    c.check("join", "shop_eligibility", sorted(shop["inventory"]), sorted(items))
    for uid, states in shop["inventory"].items():
        for level, pool in states.items():
            blocked = {uid} if int(level) == items[uid]["maxLevel"] else set()
            c.check("shop", f"{uid}/{level}", pool, sorted(set(items)-blocked))
    for machine, records in d["echo_targets"].items():
        legal = sorted(uid for uid, defn in d["core_filters"].items() if defn[machine])
        c.check("join", machine+"/targets", sorted(records), legal)
        for uid, row in records.items():
            allowed = uid in {"04", "06", "08", "10", "17", "20", "21", "24", "25", "26", "29", "30", "34", "35", "37"}
            c.fields("echo", f"{machine}/{uid}", row, dict(eligible=allowed, offer=allowed, definition=allowed))

    def counters(key, row):
        n = row["trials"]
        c.fields("offer", key, row, dict(size={"3": n}, duplicate=0))
        c.check("offer", key+"/count", sum(row["totals"].values()), 3*n)
        c.check("offer", key+"/pairs", sum(row["pairs"].values()), 3*n)
        c.check("offer", key+"/mass", sum(row["legendary"].values()), n)
        c.check("offer", key+"/positions", [sum(x.values()) for x in row["positions"]], [n]*3)

    for w, trial in d["shop_draws"].items():
        counters("item/"+w, trial)
        c.check("shop", w+"/allowed", sorted(set(trial["totals"]) - set(items)), [])
        allowed = {rarity for rarity, n in rules.shop_weights(int(w)).items() if n}
        for i, slot in enumerate(trial["positions"]):
            c.check("shop", f"{w}/{i}", sorted(set(slot) - allowed), [])
    for machine, records in d["core_draws"].items():
        for name, trial in records.items():
            key = machine+"/"+name
            counters(key, trial)
            legal = set(d["echo_targets"][machine])-set(trial.get("owned", []))
            if name != "mercenary":
                legal.discard("10")
            if not any(d["echo_targets"][machine][i]["eligible"] for i in trial.get("owned", [])):
                legal.discard("32")
            c.check("offer", key+"/eligible", sorted(set(trial["totals"])-legal), [])
            c.check("offer", key+"/cap", max(map(int, trial["legendary"])) <= (0 if name == "1" else 1), True)


def imprint_combat(c, d, catalog):
    records = d["imprint_combat"]
    c.check("join", "combat owners", sorted(records), sorted(d["prism_five"]))
    extras = {"none", "ordinary_five", "control_five", "pressure_five", "summon_five", "survival_five"}
    for owner, variants in records.items():
        c.check("join", owner+"/imprints", sorted(variants), sorted(set(d["imprint_paths"]) | extras))
        for key, group in variants.items():
            c.check("screen", owner+"/"+key+"/scenes", {"single", "crowd"}.issubset(group), True)
            for mode, sample in group.items():
                prefix = f"{owner}/{key}/{mode}"
                slots = sequence(sample["imprints"])
                c.fields("screen", prefix, sample, dict(actor=owner, rank=3, lv=29, seed=983))
                c.check("screen", prefix+"/count", len(slots), 0 if key == "none" else 5 if key in extras else 1)
                c.check("screen", prefix+"/sources", sorted(set(slots)-set(d["imprint_paths"])), [])
                if key not in extras:
                    c.check("screen", prefix+"/signature", slots, [key])
                c.check("screen", prefix+"/targets", len(sample["remaining"]), 1 if mode == "single" else 4)
                c.check("screen", prefix+"/time", 0 < sample["ticks"] <= 480, True)
                c.check("screen", prefix+"/remaining", sample["finalTotal"], sum(max(0, v) for v in sample["remaining"]))
                c.check("screen", prefix+"/loss", sample["netLoss"], sample["startTotal"]-sample["finalTotal"])


def luck_state(c, d, catalog):
    weights = catalog["constants"]["slot"]["symbolWeights"]
    initial = catalog["constants"]["hiddenLuck"]["naturalWinProbability"]
    patterns = d["correction_patterns"]
    c.fields("corrections", "enumeration", patterns, dict(tested=33318, mismatches=0))
    for shape, entry in d["slot_patterns"]["shapes"].items():
        c.check("corrections", "losses/"+shape, sum(patterns["shapes"].get(shape, {}).values()), entry["lines"][0])
    for sym, record in d["correction_weights"].items():
        p = weights.get(sym, 0)
        c.check("corrections", sym, record["ratio"], p/(1-p)/(weights["W"]/(1-weights["W"])))
    state = d["luck_state"]
    for w, tests in state["early"].items():
        for j, v in enumerate(tests):
            for i, samples in v["chances"].items():
                for n, p in enumerate(samples, 1):
                    expected = rules.correction(int(w), int(i), n, won=v["won"], permanent=v["perm"], early_used=v["used"])
                    c.check("luck", f"{w}/{j}/{i}/{n}", p, expected)
    for name, case in state["force"].items():
        forced = name in ("ordinary", "second", "stoneFlag")
        c.fields("pity", name, case, dict(first=forced, pending=not forced, next=not forced))
    for begin, tests in state["runs"].items():
        for mode, rounds in tests.items():
            losses, debt, missed = 0, 0, 0
            for offset, row in enumerate(rounds):
                w = int(begin)+offset
                won = False
                for i, outcome in enumerate(row["steps"], 1):
                    loc = f"{begin}/{mode}/{w}/{i}"
                    c.fields("luck", loc, outcome["context"], dict(eligible=True, waveId=w, waveSpinIndex=i,
                             prospectiveLuckDebt=debt+initial, prospectiveLossStreak=losses+1, endless=True))
                    c.fields("luck", loc, outcome, dict(chance=rules.correction(w, i, losses+1, won=won), done=True, repeated=False))
                    losses = 0 if outcome["won"] else losses+1
                    won |= outcome["won"]
                    debt = max(-3, min(3, debt+initial-int(outcome["won"])))
                    c.fields("luck", loc, outcome["state"], dict(luckDebt=debt, paidLossStreak=losses,
                             wonThisWave=won, paidSpinsThisWave=i))
                if w >= 4 and mode != "excluded" and not (mode == "skip" and offset == 1):
                    missed = 0 if won else min(missed+1, 3)
                c.fields("pity", f"{begin}/{mode}/{w}", row["pity"], dict(missedWaves=missed, guaranteePending=missed == 3))
    for code, tests in state["correction"].items():
        for row in tests:
            path = code+"/"+str(row["mask"])
            candidates = rules.correction_candidates(code, weights, {row["mask"]})
            counts = row["samples"]
            c.check("corrections", path+"/total", sum(counts.values()), 100)
            c.check("corrections", path+"/choices", sorted(counts), sorted(x["after"] for x in candidates) or [code])
            for option in candidates:
                # Midpoint integration of 100 controlled uniform inputs.
                c.check("corrections", path+"/"+option["after"],
                        abs(counts.get(option["after"], 0)-option["chance"]*100) <= 1.000001, True)


def validate(c, data, catalog):
    for group in (awakening, economy, absorptions, payouts, inventories, combat, recruitment, trials, progression, imprint_combat, luck_state):
        group(c, data, catalog)
