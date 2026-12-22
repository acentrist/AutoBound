"""Stage 1 spin callbacks, eligibility, price order and conditional opening tests."""
from __future__ import annotations

from collections import Counter
from math import floor

from autobound.mechanics import rules
from autobound.mechanics.slots.study import interval


def spin_price(amount, *, leaf=False, rewind=False, miss=False, last=0):
    """Price query before checking credits or a separately armed X2."""
    if amount < 0 or last < 0:
        raise ValueError("Negative price or discount")
    return max(0, floor(amount * (.5 if leaf else 1)) - 25*rewind - 50*miss - last)


def purchase(coins, remaining, free, cost, *, double=False, last_discount=0):
    """One ordinary attempt. No credit or base price progression on refusal."""
    if min(coins, remaining, free, cost, last_discount) < 0:
        raise ValueError("Negative spin input")
    price = spin_price(cost, last=last_discount if remaining == 1 else 0)
    charge = 200*double + (price if not free else 0)
    began = remaining > 0 and coins >= charge
    paid = int(began and not free)
    return dict(began=began, coins=coins-charge*began, credits=free-int(began and free > 0),
                remaining=remaining-int(began), paid=paid, price=price, nextPrice=cost+50*paid,
                multiplier=1+int(double) if began else None)


def funded_detail(row):
    """Each receipt represents one successful attempt, including all its line grants."""
    n = row["config"]["trials"]
    money = []
    for label, count in sorted(row["money"].items()):
        grant, cash, price, bet, left, remaining, paid, next_price = map(int, label.split("/"))
        money.append(dict(opening=grant, before=cash, price=price, bet=bet, left=left,
                          remaining=remaining, paid=paid, next_price=next_price, trials=count))
    rates = []
    for label, count in sorted(row["breakdown"].items()):
        setup, blast, price = label.split("/")
        rates.append(dict(setup=setup, blast=blast, price=int(price), trials=count))
    receipts = []
    for label, count in sorted(row["receipts"].items()):
        phase, guaranteed, targets, total = label.split("/")
        receipts.append(dict(phase=phase, guaranteed=int(guaranteed), targets=int(targets),
                             grants=int(total), trials=count))
    def units(field):
        return sum(v["trials"]*v[field] for v in receipts)

    spend = sum((v["opening"]-v["left"])*v["trials"] for v in money)
    return dict(charges=money, pricing=rates, receipts=receipts, setup_wins=row["winsOnSetup"],
                rotation_uses=row["extras"]["cube"], followup_uses=row["extras"]["rebound"],
                guaranteed=units("guaranteed"), incidental_on_hit=units("targets")-units("guaranteed"),
                w41_spend=spend/n, w41_after=sum(v["left"]*v["trials"] for v in money)/n,
                guaranteed_per_1000g=1000*units("guaranteed")/spend)


def target_price(ids, second, setup, blast):
    """Charge after a paid setup and an optional Blast under the W40/W41 fixture."""
    if "31" in ids and second and setup == "win":
        return 0
    leaf = "11" in ids
    clock = "16" in ids and setup == "loss" and blast != "win"
    return spin_price(150 if second else 100, leaf=leaf, rewind=clock)


