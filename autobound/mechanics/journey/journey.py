"""Stage 1 preparation, grants, active choices and roster continuity."""
from __future__ import annotations

from itertools import product

from autobound.mechanics import rules
from autobound.mechanics.economy import budget
from autobound.mechanics.economy.transactions import interest


# Lua represents an empty table as {}. Only convert fields that have a
# known array schema. Unexpected objects must remain visible to the audit.
def arr(value):
    if value is None or value == {}:
        return []
    if not isinstance(value, list):
        raise ValueError("Expected an array")
    return value


def validate_start(c, data):
    cases = data["run_initial"]
    c.check("run_initial", "modes", sorted(cases), ["base", "both", "first", "full", "merc"])
    for mode, row in cases.items():
        merc = mode in {"full", "merc", "both"}
        early = mode in {"full", "first", "both"}
        start = data["research_profiles"]["full" if mode == "full" else "base"]["start"]
        c.fields("run_initial", mode, row, dict(endless=True, restart=True, openedStones=True,
                 version=10, requested="MercContract" if merc else None,
                 firstWave=dict(spins=0, won=False, active=False)))
        c.fields("run_initial", mode, row["start"],
                 {k: v for k, v in start.items() if k not in {"shop", "stopped"}})
        c.check("run_initial", mode+"/shop", row["shop"], start["shop"])
        c.check("run_initial", mode+"/selected", arr(row["selected"]),
                [dict(id="10", kind="number", order=1)] if merc else [])
        c.fields("run_initial", mode, row["wave"], dict(mode="spin", stage=1, difficulty=3, gameOver=False))
        c.fields("run_initial", mode, row["t"], dict(countdownModalPending=False,
                 countdownModalTriggered=False, spinCountdown=4 if early else 5))


def validate_entries(c, data):
    cases = ("bodies", "heavy", "promote", "awakening", "class", "imprint", "coin", "pending", "terminal", "door")
    for mode in ("base", "full"):
        limit = 8 if mode == "full" else 5
        gold = 550 if mode == "full" else 450
        guards = data["entry_guard"][mode]
        c.check("entry_guard", mode, sorted(guards), sorted(cases))
        for k in cases:
            c.check("entry_guard", mode+"/"+k, len(guards[k]), 11 if k in cases[:2] else 1)
            for n, row in enumerate(guards[k], 1):
                label = f"{mode}/{k}/{n}"
                early = k in ("door", "bodies", "heavy", "awakening")
                pending = k == "awakening" and mode == "full"
                enter = early and not pending
                c.fields("entry_guard", label, row, dict(bodies=n, cost=n+(k == "heavy"), room=limit,
                         available=pending, eligible=k == "awakening", wait=pending,
                         prepare=early, can=early, returned=enter, active=enter, request=enter,
                         actors=n if enter else 0))
        grid = list(product(("manual", "spin", "restored"), (False, True), range(3, 11)))
        experiments = data["overflow"][mode]
        c.check("overflow", mode+"/grid", [(r["action"], r["heavy"], r["n"]) for r in experiments], grid)
        for row in experiments:
            cost = row["n"]+row["heavy"]
            name = f"{mode}/{row['action']}/{cost}/{row['heavy']}"
            over = cost > limit
            c.fields("overflow", name, row, dict(limit=limit, cash=gold, can=True, blink=over, cost=cost))
            if row["action"] == "manual":
                c.fields("overflow", name, row, dict(armed=True, deferred=False, phase="fading",
                         enter=True, bodies=row["n"]))
                continue
            refresh = row["action"] == "restored"
            allowed = refresh or not over
            c.fields("overflow", name, row, dict(answer=allowed, after=gold-100*allowed))
            if refresh:
                c.fields("overflow", name, row, dict(newCost=min(limit, cost), beforeRefresh=over, afterRefresh=False))


