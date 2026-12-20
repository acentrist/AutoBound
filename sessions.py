"""Stage 1 spin callbacks, eligibility, price order and conditional opening tests."""
from __future__ import annotations

from math import floor

import rules
from study import interval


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
    for key, row in data["session_trials"].items():
        cfg = row["config"]
        ids, target, n = cfg["ids"], cfg["target"], cfg["trials"]
        result = data["session_rates"][key]
        c.check("session", key+"/flags", row["flags"], {})
        c.check("session", key+"/cores", len(set(ids)), 8)
        c.check("session", key+"/machine", all(catalog["cores"][i].get("machine", cfg["machine"])
                == cfg["machine"] for i in ids), True)
        c.check("session", key+"/all", row["active"]["trials"]+row["other"]["trials"], n)
        c.check("session", key+"/bet", row["costs"], {str(200*int("07" in ids)): n})
        wild = int("19" in ids and not cfg["second"])+int("14" in ids and cfg["offset"] == 4)
        c.check("session", key+"/jokers", row["jokers"], {str(wild): n})
        c.check("session", key+"/reset", row["restored"], {f"{weights[target]:.8f}": n})
        c.check("session", key+"/applied", row["applied"], row["active"]["trials"])
        c.check("session", key+"/blasts", row["blasts"], row["applied"])
        if cfg["machine"] == "blast" and not cfg["second"]:
            c.check("session", key+"/before", row["gate"].get("ok", 0), 0)
        c.check("session", key+"/before_count", sum(row["gate"].values()), n if "45" in ids else 0)
        c.check("session", key+"/hits", result["step"]["count"], result["first"]+result["torch"]+result["nudge"])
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
                c.check("session_trace", label+"/step", trace[phase+"Step"], target)
                c.check("session_trace", label+"/grid", rules.evaluate(trace[phase])[1], True)
                joker = (.015 if "13" in ids else 0)+(.02 if "22" in ids else 0)
                expected = rules.prepared_weights(weights, target, trace.get("ban"), trace.get("spore"), joker)
                c.check("session_trace", label+"/mass", trace["weight"], expected[target])