def validate_funded(c, key, row, result):
    cfg = row["config"]
    ids, n, second = cfg["ids"], cfg["trials"], cfg["second"]
    mult = 1+int("07" in ids)
    def check(what, a, b):
        c.check("funded", key+"/"+what, a, b)

    check("paid", cfg["funded"], True)
    check("charge-count", sum(v["trials"] for v in result["charges"]), n)
    check("receipt-count", sum(v["trials"] for v in result["receipts"]), result["step"]["count"])
    check("guaranteed", result["guaranteed"], result["multiplier_sum"])
    check("pricing-count", sum(v["trials"] for v in result["pricing"]), n)
    check("setup-count", sum(v["trials"] for v in result["pricing"] if v["setup"] == "win"),
          result["setup_wins"])
    check("blast-count", sum(v["trials"] for v in result["pricing"] if v["blast"] != "none"),
          result["blast_uses"])
    check("balance", result["w41_spend"] + result["w41_after"], 500)
    check("rotation", 0 <= result["rotation_uses"] <= n * ("25" in ids), True)
    check("follow-up", 0 <= result["followup_uses"] <= result["nudge_uses"] * ("35" in ids), True)
    money, rates, phases = Counter(), Counter(), Counter()
    for i, v in enumerate(result["charges"]):
        paid = int(second) + int(v["price"] != 0)
        cash = 500 - 100*second
        c.fields("funded", f"{key}/payment/{i}", v, dict(
            opening=500, before=cash, bet=200*(mult-1), remaining=5-int(second),
            left=cash-v["price"]-200*(mult-1), paid=paid, next_price=100+50*paid))
        money[v["price"]] += v["trials"]
    for v in result["pricing"]:
        check(v["setup"]+"/"+v["blast"], v["price"], target_price(ids, second, v["setup"], v["blast"]))
        rates[v["price"]] += v["trials"]
    check("charge-totals", dict(money), dict(rates))
    for i, v in enumerate(result["receipts"]):
        check(f"receipt/{i}", v["guaranteed"] == mult <= v["targets"] <= v["grants"], True)
        phases[v["phase"]] += v["trials"]
    for phase in ("draw", "drawTorch", "assist", "assistTorch", "cube", "cubeTorch", "rebound", "reboundTorch"):
        check("delivery/"+phase, phases[phase], sum(row[g][phase] for g in ("active", "other")))
    for i, trace in enumerate(row["sample"]):
        setup = "win" if "setupLines" in trace else "loss"
        blast = ("win" if "blastLines" in trace else "loss") if "blast" in trace else "none"
        check(f"price/{i}", trace["baseCost"], target_price(ids, second, setup, blast))
        check(f"sum/{i}", sum(trace["charges"]) + 200*(not second), trace["left"])
    for stage, name in [("rotation", "cube"), ("follow", "rebound")]:
        check(stage+"/example", stage in row, bool(row["extras"][name]))
        if stage in row:
            trace = row[stage]
            check(stage+"/grid", len(trace[name]), 9)
            check(stage+"/active", trace["reward"], mult)
            if name == "cube":
                check("rotation/coordinate", all(k in (1, 2) for k in trace["rotation"]), True)
            else:
                check("follow/reel", trace["reel"] in (1, 2, 3) and trace["direction"] == 1, True)


def summarize(trials):
    """Each setup contributes one observation even when no assist was available."""
    result = {}
    for key, row in trials.items():
        cfg = row["config"]
        n = cfg["trials"]
        a, b = row["active"], row["other"]

        def count(field):
            return a[field]+b[field]

        def conditional(group):
            return interval(group["total"], group["trials"]) if group["trials"] else None

        result[key] = dict(**cfg, step=interval(count("total"), n), spore=interval(row["applied"], n),
                           when_applied=conditional(a), otherwise=conditional(b),
                           first=count("draw"), torch=count("drawTorch"),
                           nudge=count("assist")+count("assistTorch"), wins=count("wins"),
                           torch_uses=count("torches"), nudge_uses=count("nudges"),
                           guaranteed_jokers=row["jokers"], blast_uses=row["blasts"],
                           row_uses=row["rows"], pre_blast=row["gate"], rejected=row["rejections"],
                           bet=sum(int(k)*v for k, v in row["costs"].items())/n,
                           multiplier_sum=count("multiplierSum"),
                           weighted_step_rate=count("multiplierSum")/n)
        if cfg.get("funded"):
            result[key].update(funded_detail(row), rotation=count("cube")+count("cubeTorch"),
                               followup=count("rebound")+count("reboundTorch"))
    return result


