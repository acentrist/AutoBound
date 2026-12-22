"""Checks for quest dispatch, stone packs, core triggers and post-spin actions."""
from __future__ import annotations

from autobound.mechanics import rules


def quest_eligible(key, q, wave):
    """Empty Stage 1 roster, explicit Endless context, 1,000 gold, both machines."""
    minimum = (11 if key in {"A04", "S03", "S06", "S07", "S08"} else
               6 if key in {"B16", "B21", "C15"} else
               2 if key in {"A10", "B10", "C10"} else 1)
    if key == "C14" and wave > 5:
        return False
    if key in {"A04", "A05", "A11", "B05", "B12", "B15", "S01", "S03", "S07", "S08"} and wave > 120:
        return False
    if key in {"B04", "C05", "C06", "C12", "C13"} and wave > 150:
        return False
    last = 9-q["target"] if q["kind"] == "streak" else 7 if key in {"A09", "B11", "C09"} else 10
    return wave >= minimum and 1+(wave-1) % 10 <= last


def event_score(key, q, payload, repeat):
    """Progress from copies of the same win message. Exclude the stone-pack dispatch."""
    if not payload.get("won") or payload.get("stonePack"):
        return 0
    lines = payload.get("newWinningLines", payload["winningLines"])
    symbols = payload["symbolsByLine"]
    families = {symbols[i-1] if isinstance(symbols, list) else symbols[str(i)] for i in lines} - {"Joker"}
    mult = {"win": int(bool(lines)), "line": len(lines),
            "assist": int(bool(payload.get("allWinningLinesAfterNudge")))}.get(q["event"], 0)
    if key == "B18":
        return int(len(lines) >= 2)
    if key == "B19":
        return int(len(families) >= 2)
    if key == "A18":
        return len(families)
    return min(mult*repeat, q["target"])


def battle_ok(key, q, variant, case):
    """A synthetic victory with independent death notices and captured final actors."""
    if variant == "lost":
        return False
    start, end = case["start"], case["ending"]
    if key == "B20":
        return end["survivors"] == 1
    fields = {k: start[k] for k in ("units", "rank1", "rank2", "evenLV", "familyCount", "maxSame", "coins")}
    fields.update({k: end[k] for k in ("hp", "deaths", "recruits")})
    fields.update(top=bool(end.get("top")), tiers=sum(t > 0 for t in start["tiers"]),
                  shop=int(variant == "shop"), nudge=int(variant == "nudge"), blast=int(variant == "blast"))
    return all(rules.quest_field(q, "nudge", k, v) for k, v in fields.items())