def validate_hires(c, data, catalog):
    for mode, uses in (("base", 2), ("full", 3)):
        grid = list(product((0, 199, 200, 201, 600), (1, 2, 3)))
        cases = data["hire"][mode]
        c.check("hire", mode, [(r["start"], r["pos"]) for r in cases], grid)
        for row in cases:
            remaining, cash, previous = uses, row["start"], None
            key = f"{mode}/{cash}/{row['pos']}"
            c.check("hire", key, [x["wave"] for x in row["attempts"]], [1, 1, 2, 2, 3, 3, 4])
            for i, a in enumerate(row["attempts"]):
                where = f"{key}/{i}"
                possible = remaining > 0 and a["wave"] != previous
                allowed = possible and cash >= 200
                pre, paid = a["pre"], a["after"]
                c.fields("hire", where, pre, dict(cash=cash, bodies=uses-remaining,
                         remainingUses=remaining, available=possible))
                c.check("hire", where+"/allowed", a["allowed"], allowed)
                if not allowed:
                    c.check("hire", where+"/refused", paid, pre)
                    c.check("hire", where+"/absent", "post" in a, False)
                    continue
                cash -= 200
                previous = a["wave"]
                c.fields("hire", where, a, dict(open=True, choice=row["pos"]))
                c.fields("hire", where+"/paid", paid, dict(cash=cash, bodies=uses-remaining,
                         remainingUses=remaining, cost=200))
                remaining -= 1
                members = paid["candidates"]
                c.check("hire", where+"/deal", len(members), 3)
                c.check("hire", where+"/traits", all(x.get("trait") in catalog["traits"] for x in members), True)
                selected = members[row["pos"]-1]
                c.fields("hire", where+"/confirmation", a["post"], dict(cash=cash,
                         bodies=uses-remaining, remainingUses=remaining, available=False))
                c.check("hire", where+"/spent", arr(a["post"]["cores"]), ["10"] if remaining else [])
                c.fields("hire", where+"/recipient", a["member"],
                         dict(grade="normal", rank=1, level=1, symbol=selected["sym"]))
                c.check("hire", where+"/trait", [x["id"] for x in a["member"]["traits"]], [selected["trait"]])


def validate_secondary(c, data):
    codes = ("WWAAMWHDW", "WAWASMWHD", "WAWMWASWD", "WASMDHAWM", "WWWAMDHAS")
    checks = data["reveal"]
    grid = list(product(("06", "01", "02", "03", "09", "17", "24"), codes))
    c.check("reveal", "boards", [(x["id"], x["code"]) for x in checks], grid)
    for r in checks:
        key = r["id"]+"/"+r["code"]
        c.fields("reveal", key, r["after"], dict(spinsInWave=3 if r["id"] == "09" else 1,
                 spinCount=1, coins=450, paidSpinsInWave=1))
        c.check("reveal", key+"/admit", r["admit"], True)
        if r["id"] == "06" and r["code"] in codes[:3]:
            c.fields("reveal", key, r["before"], dict(spinCount=0, paidSpinsInWave=1, coins=450))
            c.fields("reveal", key, r["nail"], dict(start="spinning", stopped=True))
            c.check("reveal", key+"/guard", r["can"], False)
        if r["id"] == "02" and r["code"] == codes[-1]:
            c.check("reveal", key+"/cascade", [t["phase"] for t in r["extra"]], ["ledger"])


def validate_steps(c, key, sequence, catalog):
    """Check actual before/after states, including the default action at max."""
    limits = catalog["constants"]["imprint"]["slots"]
    rarity = {tag: grade for series in catalog["signature_queries"].values() for grade, tag in series.items()}
    for i, x in enumerate(sequence):
        where = f"{key}/{i}"
        before, after = x["before"], x["after"]
        c.fields("development", where, after, {k: before[k] for k in ("id", "grade", "symbol")})
        c.check("development", where+"/slots", len(after["imprints"]) <= limits[after["grade"]], True)
        if x["kind"] == "intake":
            victim = x["victim"]
            tag = catalog["signature_queries"][victim["symbol"]][victim["grade"]]
            c.check("development", where+"/signature", x["tag"], tag)
            imprints = [dict(t) for t in before["imprints"]]
            existing = next((t for t in imprints if t["id"] == tag), None)
            capped = existing and existing["level"] == 5
            if existing:
                event = "max" if capped else "upgradeLevel"
                if not capped:
                    existing["level"] += 1
            elif len(imprints) < limits[before["grade"]]:
                event = "insert"
                imprints.append(dict(id=tag, level=1))
            else:
                event = "replace"
                c.check("development", where+"/request", x["request"] in ("convert", "replace"), True)
                if x["request"] == "replace":
                    imprints[x["slot"]-1] = dict(id=tag, level=1)
            held = victim["imprints"]
            levels = [t["level"] for t in held]
            grades = [rarity[t["id"]] for t in held]
            trait = {t["id"]: t.get("value") for t in victim["traits"]}
            lunchbox = int(trait.get("12", 0))
            preview = rules.absorb_gain(victim["level"], levels, lunchbox, held_grades=grades)
            c.fields("intake_value", where, x, dict(
                fromDonorLevel=victim["level"]//3, fromDonorImprints=rules.inherit_value(levels, grades),
                extra=lunchbox, gold=int(trait.get("18", 0)), gain=int(trait.get("13", 0)),
                preview=preview, bonus=rules.CONVERT[victim["grade"]] if event in ("replace", "max") else 0))
            applies = capped or x.get("request") == "convert"
            bonus = rules.CONVERT[victim["grade"]] if applies else 0
            c.check("development", where+"/preview", x["action"], event)
            c.fields("development", where, after, dict(imprints=imprints,
                     level=before["level"]+preview+bonus, rank=before["rank"]))
            continue
        c.fields("development", where, after, dict(level=before["level"], imprints=before["imprints"]))
        c.check("development", where+"/blocked", x["blocked"], True)
        choice = x["choices"][x["pos"]-1]
        if x["kind"] == "promotion":
            c.check("development", where+"/legal", choice["locked"], False)
            c.check("development", where+"/rank", x["rank"], before["rank"]+1)
            c.check("development", where+"/final", after["rank"], x["rank"])
            traits = [v["id"] for v in before["traits"]]
            if choice.get("trait"):
                traits.append(choice["trait"])
            c.check("development", where+"/traits", [v["id"] for v in after["traits"]], traits)
        else:
            c.check("development", where+"/action", x["kind"], "awakening")
            c.check("development", where+"/awakened", after["awakened"], before["awakened"]+1)
            c.check("development", where+"/choice", after["chosen"], arr(before["chosen"])+[choice])
            c.check("development", where+"/owner", choice in
                    catalog["awakening_owners"][after["owner"]]["candidates"], True)