def validate_charges(c, data):
    budget = data["spin_budget"]
    c.check("charge", "rows", len(budget["start"]), 32)
    for i, row in enumerate(budget["start"]):
        c.check("charge", f"{i}/cases", len(row["cases"]), 12)
        for case in row["cases"]:
            expected = purchase(case["gold"], row["remaining"], row["free"], 100,
                                double=row["double"], last_discount=row["discount"])
            c.fields("charge", f"{i}/{case['gold']}", case, expected)
    for i, seq in enumerate(budget["sequences"]):
        price, coins, left, free, paid = 100, seq["gold"], 6, 3, 0
        for j, row in enumerate(seq["events"]):
            p = purchase(coins, left, free, price, last_discount=seq["discount"])
            paid += p["paid"]
            coins, price, left, free = p["coins"], p["nextPrice"], p["remaining"], p["credits"]
            c.fields("spin_sequence", f"{i}/{j}", row, dict(
                began=p["began"], coins=coins, price=price, remaining=left, paid=paid, free=free, count=6-left))
        c.check("spin_sequence", f"{i}/terminal", seq["events"][-1]["began"], False)
    for build, cases in data["clock_settlement"].items():
        for kind, row in cases.items():
            paid = not kind.startswith("free")
            start = 150 if paid else 100
            after = 100 if kind == "otherWave" else start
            reduction = 25 if build == "clock" and not kind.endswith("Win") else 0
            c.fields("clock_settlement", f"{build}/{kind}", row, dict(
                before=100, first=100*paid, after=start-reduction, next=after-reduction,
                cost=after-reduction, following=after+50, available=0 if paid else reduction))
    for build, cases in data["spin_discounts"].items():
        for condition, row in cases.items():
            leaf = "11" in build and condition in ("leaf", "both")
            clock = "16" in build and condition in ("loss", "both")
            c.fields("discount", (build, condition), row, dict(flat=25*clock, disc=.5*leaf))
            for cost, actual in row["examples"].items():
                expected = [spin_price(int(cost), leaf=leaf, rewind=clock, miss=bool(i & 2),
                                       last=50 if i & 5 == 5 else 0) for i in range(8)]
                c.check("discount", (build, condition, cost), actual, expected)


def validate_result(c, data, weights):
    for code, rows in data["paid_steps"].items():
        lines, jackpot = rules.evaluate(code)
        claim = rules.payout(code)
        steps = [dict(lineId=k, sym=v) for k, v in lines.items()]
        calls = ["prepareSpin"]
        if lines:
            calls.extend(["recordPaidWinningLines", "onWin", "recordPaidWinningLines", "queue"])
        calls += ["onSpinEnd", "onSpinResult", "finishSpinModifiers"]
        for mul, row in enumerate(rows, 1):
            expected = dict(coins=200*(2-mul), after=mul, won=bool(lines), essence=2*int(len(lines) >= 5),
                            queued=bool(lines) and not jackpot, events=calls)
            if steps:
                expected.update(**claim, steps=steps)
            if claim["prism"]:
                sym = steps[claim["prism"]-1]["sym"]
                expected["spawn"] = [dict(grade="prism", gradeChance=0, specialJackpot5th=True, sym=sym)]*mul
            c.fields("paid_step", f"{code}/{mul}", row, expected)
            c.check("paid_step", f"{code}/{mul}/spawn", len(row.get("spawn", [])),
                    mul if claim["prism"] else 0)
    for sym, tests in data["spore_carry"].items():
        for key, row in tests.items():
            c.fields("spore_carry", f"{sym}/{key}", row, dict(
                allowed=True, started=True, before="need_spin", pending=sym, again=None,
                active=sym if key == "same" else None, weight=.45 if key == "same" else weights[sym]+.05))
    blocked = dict(initial="need_spin", battle="battle", spinning="spinning", busy="win_seq",
                   jackpot="jackpot", lock="witch_torch", stone="stone", used="used_this_wave")
    for machine, scenarios in data["assist_gates"].items():
        by_mode = dict(blocked)
        by_mode.update(same="used_this_spin", usedBoth="used_this_spin")
        if machine == "blast":
            by_mode.update({"class": "modal", "mirror": "copycap", "same": "used_this_wave",
                            "usedBoth": "used_this_wave"})
        for name, r in scenarios.items():
            c.check("action_gate", machine+"/"+name, r[machine], by_mode.get(name, "ok"))
            if name in ("initial", "noSpins", "empty", "busy", "lock"):
                for core in ("07", "04", "12"):
                    c.check("manual_gate", f"{machine}/{name}/{core}", r["manual"][core],
                            int(name in ("initial", "empty")))