def quests(c, d, catalog):
    qs = catalog["quests"]
    wins = d["quest_events"]
    c.check("join", "quest events", sorted(wins["quests"]), sorted(i for i, q in qs.items() if "event" in q))
    c.check("join", "quest coverage", sorted(set(wins["quests"]) | set(d["quest_battles"])), sorted(qs))
    c.check("quest", "win inputs", len(wins["inputs"]), 12)
    for key, group in wins["quests"].items():
        c.check("quest", key+"/machines", group["nudge"], group["blast"])
        for name, payload in wins["inputs"].items():
            expected = [event_score(key, qs[key], payload, i) for i in (1, 2)]
            c.check("quest_event", key+"/"+name, group["nudge"][name], expected)
        for name, count in group["nudge"]["events"].items():
            expected = key == "C09" or (key == "C04" and name != "onSpinUsed")
            c.check("quest_event", key+"/"+name, count, int(expected))
    unit_tests = sorted(i for i, q in qs.items() if q.get("event", "").startswith(("rank", "imprint")))
    c.check("join", "quest roster", sorted(d["quest_roster"]), unit_tests)
    for key, group in d["quest_roster"].items():
        q = qs[key]
        field = q["event"]
        attr = "rank" if field.startswith("rank") else "slots" if field == "imprints2" else "highest"
        c.check("quest_roster", key, len(group), 60)
        for i, case in enumerate(group):
            current = [min(j, q["target"]) if case[attr] >= int(field[-1]) else 0 for j in (1, 2, 3)]
            c.fields("quest_roster", f"{key}/{i}", case, dict(current=current, emptyAgain=current[-1]))
    for key, group in d["quest_battles"].items():
        q = qs[key]
        target = q["target"]
        c.check("quest_battle", key+"/samples", len(set(group)-{"series"}), 13)
        for name, case in group.items():
            if name == "series":
                for mode, stages in case.items():
                    n = 0
                    for i, stage in enumerate(stages, 1):
                        failed = key == "S01" and mode == "interrupted" and i == 2
                        if mode == "interrupted" and i == 2:
                            n = n if failed else 0
                        else:
                            n = 1 if key == "B22" and mode == "repeatedLeader" else n+1
                        c.fields("quest_series", f"{key}/{mode}/{i}", stage,
                                 dict(current=n, completed=n >= target, failed=failed))
                continue
            ok = battle_ok(key, q, name, case)
            c.fields("quest_battle", key+"/"+name, case["result"],
                     dict(current=int(ok), completed=ok and target == 1, failed=not ok and q["kind"] == "gate"))
            deaths = {"oneLeft": 2, "oneDead": 1}.get(name, 0)
            c.fields("quest_battle", key+"/"+name, case["ending"], dict(
                deaths=deaths, survivors=case["start"]["units"]-(2 if name == "silent" else deaths)))
    c.check("quest_window", "machines", d["quest_windows"]["blast"], d["quest_windows"]["nudge"])
    for key, q in qs.items():
        spans = d["quest_windows"]["nudge"][key]
        covered = [i for start, last in spans for i in range(start, last+1)]
        expected = [i for i in range(1, 1001) if quest_eligible(key, q, i)]
        c.check("quest_window", key, covered, expected)
    c.check("quest_board", "samples", len(d["quest_boards"]), 19)
    stones = {v["key"]: v for v in catalog["stones"].values()}
    for group in d["quest_boards"]:
        w = group["wave"]
        cycle = ((w-1)//10+1)*10
        c.fields("quest_board", w, group, dict(finalWave=30, endlessActive=True, cycleEnd=min(29, cycle),
                 dealt=3 if w <= 25 else 0))
        for machine, row in {"default": group, **group["explicit"]}.items():
            key = f"{w}/{machine}"
            if machine != "default":
                ids = sorted(k for k, q in qs.items() if quest_eligible(k, q, w))
                c.fields("quest_board", key, row, dict(wave=w, machine=machine, cycleEnd=cycle,
                         unlimited=True, available=ids, dealt=3))
            cards = d["quest_deals"][str(w)][machine]
            c.check("quest_deal", key+"/dealt", len(cards), row["dealt"])
            c.check("quest_deal", key+"/eligible", set(cards.values()) <= set(row["available"]), True)
            if cards:
                grades = sorted(qs[k]["grade"] for k in cards.values())
                c.check("quest_deal", key+"/grades", grades in (["A", "B", "C"], ["B", "C", "S"]), True)
            for stone, item in cards.items():
                c.check("quest_deal", key+"/"+stone, item in stones[stone]["questRequirements"]["questNumbers"], True)
    c.check("quest_balance", "count", len(d["quest_balance"]), 28)
    for row in d["quest_balance"]:
        key = str(row["wave"])+"/"+str(row["gold"])
        c.check("quest_balance", key+"/coins", row["coins"], row["gold"])
        c.fields("quest_balance", key, row["slot"], dict(current=0, failed=False, deadline=row["wave"]+2))
        c.fields("quest_balance", key, row["ending"], dict(current=0, failed=row["wave"] == 41 and not row["explicit"]))
        c.check("quest_balance", key+"/signal", row["signal"]["current"], int(row["wave"] == 1 or row["explicit"]))


def stones(c, d, catalog):
    for suite in ("stone_locks", "stone_spins"):
        c.check("join", suite, sorted(d[suite]), sorted(catalog["stones"]))
    for key, stone in catalog["stones"].items():
        name = stone["key"]
        t = d["stone_locks"][key]
        nlines = {"TwinStone": 2, "ConstellationStone": 3}.get(name, 1)
        c.fields("stone_lock", key, t, dict(pending=name, result=name, finished=True))
        c.fields("stone_lock", key+"/bought", t["bought"], dict(key=name, activated=True, allowed=True, after=0))
        c.fields("stone_lock", key+"/armed", t["flags"], dict(forceWinOnce=True, stoneSpinOnce=True,
                 stoneSpinWave=41, stoneWinLinesOnce=nlines))
        for stage in ("before", "overlay", "armed", "spinning", "overlayEnd", "resultOnly", "cleared"):
            locked = stage not in ("before", "cleared")
            active = locked and stage != "resultOnly"
            allowed = [] if active else ["04", "07", "10", "12", "26", "32"] if locked else sorted(catalog["cores"])
            c.fields("stone_lock", key+"/"+stage, t[stage],
                     dict(active=active, lock=locked, block=locked, beside=active, suppressed=False))
            c.check("stone_lock", key+"/"+stage+"/unlocked", list(t[stage]["unlocked"]), allowed)

        row = d["stone_spins"][key]
        n = row["trials"]
        pick = name == "OmenStone"
        lines = n*nlines
        c.fields("stone_spin", key, row, dict(trials=100, wins=n, lines={str(nlines): n}, picks=lines if pick else 0))
        c.check("stone_spin", key+"/draws", sum(row["draws"].values()), lines)
        c.check("stone_spin", key+"/candidate", sum(row["candidateGrades"].values()), row["picks"]*3)
        rank = {"MasteryStone": "2", "GalaxyStone": "3"}.get(name, "0")
        c.check("stone_spin", key+"/rank", row["targets"], {} if pick else {rank: lines})
        expected = {k for k, p in d["stone_rules"]["stones"][key].get("effective", {}).items() if p}
        if name == "SpecialStone":
            expected.add("special")
        for phase, values in (("spin", row), *row["double"].items()):
            count = lines if phase == "spin" else 2*values["trials"]
            for attr in ("grades", "symbols"):
                c.check("stone_spin", f"{key}/{phase}/{attr}", sum(values[attr].values()), 0 if pick else count)
            c.check("stone_spin", f"{key}/{phase}/rare", set(values["grades"]) <= expected, True)
            c.check("stone_spin", f"{key}/{phase}/joker", values["symbols"].get("Joker", 0),
                    values["grades"].get("special", 0))
            if phase != "spin":
                c.check("stone_spin", f"{key}/{phase}/n", values["trials"], 0 if pick else 100)
                if phase == "W":
                    c.check("stone_spin", key+"/forced", set(values["symbols"]) <= {"W", "Joker"}, True)


def core_rewards(c, d, catalog):
    summary = d["extra_patterns"]
    c.fields("extras", "canonical", summary, dict(n=115179, won=81861, anvil=26526, mirror=5683,
             wild=163592, mismatches={}, examples={}))
    c.check("extras", "mass", sum(summary["hist"].values()), summary["n"])
    c.check("extras", "triggers", sum(int(k)*v for k, v in summary["hist"].items()), summary["wild"])
    golden = d["golden_claims"]
    order = ["normal", "advanced", "rare", "legendary", "prism"]
    ranks = {g: n for n, g in enumerate(order)}
    ranks["special"] = 0
    for a, group in golden["upgrade"].items():
        for b, grade in group.items():
            key = f"{a}/{b}"
            c.check("lever", key, grade, order[max(ranks[a], min(ranks[b], ranks[a]+1))])
            best = (a, .13) if ranks[a] >= ranks[b] else (b, .27)
            c.fields("grin", key, golden["best"][a][b], dict(grade=best[0], chance=best[1]))
    for code, samples in golden["cases"].items():
        lines, _ = rules.evaluate(code)
        c.check("lever", code+"/n", len(samples), 9)
        for cell, row in enumerate(samples):
            key = f"{code}/{cell}"
            c.fields("lever", key, row, dict(onCycle=True, max="prism"))
            for i in lines:
                hit = code[cell] != "J" and cell in rules.LINES[i-1]
                c.check("lever", key+f"/{i}", row["claims"][str(i)], "prism" if hit else False)
                c.check("lever", key+f"/{i}/again", row["repeatClaims"][str(i)], False)
        eligible = [i for i, sym in lines.items() if sym != "Joker" and any(code[j] == "J" for j in rules.LINES[i-1])]
        for grade, group in golden["grin"][code].items():
            c.check("grin", code+"/"+grade, list(group[0]), eligible[:1] if grade == "none" else [])
            c.check("grin", code+"/"+grade+"/again", list(group[1]), [])

    for machine, groups in d["echo_usage"].items():
        valid = d["echo_targets"][machine]
        c.check("echo_use", machine+"/ids", sorted(groups), sorted(set(valid)-{"32"}))
        for i, cases in groups.items():
            for mode, case in cases.items():
                selected = mode == "open" and valid[i]["eligible"]
                k = f"{machine}/{i}/{mode}"
                c.check("echo_use", k, case["selected"], selected)
                c.check("echo_use", k+"/key", case.get("key"), catalog["cores"][i]["key"] if selected else None)
                if i in {"04", "08", "20", "29", "30"} and mode in {"open", "noEcho"}:
                    n = 2 if i == "30" else 1
                    c.check("echo_use", k+"/count", case["used"], [n, n if selected else 0, 0])

    for mode, boards in d["clover_cells"].items():
        c.check("clover", mode, len(boards), 8)
        for code, rows in boards.items():
            lines, _ = rules.evaluate(code)
            c.check("clover", mode+"/"+code, len(rows), 9)
            for i, row in enumerate(rows):
                path = f"{mode}/{code}/{i+1}"
                line = next((j for j in lines if i in rules.LINES[j-1] and mode != "stone"), None)
                c.fields("clover", path, row, dict(cell=dict(row=i//3+1, col=i%3+1),
                         remaining=line is None, again=int(line is not None)))
                expected = [] if line is None else [dict(sourceKey="FourLeafClover", sym=lines[line],
                              count=2, expandedReward=True, ordinaryGradeRoll=True, lineId=line, noAbsorbEssence=False)]
                c.check("clover", path+"/extra", list(row["extra"]), expected)

    for loadout, group in {**d["repeat_wins"], **d["clover_samples"]}.items():
        ids = loadout.split()
        c.check("repeat", loadout, len(group), 10)
        previous = None
        anvil = False
        cell = group[0].get("clover")
        if "30" in ids:
            c.check("repeat", loadout+"/cell", bool(cell and 1 <= cell["row"] <= 3 and 1 <= cell["col"] <= 3), True)
        for n, row in enumerate(group, 1):
            code = row["code"]
            lines, _ = rules.evaluate(code)
            first = next(iter(lines.values()), None)
            key = f"{loadout}/{n}"
            extras = list(row["extra"])
            c.fields("repeat", key, row, dict(won=bool(lines), sym=first, repeatSize=len(extras),
                     duplicate=False, multiplier=2 if "07" in ids and n == 4 else 1))
            c.check("repeat", key+"/lines", list(row["lines"]), list(lines))
            ledger = "02" in ids and n != 10 and bool(lines)
            c.check("repeat", key+"/cascade", row.get("cascade", {}).get("lineIds", []), list(lines) if ledger else [])
            expected = []
            c.check("repeat", key+"/cell", row.get("clover"), cell)
            clover_line = None
            if lines and n != 10:
                for i in ids:
                    source = catalog["cores"][i]["key"]
                    if i == "18" and previous == first:
                        expected.append((source, first, 1, False))
                    if i == "20" and not anvil:
                        hit = next((v for v in lines.values() if v != "Joker" and code.count(v) >= 4), None)
                        if hit:
                            expected.append((source, hit, 1, True))
                            anvil = True
                    if i == "22":
                        expected.extend((source, v, 1, True) for j, v in lines.items()
                                        if any(code[h] == "J" for h in rules.LINES[j-1]))
                    if i == "30" and cell:
                        index = 3*(cell["row"]-1)+cell["col"]-1
                        clover_line = next((j for j in lines if index in rules.LINES[j-1]), None)
                        if clover_line:
                            expected.insert(0, (source, lines[clover_line], 2, False))
                            cell = None
                previous = first
            actual = [(a["sourceKey"], a["sym"], a["count"], a["noAbsorbEssence"]) for a in extras]
            c.check("repeat", key+"/order", actual, expected)
            for extra in extras:
                if extra["sourceKey"] == "FourLeafClover":
                    c.fields("repeat", key+"/clover", extra, dict(expandedReward=True, ordinaryGradeRoll=True, lineId=clover_line))


def core_economy(c, d, catalog):
    data = d["spin_economy"]
    for case, group in data["sack"].items():
        bank = 0
        for i, row in enumerate(group, 1):
            k = f"{case}/{i}"
            pending = row["left"]*20
            c.fields("sack", k, row["start"], dict(banked=bank, pending=pending))
            confirmed = pending if row["victory"] else 0
            bank += confirmed
            gold = 300 if bank >= 300 else 0
            bank -= gold
            c.fields("sack", k, row["finish"], dict(banked=bank, confirmed=confirmed, cancelled=pending-confirmed,
                     gold=gold))
            c.check("sack", k+"/balance", row["bank"], bank)
    for series, row in data["chalice"].items():
        amount = 0
        for i, (code, step) in enumerate(zip(series, row["spins"], strict=True), 1):
            amount = 0 if code == "L" else min(300, amount+100)
            c.fields("chalice", f"{series}/{i}", step, dict(first=amount, afterRepeat=amount, final=amount,
                     accepted=True, duplicate=code == "L", done=True, serial=f"41:{i}"))
        c.fields("chalice", series, row, dict(payout=amount, second=0))
    for amount, group in data["tooth"].items():
        for fee, samples in group.items():
            for i, row in enumerate(samples, 1):
                armed = i == 2 and int(amount) > 0
                used = armed and int(fee) > 0
                c.fields("tooth", f"{amount}/{fee}/{i}", row, dict(accepted=i == 2, armed=armed, pending=used,
                         consumed=used, repeatUse=False, serial=f"41:{i}"))
    for ids, series in data["clock"].items():
        for i, row in enumerate(series, 1):
            before = 25 if "16" in ids and 2 <= i <= 3 else 0
            after = 25 if "16" in ids and i <= 2 else 0
            disc = .5 if "11" in ids and i == 2 else 0
            c.fields("clock", f"{ids}/{i}", row, dict(pre=before, after=after, discount=disc,
                     applied=dict(costStepReduction=0, priceDiscount=disc)))
    for case, contract in data["mercenary"].items():
        c.check("contract", case+"/limit", contract["limit"], 3)
        for w, rows in enumerate(contract["waves"], 41):
            for n, v in enumerate(rows, 1):
                eligible = w <= 43 and (n == 1 or (n == 2 and w == 41 and case == "true"))
                path = f"{case}/{w}/{n}"
                c.check("contract", path, v["opened"], eligible)
                if eligible:
                    c.fields("contract", path, v, dict(count=3, valid=True, stale=False, copied=False,
                             done=True, duplicate=False))
                    c.fields("contract", path+"/before", v["before"], dict(cost=200, available=True))


def board_check(c, path, final, code=None, excluded=()):
    if code is not None:
        c.check("post_grid", path, final["grid"], code)
    lines, jackpot = rules.evaluate(final["grid"])
    c.check("post_grid", path+"/lines", list(final["lines"]), list(lines))
    c.check("post_grid", path+"/jackpot", final["_jackpot"], jackpot)
    expected = [i for i in lines if i not in excluded]
    c.check("post_grid", path+"/reported", list(final["reported"]), expected)
    c.fields("post_grid", path, final, dict(checked=True, won=bool(expected)))


def actions(c, d, catalog):
    counts = d["rescue_patterns"]
    c.fields("rescue", "losses", counts, dict(losses=33318, examples={}, mismatches={}))
    c.check("rescue", "population", counts["losses"] + d["extra_patterns"]["won"], d["extra_patterns"]["n"])
    c.check("rescue", "any", sum(v["n"] for v in counts["shapes"].values()), counts["losses"])
    for name, value in counts["hits"].items():
        c.check("rescue", name, sum(v["hits"].get(name, 0) for v in counts["shapes"].values()), value)
    c.check("rescue", "lamp", counts["hits"]["lamp"], counts["losses"]-counts["lamp"]["0"])
    c.check("rescue", "direction", sum(counts["direction"].values()), counts["hits"]["lamp"])
    c.check("rescue", "candle", sum(counts["hits"][f"candleColumns{i}"] for i in range(4)), counts["losses"])
    for code, group in d["swap_actions"].items():
        lines, jp = rules.evaluate(code)
        c.check("swap", code+"/n", len(group["fang"]), 0 if lines else 9)
        c.check("swap", code+"/cubes", len(group["cube"]), 4)
        for move in ("fang", "cube"):
            for cell, entry in group[move].items():
                y, x = map(int, cell.split(","))
                p = (y-1)*3+x-1
                key = f"{code}/{move}/{cell}"
                src = list(code)
                if move == "fang":
                    legal = p != 4
                    c.check("swap", key+"/legal", entry["allowed"], legal)
                    src[4], src[p] = src[p], src[4]
                else:
                    legal = not jp
                    src[p], src[p+1], src[p+4], src[p+3] = src[p+3], src[p], src[p+1], src[p+4]
                    c.fields("swap", key, entry, dict(legal=legal, plan="".join(src), completed=legal))
                if legal:
                    c.fields("swap", key, entry, dict(completed=True, repeated=False))
                    board_check(c, key, entry["final"], "".join(src), lines)

    for code, series in d["loss_order"].items():
        order = ["01", "09", "06", "17", "03", "24"]
        for n, actions in enumerate(series, 1):
            active = {"01": n == 1, "03": n == 1, "09": n == 3, "06": code != "WASMDHAWM",
                      "17": code == "WAWASMWHD", "24": code in {"WWAAMWHDW", "WAWMWASWD"}}
            c.check("post_priority", f"{code}/{n}/count", len(actions), 37)
            for ids, action in actions.items():
                pool = order if ids == "all" else ids.split("+")
                predicted = next((catalog["cores"][k]["key"] for k in order if k in pool and active[k]), "-")
                c.check("post_priority", f"{code}/{n}/{ids}", action, predicted)

    mutable = {"01": range(9), "02": (0, 1, 2), "03": (2, 5, 8), "06": (2, 5, 8),
               "09": (1, 4, 7), "17": (3,), "24": (1, 4, 7)}
    for i, series in d["respin_actions"].items():
        code = series["code"]
        c.check("respin", i+"/n", len(series["rows"]), 60)
        for n, row in enumerate(series["rows"], 1):
            key = f"{i}/{n}"
            c.check("respin", key, row["started"], True)
            final = row["final"]
            if i != "02":
                c.check("respin", key+"/plan", row["plan"]["key"], catalog["cores"][i]["key"])
            for phase in ("final", "second"):
                if phase not in row:
                    continue
                dest = row[phase]
                c.check("respin", key+"/"+phase+"/locked",
                        all(a == b or p in mutable[i] for p, (a, b) in enumerate(zip(code, dest["grid"]))), True)
                board_check(c, key+"/"+phase, dest)
            if i == "01":
                c.fields("respin", key, final, dict(_twistedBellRerolled=True, _allowCorePostEvaluateChain=True))
            elif i == "02":
                c.fields("respin", key, final, dict(_doubleLedgerCascade=True))
            elif i == "03":
                c.fields("respin", key, final, dict(_twinCherriesApplied=True, won=True))
            elif i == "06":
                c.fields("respin", key, row, dict(choice=True, selected=True, waitTicks=n+10))
                c.fields("respin", key, row["pick"], dict(rerollCol=3, lineId=1, symbol="W"))
            elif i == "09":
                c.check("respin", key+"/retry", row["retry"], not final["won"])
                c.fields("respin", key, row["plan"], dict(firstLineCount=0, secondLineCount=len(final["lines"]),
                         respinPhase=1))
                if row["retry"]:
                    c.fields("respin", key, row["retryPlan"], dict(respinPhase=2, firstLineCount=0,
                             secondLineCount=len(row["second"]["lines"])))
                    c.fields("respin", key, row["second"], dict(_completedCoreRespinPhase=2,
                             _allowCorePostEvaluateChain=True))
            elif i == "17":
                c.fields("respin", key, final, dict(grid="WAWWSMWHD", _copycapApplied=True))
            elif i == "24":
                c.fields("respin", key, row["plan"], dict(guaranteedCount=1, guaranteedLines=[4], direction=1, col=2))
                c.check("respin", key+"/lamp", 4 in final["lines"], True)
    for mode, samples in d["hammer_stops"].items():
        c.check("hammer", mode+"/n", len(samples), 22)
        for sample in samples:
            path = mode+"/"+str(sample["delay"])
            c.fields("hammer", path, sample, dict(armed=True, timeout=False, finish={"active": False}))
            c.check("hammer", path+"/seal", len(sample["fixed"]), 3 if mode in ("seal", "both") else 0)
            c.check("hammer", path+"/note", len(sample["jokers"]), int(mode in ("notes", "both")))
            for i, stop in enumerate(sample["stops"]):
                c.fields("hammer", f"{path}/{i}", stop, dict(available=True, accepted=True, repeatStop=False,
                         shift=int(stop["pos"])+1))
            board_check(c, path, sample["final"])


def nudges(c, d, catalog):
    for target, group in d["nudge_effects"].items():
        c.check("nudge_core", target+"/n", len(group), 11)
        for mode, samples in group.items():
            for n, row in enumerate(samples, 1):
                k = f"{target}/{mode}/{n}"
                c.fields("nudge_core", k, row, dict(wave=42 if n == 4 else 41, started=mode != "jackpot"))
                if mode == "jackpot":
                    continue
                event, after = row["event"], row["after"]
                cycle = mode in {"cycle", "cycleWin", "paid"}
                won = mode in {"won", "paid", "cycleWin", "unspent"}
                direction = -1 if mode == "reverse" else 1
                spent = mode not in {"rebound", "unspent"}
                incoming = after[1 if direction == 1 else 7]
                c.fields("nudge_core", k, row, dict(success=won,
                         after=rules.nudge(row["before"], 2, direction, cycle, incoming)))
                c.fields("nudge_core", k, event, dict(cycle=cycle, direction=direction, spentNudge=spent,
                         isReboundAxisFollowup=mode == "rebound", resolved=True))
                c.check("nudge_core", k+"/fresh", list(event["freshWinningLines"]),
                        [4] if mode == "paid" else [2] if won else [])
                c.check("nudge_core", k+"/reward", list(event["newRewardWinningLines"]),
                        [2] if won and mode != "paid" else [])
                once = n in (1, 4) and mode != "stone"
                money = mode not in {"stone", "joker"} and not cycle and n != 3
                c.fields("nudge_core", k+"/first", row["first"], dict(
                    refund=target in {"all", "spare"} and once and not won,
                    col=2 if target in {"all", "axis"} and once and mode != "rebound" else 0,
                    gold=50 if target in {"all", "pearl"} and money else 0,
                    crest=target in {"all", "crest"} and once and won and spent))
                c.fields("nudge_core", k+"/repeat", row["again"], dict(refund=False, col=0, gold=0, crest=False))


def gear_levels(c, d, catalog):
    c.check("gear", "coverage", sorted(d["gear_levels"]), sorted(catalog["items_stage1"]))
    for key, levels in d["gear_levels"].items():
        spec = catalog["items_stage1"][key]
        cap = spec["maxLevel"]
        c.check("gear", key+"/inputs", len(levels), cap+1)
        for base, row in enumerate(levels, 1):
            def verify(path, actual, battle=0, training=0, peddler=False):
                stats = rules.gear_level(base, cap, spec["type"], battle, training, peddler)
                lv = stats["effective"]
                values = {k: v if lv == cap+1 else spec[k][lv-1] if isinstance(spec[k], list) else spec[k]
                          for k, v in spec["gearLevel"].items()}
                c.fields("gear", path, actual, dict(**stats, values=values))
            verify(f"{key}/{base}", row["base"])
            c.check("gear", key+"/pairs", len(row["cases"]), 12)
            for cc in row["cases"]:
                b, t = cc["battle"], cc["training"]
                path = f"{key}/{base}/{b}+{t}"
                verify(path, cc["stock"], b, t)
                verify(path+"/peddler", cc["peddler"], b, t, True)
                c.fields("gear", path, cc, dict(nested=True, outer=True, restored=True))


def spore_weights(c, d, catalog):
    weights = catalog["constants"]["slot"]["symbolWeights"]
    c.check("spore", "sets", sorted(d["spore_weights"]["blast"]), ["13", "13 22", "22", "base"])
    for ids, cases in d["spore_weights"]["blast"].items():
        j = 0.015*("13" in ids) + 0.02*("22" in ids)
        c.check("spore", ids, len(cases), 6*7*7)
        for code, case in cases.items():
            target, fav, ban = code
            path = ids+"/"+code
            c.fields("spore", path, case, dict(noted=True, joker=j, crown=True if fav != "-" else None,
                     ban=True if ban != "-" else None))
            c.fields("spore", path+"/active", case["active"], rules.prepared_weights(weights, fav, ban, target, j))
            c.fields("spore", path+"/following", case["following"], rules.projected(weights, fav))


def separate(data):
    """Keep random deals and the Clover branch out of the deterministic comparison."""
    data["quest_deals"] = {}
    for group in data["quest_boards"]:
        data["quest_deals"][str(group["wave"])] = {
            m: row.pop("quests") for m, row in {"default": group, **group["explicit"]}.items()
        }
    data["clover_samples"] = {k: data["repeat_wins"].pop(k) for k in list(data["repeat_wins"]) if "30" in k.split()}


def validate(c, d, catalog):
    for check in (quests, stones, core_rewards, core_economy, actions, nudges, gear_levels, spore_weights):
        check(c, d, catalog)


def separate_shade(d):
    # Shade's direct hit roll varies per sample. All other elite fields stay comparable.
    shade = {}
    for name, row in d["elite_effects"]["single"]["shade"].items():
        shade["shade/"+name] = {k: row.pop(k) for k in ("first", "next")}
    for pair, row in d["elite_effects"]["pairs"].items():
        if "shade" in pair.split("+"):
            shade[pair] = {k: row.pop(k) for k in ("first", "next")}
    d["shade_hits"] = shade