def validate_chains(c, data, catalog):
    routes = dict(normal="W01", advanced="W03", rare="W05", legendary="W07", prism="W09", special="J01")
    c.check("chain", "variants", sorted(data["chain"]), sorted(routes))
    for grade, owner in routes.items():
        r = data["chain"][grade]
        validate_steps(c, "chain/"+grade, r["steps"], catalog)
        c.fields("chain", grade, r, dict(team=1, admit=True))
        c.fields("chain", grade, r["last"], dict(grade=grade, owner=owner, rank=3, awakened=3))
        c.check("chain", grade+"/last", r["last"], r["steps"][-1]["after"])
        c.check("chain", grade+"/count", r["n"]+5, len(r["steps"]))
        c.check("chain", grade+"/order", [x["kind"] for x in r["steps"] if x["kind"] != "intake"],
                ["promotion"]*2+["awakening"]*3)
        for i, step in enumerate(r["steps"][1:]):
            c.check("chain", f"{grade}/{i}", r["steps"][i]["after"], step["before"])


def validate_carry(c, data, catalog):
    modes = ("prepare", "retain", "jokerFirst", "jokerOnly")
    c.check("carry", "cases", sorted(data["carry"]), sorted(modes))
    for k in modes:
        x = data["carry"][k]
        mixed, late = k.startswith("joker"), k == "retain"
        c.fields("carry", k, x, dict(kind=k, cores=["10", "07", "15"], limit=8, paid=250, blink=True,
                 attempt=False, uncharged=250, battleBlink=late, entered=True, ready=True,
                 nextBlink=late, follow=True, price=100))
        c.fields("carry", k, x["line"], dict(code="WJJJJJJJJ" if mixed else "WWWWWWWWW", award=True))
        c.check("carry", k+"/bodies", len(x["units"]), 16)
        forced = [(v["symbol"], v["grade"], v["forcedStep"]) for v in x["line"]["members"] if v.get("forcedStep")]
        c.check("carry", k+"/prism", forced, [("W", "prism", 6 if mixed else 8)]*2)
        c.check("carry", k+"/actors", x["team"], len(x["field"]))
        c.check("carry", k+"/occupancy", x["battleSlots"] > 8, late)
        c.check("carry", k+"/hold", x["nextRoster"], x["field"])
        c.check("carry", k+"/intakes", x["intakes"], 16-x["team"])
        c.check("carry", k+"/donor", x["donor"] in [q["id"] for q in x["field"]], True)
        if late:
            c.fields("carry", k, x, dict(nextAttempt=False, intakes=0, afterDenial=x["win"]))
        one, two = x["steps"][:x["boundary"]], x["steps"][x["boundary"]:]
        incoming = [t["victim"]["id"] for t in two if t["kind"] == "intake"]
        expected = [x["joker"]] if mixed else []
        if k != "jokerOnly":
            expected.append(x["donor"])
        c.check("carry", k+"/intake order", incoming[:len(expected)], expected)
        if not late:
            c.check("carry", k+"/all", incoming, expected)
        c.check("carry", k+"/final slots", x["readySlots"] <= 8, True)
        c.check("carry", k+"/forced", arr(x["mods"].get("forced")), [] if k == "jokerOnly" else ["W"]*3)
        c.check("carry", k+"/board", x["result"]["code"].count("W") >= x["mods"]["fixed"], True)
        event = x["endEvent"]
        c.fields("carry", k, event, dict(waveId=1, victory=True))
        reward = budget.settlement(1, True, event["duration"], event["allyDeaths"], bonus=5)
        gold = lambda steps: sum(t.get("gold", 0) for t in steps)
        c.fields("carry", k, x, dict(before=x["paid"]+gold(one), cash=x["before"]+interest(x["before"]),
                 win=x["cash"]+reward["total"], balance=x["win"]+gold(two)))
        validate_steps(c, "carry/"+k, x["steps"], catalog)