def validate(c, data, catalog):
    weights = catalog["constants"]["slot"]["symbolWeights"]
    validate_charges(c, data)
    validate_result(c, data, weights)
    for tag in ("session", "funded"):
        validate_trials(c, data, catalog, tag)


def validate_trials(c, data, catalog, tag):
    weights = catalog["constants"]["slot"]["symbolWeights"]
    for key, row in data[tag+"_trials"].items():
        cfg = row["config"]
        ids, target, n = cfg["ids"], cfg["target"], cfg["trials"]
        result = data[tag+"_rates"][key]
        key = tag+"/"+key
        if tag == "funded":
            validate_funded(c, key, row, result)
        c.check("session", key+"/flags", row["flags"], {})
        c.check("session", key+"/cores", len(set(ids)), 8)
        c.check("session", key+"/machine", all(catalog["cores"][i].get("machine", cfg["machine"])
                == cfg["machine"] for i in ids), True)
        c.check("session", key+"/all", row["active"]["trials"]+row["other"]["trials"], n)
        c.check("session", key+"/bet", row["costs"], {str(200*int("07" in ids)): n})
        wild = int("19" in ids and not cfg["second"])+int("14" in ids and (cfg["offset"]+2)%6 == 0)
        c.check("session", key+"/jokers", row["jokers"], {str(wild): n})
        c.check("session", key+"/reset", row["restored"], {f"{weights[target]:.8f}": n})
        c.check("session", key+"/applied", row["applied"], row["active"]["trials"])
        c.check("session", key+"/blasts", row["blasts"], row["applied"])
        if cfg["machine"] == "blast" and not cfg["second"]:
            c.check("session", key+"/before", row["gate"].get("ok", 0), 0)
        c.check("session", key+"/before_count", sum(row["gate"].values()), n if "45" in ids else 0)
        c.check("session", key+"/hits", result["step"]["count"], result["first"]+result["torch"]+result["nudge"]
                +result.get("rotation", 0)+result.get("followup", 0))
        c.check("session", key+"/multiplied", result["multiplier_sum"], result["step"]["count"]*(1+int("07" in ids)))
        for status in ("active", "other"):
            group = row[status]
            at = f"{key}/{status}"
            c.check("session", at+"/weights", sum(group["weights"].values()), group["trials"])
            c.check("session", at+"/steps", sum(group["targets"].values()), group["steps"])
            c.check("session", at+"/eligible", group["total"] <= group["trials"], True)
            for i, trace in enumerate(group["traces"]):
                label = f"{at}/{i}"
                phase = trace["outcome"]
                if tag == "funded":
                    c.fields("funded", label+"/receipt", trace["receipt"],
                             dict(phase=phase, award=True, guaranteed=1+int("07" in ids)))
                c.check("session_trace", label+"/step", trace[phase+"Step"], target)
                c.check("session_trace", label+"/grid", rules.evaluate(trace[phase])[1], True)
                joker = (.015 if "13" in ids else 0)+(.02 if "22" in ids else 0)
                expected = rules.prepared_weights(weights, target, trace.get("ban"), trace.get("spore"), joker)
                c.check("session_trace", label+"/mass", trace["weight"], expected[target])
