"""State changes at the wave boundary and on the next paid spin."""
from __future__ import annotations

from itertools import product
from math import floor

from autobound.mechanics.economy.sessions import purchase


def settlement(wave, win, t, dead, loot=0, bonus=0, refund=0, gameOver=False, **_):
    """Observed Endless callback for ordinary cases, with no income cores."""
    if wave < 1 or dead < 0 or t < 0:
        raise ValueError("Invalid wave parameters")
    gold = max(0, floor(loot))
    if win:
        gold += 100 + bonus + floor(max(0, 20-t)+.5) + floor(10*max(0, 1-dead/3)+.5)
    else:
        gold += 10 + (0 if gameOver else refund)
    essence = 1
    if win and wave % 5 == 0:
        essence += 5 if wave % 10 == 0 else 3
    return dict(reward=gold, grant=400, total=gold+400, essence=essence)


def cash_plan(coins, credits=0, x2_at=0, last_discount=0):
    """Spend on consecutive spins until refusal. No additional rewards, core or assist discounts."""
    if x2_at not in range(7) or min(coins, credits, last_discount) < 0:
        raise ValueError("Bad spending inputs")
    attempts = []
    base, paid = 100, 0
    for spin in range(1, 8):
        remaining = 7-spin
        step = purchase(coins, remaining, credits, base, double=spin == x2_at, last_discount=last_discount)
        paid += step["paid"]
        attempts.append(dict(before=coins, remaining=remaining, base=base, credits=credits,
                             price=step["price"], ok=step["began"], coins=step["coins"], paid=paid,
                             after=step["credits"], multiplier=step["multiplier"]))
        if not step["began"]:
            break
        coins, credits, base = step["coins"], step["credits"], step["nextPrice"]
    return attempts


def check_income(c, label, row):
    cfg = row["config"]
    given = settlement(**cfg)
    c.check("income", label+"/popups", row["pops"][:2], [given["reward"], given["grant"]])
    c.check("income", label+"/removed", row["rest"], 0)
    c.fields("income", label, row["post"], dict(
        coins=cfg.get("start", 300)+given["total"], jungsu=given["essence"],
        spinsLeft=6, paidSpinsInWave=0, spinCost=100, freeSpinCredits=cfg.get("credits", 0),
        spinsInWave=0))
    w = cfg["wave"]
    depth = w//10-3 if cfg["win"] and w >= 40 and w % 10 == 0 else None
    c.fields("income", label+"/stage", row["next"], dict(wave=w, doorDepth=depth))


def validate(c, data):
    c.check("leaf", "events", len(data["leaf_history"]), 48)
    c.check("leaf", "admissions", len(data["leaf_admission"]), 24)
    c.check("leaf", "crossed", all(r["config"].get("admitted") and not r["config"]["same"]
                                  for r in data["leaf_admission"]), True)
    for i, r in enumerate(data["leaf_history"] + data["leaf_admission"]):
        x = r["config"]
        prior_loss = not x["win"]
        reset = not x["same"]
        cleared = prior_loss and reset and x["paid"] and not x.get("admitted")
        basis = 100 if reset or not x["paid"] else 150
        flat = 25 if prior_loss and "16" in x["ids"] else 0
        quote = basis//2 - flat
        actual = (basis if cleared else basis//2) - flat
        before = 500 - 100*x["paid"] + 500*reset
        c.fields("leaf", str(i), r, dict(basis=basis, quote=quote, started=True, before=before,
                 won=x["win"], final=before-actual-200*x["x2"]))
        c.fields("leaf", str(i)+"/mods", r["mod"], dict(fixed=3, forced=["W"]*3,
                 priceDiscount=0 if cleared else .5, rewardMul=1+int(x["x2"])))
        c.check("leaf",str(i)+"/checks",[v["leaf"] for v in r["checks"][:2]],
                [.5,0 if cleared else .5])
    c.check("income", "events", len(data["wave_income"]), 237)
    for i, row in enumerate(data["wave_income"]):
        check_income(c, str(i), row)
        c.check("income", f"{i}/credits", len(row["pops"]), 2)
    c.check("wave_cash", "events", len(data["wave_cash"]), 24)
    for i, row in enumerate(data["wave_cash"]):
        check_income(c, f"cash/{i}", row)
        cfg = row["config"]
        steps = cash_plan(cfg["start"]+500, cfg["credits"], int(row["x2"]))
        c.check("wave_cash", f"{i}/count", len(row["attempts"]), len(steps))
        for j, (actual, expected) in enumerate(zip(row["attempts"], steps)):
            c.fields("wave_cash", f"{i}/{j}", actual, expected)
        spent = sum(row["pops"][2:])
        c.check("wave_cash", f"{i}/balance", row["post"]["coins"]+spent, steps[-1]["coins"])
    c.check("intake", "events", len(data["absorb_receipts"]), 22)
    for i, row in enumerate(data["absorb_receipts"]):
        trait = row.get("trait")
        gold = int(row["value"]) if trait == "18" else 0
        essence = int(row["value"]) if trait == "13" else 0
        gain = int(row["value"]) if trait == "12" else 0
        forced = [] if row["sym"] == "Joker" else [row["sym"]]*3
        c.fields("intake", str(i), row, dict(before=300, after=300+gold, calls=1, wave=41,
                 victim=row["sym"], lv=2+gain, left=1, started=True, coins=50+gold, essence=essence,
                 pops=([gold] if gold else [])+[-50, -200], spare=6, credits=0))
        c.fields("intake", str(i)+"/draw", row["mods"], dict(fixed=len(forced), forced=forced or None,
                 priceDiscount=.5, rewardMul=2, jokers=1))
    donors = data["wave_donors"]
    cases = list(product([False, True], [False, True], [*"WASMHD", "Joker"], ["W", "M", "Joker"]))
    c.check("wave_donors", "grid", sorted((r["prior"], r["leaf"], r["first"], r["second"])
                                         for r in donors), sorted(cases))
    for i, row in enumerate(donors):
        prior, leaf, a, b = (row[k] for k in ("prior", "leaf", "first", "second"))
        chosen = b if prior or a == "Joker" else a
        forced = [] if chosen == "Joker" else [chosen]*3
        cost = 50 if leaf else 100
        c.fields("wave_donors", str(i), row, dict(
            after=500, begin=500, lv=3, left=1, free=0, paid=1, price=cost, coins=300-cost,
            calls=[dict(wave=41-int(prior), sym=a), dict(wave=41, sym=b)],
            pops=[100, 400, -cost, -200]))
        c.fields("wave_donors", f"{i}/forced", row["mods"], dict(fixed=len(forced), forced=forced or None,
                 priceDiscount=.5 if leaf else 0, rewardMul=2, jokers=1))
    c.check("poor_wins", "events", len(data["poor_wins"]), 112)
    for i, x in enumerate(data["poor_wins"]):
        price = 100*x["paid"] + 200*x["bet"]
        ok = x["coins"] >= price
        remaining = x["coins"] - price*ok
        passed = ok and x["win"] and remaining <= 200
        c.fields("poor_wins", str(i), x, dict(started=ok, after=remaining, count=int(passed), done=passed,
                 signal=remaining if ok and x["win"] else None))
