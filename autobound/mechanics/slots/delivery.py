"""Roster delivery from installed spin callbacks and the isolated reward update."""
from __future__ import annotations

from collections import Counter

from autobound.mechanics import rules


def payment(code, *, multiplier=1, previous=None, column=None, ids=()):
    """Measured line selection for a draw, a Torch correction or one ordinary Nudge."""
    if multiplier not in (1, 2) or (column is not None and (previous is None or column not in (1, 2, 3))):
        raise ValueError("Bad payout arguments")
    wins, _ = rules.evaluate(code)
    if previous is not None:
        old = rules.evaluate(previous)[0]
        if column is None:
            wins = {i: v for i, v in wins.items() if i not in old}
        else:
            wins = {i: v for i, v in wins.items() if i <= 5 or i == column + 5}
    claim = rules.payout(code, sum(1 << (i-1) for i in wins))
    # The update uses the last step as a fallback even when every line
    # pays a Joker. The summon callback always gives that symbol Special.
    special = (claim["prism"] or len(wins)) if claim["award"] else None
    calls = [dict(line=i, sym=symbol, n=multiplier, step=k, special=special == k)
             for k, (i, symbol) in enumerate(wins.items(), 1)]
    extras = []
    if "20" in ids:
        for sym in wins.values():
            if sym != "Joker" and code.count(sym) >= 4:
                extras.append(("ResonantAnvil", sym, 1))
                break
    if "22" in ids:
        for i, sym in wins.items():
            if any(code[pos] == "J" for pos in rules.LINES[i-1]):
                extras.append(("Wildcard", sym, 1))
    return dict(calls=calls, **claim, extras=extras,
                base=len(calls)*multiplier, guaranteed=multiplier if claim["prism"] else 0)


def deliveries(data):
    for family, file in (("board", "payout_delivery"), ("followup", "payout_followups")):
        for name, cases in data[file].items():
            for i, run in enumerate(cases):
                for phase in ("draw", "torch", "nudge"):
                    if phase in run:
                        yield file, name, i, phase, family, run


def summary(data):
    result = {}
    for file, name, i, phase, family, run in deliveries(data):
        draw, cfg = run[phase], run["config"]
        forced = [m for m in draw["members"] if m.get("forcedStep")]
        result[f"{family}/{name}/{i+1}/{phase}"] = dict(
            file=file, name=name, index=i, phase=phase, grid=draw["code"], multiplier=1+int(cfg["x2"]),
            prior=run["at"], calls=len(draw["calls"]), ids=cfg["ids"], members=len(draw["members"]),
            base=sum(c["n"] for c in draw["calls"]), extra=sum(t["count"] for t in draw.get("extras", [])),
            essence=draw["essence"], jackpot=draw["award"], forced=len(forced),
            symbol=forced[0]["symbol"] if forced else None,
            ordinary_prism=sum(m["grade"] == "prism" and not m.get("forcedStep") for m in draw["members"]),
            special_step=next((c["step"] for c in draw["calls"] if c["special"]), None),
            step=forced[0]["forcedStep"] if forced else None)
    return result


def validate(c, data, catalog):
    c.check("delivery", "pairs", len(data["payout_delivery"]), 91)
    c.check("delivery", "followups", sorted(data["payout_followups"]),
            [k+"/"+mode for k in "DMW" for mode in ("nudge", "torch")])
    c.check("delivery", "rows", len(data["delivery_totals"]), 182+6*36*2)
    grades = set(catalog["constants"]["unitGrades"]["order"])
    for file, name, i, phase, family, run in deliveries(data):
        key = f"{family}/{name}/{i+1}/{phase}"
        r, cfg = run[phase], run["config"]
        totals = data["delivery_totals"][key]
        n = 1+int(cfg["x2"])
        previous = cfg["code"] if phase != "draw" else None
        column = cfg["col"] if phase == "nudge" else None
        expected = payment(r["code"], multiplier=n, previous=previous, column=column, ids=cfg["ids"])
        if phase == "draw":
            c.fields("delivery", key+"/start", run, dict(gold=200*(2-n), at=cfg.get("prefill", 0)))
            c.check("delivery", key+"/multiplier", n, 1+i%2)
            c.check("delivery", key+"/board", r["code"], cfg["code"])
            c.check("delivery", key+"/early_essence", r["initial"], 2*int(len(expected["calls"]) >= 5))
            third = "applyWinPostEvaluate" if expected["calls"] else "applyPostEvaluate"
            c.check("delivery", key+"/hooks", run["log"], ["prepareSpin", "applyPostEvaluate", third, "onSpinResult"])
        else:
            c.check("delivery", key+"/carried", r["initial"], run["draw"]["essence"])
            c.check("delivery", key+"/action", phase, name.split("/")[1])
            if phase == "nudge":
                k = column-1
                before = cfg["code"]
                grid = list(before)
                grid[k], grid[k+3], grid[k+6] = r["code"][k], before[k], before[k+3]
                c.check("delivery", key+"/shift", r["code"], "".join(grid))
            else:
                k = cfg["code"].index("A")
                c.check("delivery", key+"/kept", r["code"][:k]+r["code"][k+1:], name[0]*8)
        c.fields("delivery", key, r, dict(award=expected["award"],
                 essence=r["initial"]+2*int(expected["award"]), calls=expected["calls"] or {}))
        c.fields("delivery", key+"/totals", totals, dict(base=expected["base"], step=expected["prism"],
                 forced=expected["guaranteed"]))
        extras = r.get("extras", {})
        certain = [(t["sourceKey"], t["sym"], t["count"]) for t in extras if t["sourceKey"] != "FourLeafClover"]
        clovers = [t for t in extras if t["sourceKey"] == "FourLeafClover"]
        expected_clover = "30" in cfg["ids"]
        c.check("delivery", key+"/extras", certain, expected["extras"])
        c.check("delivery", key+"/spent", all(t["consumed"] for t in extras), True)
        c.check("delivery", key+"/clover", [t["count"] for t in clovers], [2] if expected_clover else [])
        c.check("delivery", key+"/clover_line", all(t["sym"] in {a["sym"] for a in expected["calls"]}
                                                 for t in clovers), True)
        wanted = Counter()
        guaranteed = []
        for call in expected["calls"]:
            wanted[call["sym"]] += n
            if call["special"] and call["sym"] != "Joker":
                guaranteed.extend([call["sym"]]*n)
        for t in extras:
            wanted[t["sym"]] += t["count"]
        c.check("delivery", key+"/members", dict(Counter(m["symbol"] for m in r["members"])), dict(wanted))
        c.check("delivery", key+"/forced", [(m["symbol"], m["grade"], m["chance"], m["forcedStep"])
                                          for m in r["members"] if m.get("forcedStep")],
                [(symbol, "prism", 0, expected["prism"]) for symbol in guaranteed])
        c.check("delivery", key+"/random", all(m["chance"] > 0 for m in r["members"] if not m.get("forcedStep")), True)
        c.check("delivery", key+"/grades", all(m["grade"] in ({"special"} if m["symbol"] == "Joker" else grades)
                                             for m in r["members"]), True)