def validate(c, data, catalog):
    validate_start(c, data)
    validate_entries(c, data)
    validate_hires(c, data, catalog)
    validate_secondary(c, data)
    validate_chains(c, data, catalog)
    validate_carry(c, data, catalog)
    validate_market(c, data)
    validate_bounty(c, data)
    validate_inheritance(c, data, catalog)


def bounty_result(wave, flag, hp, meter, bounty, value):
    """Outputs of one kill and a duplicate notification. Indices are 1 and 2."""
    counted = hp <= 0
    visible = counted and flag not in ("isHusk", "isTower", "isStructure", "isCrystalGuardWall")
    kills = [int(bool(visible) and meter == i) for i in (1, 2)]
    payment = None
    tier = "+5" if bounty == 2 else value
    if counted and wave and not flag and bounty and tier:
        payment = max(5, min(9, int(tier)))
    return dict(counted=counted, meter=kills, kills=kills, paid=int(bool(payment))), payment


def bounty_hit(opt):
    """Owner lookup and the credit fixed by a lethal hit before HP is deducted.

    The Lua implementation distinguishes nil (0 here, no decision yet) and
    false (-1 here, an ineligible source has already been recorded).
    """
    flag, parent = opt.get("flag"), opt.get("parent")
    if opt.get("redirect"):
        scorer = owner = 2
    elif flag in ("isTower", "isGuardianGolem", "isDecoyDummy", "isStructure"):
        owner = scorer = 0
    elif flag == "isItemEffect":
        owner, scorer = 0, 2 if parent == "_itemOwner" else 0
    elif flag in ("isSummon", "isClone", "isFireSpirit", "isShadowMinion"):
        owner = scorer = 2 if parent in ("master", "summonOwner", "cloneOwner") else 0
    else:
        scorer = 1
        owner = 0 if opt.get("effect") in ("itemDamage", "fromItem") else 1
    stored = opt["stored"] if opt.get("stop") else 0
    if opt.get("prior"):
        bounty = kill = 2
    elif opt.get("effect") != "combatExperienceReplay" and 0 < 10-stored <= opt["damage"]:
        bounty, kill = owner or -1, scorer or -1
    else:
        bounty = kill = 0
    return dict(owner=owner, scorer=scorer, bounty=bounty, kill=kill)


def validate_bounty(c, data):
    cases = data["bounty"]
    c.check("bounty", "size", len(cases), 120)
    for i, r in enumerate(cases):
        x = r["config"]
        counts, pay = bounty_result(x["wave"], x.get("flag"), x.get("hp", 0), x["meter"], x["bounty"], x["value"])
        c.check("bounty", f"{i}/receipts", arr(r["receipts"]), [dict(amount=pay, source=x["bounty"])] if pay else [])
        c.check("bounty", f"{i}/calls", len(r["attempts"]), 2)
        for j, v in enumerate(r["attempts"]):
            c.fields("bounty", f"{i}/{j}", v, dict(counts, result=None if j else pay))
    cases = data["bounty_hits"]
    c.check("bounty_hits", "size", len(cases), 388)
    c.check("bounty_hits", "inputs", len({tuple(sorted(r["config"].items())) for r in cases}), 388)
    for i, r in enumerate(cases):
        x = r["config"]
        expected = bounty_hit(x)
        if x["damage"] >= 10:
            expected["meter"] = [int(expected["kill"] == i) for i in (1, 2)]
            expected["gold"] = {1: 6, 2: 9}.get(expected["bounty"])
        c.fields("bounty_hits", i, r, expected)
        pay = expected.get("gold")
        c.check("bounty_hits", f"{i}/payout", arr(r["payout"]), [pay] if pay else [])


def change_stock(wave_id, before, *, active=None, shown=None):
    """The display transition and the opening handler use different cycle indices."""
    if wave_id < 0:
        raise ValueError("The stored wave ID cannot be negative")
    if active is not None:
        deal = bool(active and wave_id and wave_id % 2 == 0 and shown != wave_id)
        return deal, wave_id//2, wave_id+1
    cycle = max(0, (wave_id-1)//2)
    fresh = not before.get("cards") or before.get("cycle") not in (cycle, cycle+1)
    return fresh, cycle, wave_id


def validate_market_step(c, key, row, price, fixed):
    before, after = row["before"], row["after"]
    deal, cycle, wave = change_stock(row["id"], before, active=row.get("prev"), shown=row.get("shown"))
    c.check("market_cycle", key+"/refresh", bool(row.get("call")), deal)
    if not deal:
        c.check("market_cycle", key+"/retain", after, before)
        return
    c.fields("market_cycle", key+"/request", row["call"], dict(n=3, j=wave, d="nil", stage=1))
    c.fields("market_cycle", key+"/stock", after, dict(cycle=cycle, price=price, pending=before["pending"]))
    c.check("market_cycle", key+"/purchases", arr(after["sold"]), [])
    if fixed:
        c.check("market_cycle", key+"/deal", after["cards"], ["04", "05", "06"])


def validate_market(c, data):
    ids = [0, 1, 2, 3, 4, 5, 6, 9, 10, 18, 19, 20, 24, 29, 30, 39, 40, 41, 42, 49, 50, 99, 100, 999, 1000]
    for mode, initial in (("base", 2), ("full", 1)):
        for group, size in (("opened", 5), ("scheduled", 3)):
            rows = data["market_cycle"][mode][group]
            c.check("market_cycle", mode+"/"+group, [(r["id"], r["before"]["pending"]) for r in rows],
                    [(i, q) for i in ids for q in (False, True) for _ in range(size)])
            for j, r in enumerate(rows):
                validate_market_step(c, f"{mode}/{group}/{j}", r, initial, True)


def validate_inheritance(c, data, catalog):
    tests = data["carry_value"]
    index = {key: grade for per_grade in catalog["signature_queries"].values()
             for grade, key in per_grade.items()}
    c.check("carry_value", "signatures", sorted(tests["chains"]), sorted(index))
    c.check("carry_value", "swaps", sorted((u["held"][0]["id"], u["held"][0]["rarity"],
            u["held"][0]["level"]) for u in tests["swaps"]), sorted(product(
            ["brace", "bash", "self_destruct", "shrink", "earthquake", "majesty"],
            rules.INHERITED, (1, 3, 5))))
    for name, rows in tests["chains"].items():
        c.check("carry_value", name, [r["held"] for r in rows],
                [[dict(id=name, rarity=index[name], level=i)] for i in range(1, 6)])
    expected_sets = [
        ["brace", "bash", "self_destruct", "earthquake", "majesty"],
        ["majesty", "ruin", "poison", "lifesteal", "revival"],
        ["timeless", "undying_soul", "colossus_descent", "majesty", "ruin"],
        ["shrink", "transfer", "pierce", "revival", "overlord"]]
    c.check("carry_value", "mixed", [r["held"] for r in tests["sets"]],
            [[dict(id=k, rarity=index[k], level=n) for k in order]
             for order in expected_sets for n in range(1, 6)])
    for name, rows in {**tests["chains"], "swaps": tests["swaps"], "sets": tests["sets"]}.items():
        for i, r in enumerate(rows):
            key = f"{name}/{i}"
            v = r["donor"]
            levels = [x["level"] for x in r["held"]]
            grades = [x["rarity"] for x in r["held"]]
            signature = catalog["signature_queries"][v["sym"]][v["grade"]]
            level = 10 if name=="swaps" else 1+sum(levels)
            gain = rules.absorb_gain(level, levels, held_grades=grades)
            c.fields("carry_value", key, v, dict(sym="A", grade="normal" if name=="swaps" else "prism",
                     absorbLV=level))
            c.fields("carry_value", key, r, dict(before=1, signature=signature, preview=gain, final=1+gain,
                     bonus=rules.inherit_value(levels, grades), level=level//3, left=1,
                     received=dict(id=signature, level=1, rarity=v["grade"])))
