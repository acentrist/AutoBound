"""Stage 1 purchases, removals, roster slots and battle-entry cash.

The stock model uses a fresh offer unless the caller explicitly marks a card sold.
All amounts are integer Gold or Essence in the units used by the corresponding callback.
"""
from __future__ import annotations

from collections import Counter
from math import floor

from autobound.mechanics.economy import offers


def interest(cash, maximum=50):
    """Tactical Interest is credited before Chalice of Greed pays its balance."""
    if cash < 0 or maximum < 0:
        raise ValueError("Cash and interest cap cannot be negative")
    return min(maximum, 10*(cash//100))


def refund(prices, level, rate):
    """Deletion uses the nominal prices of the owned levels, even after a discount."""
    if level not in range(1, len(prices)+1) or not 0 <= rate <= 1:
        raise ValueError("Invalid level or refund fraction")
    return floor(sum(prices[:level])*rate)


def trade(prices, state, cap, *, discount=False, delete=False, rate=.5):
    """A transaction changes the inventory and Essence together, or neither on denial."""
    level, stock, cash = state["level"], state["stock"], state["cash"]
    if min(cash, stock) < 0 or stock > cap or level not in range(len(prices)+1) or (level and not stock):
        raise ValueError("Invalid inventory or Essence")
    if delete:
        if not level:
            return state.copy(), "absent"
        amount = refund(prices, level, rate)
        return dict(state, stock=stock-1, level=0, cash=cash+amount), "deleted"
    if state["picked"]:
        return state.copy(), "sold"
    if level == len(prices):
        return state.copy(), "capped"
    if not level and stock >= cap:
        return state.copy(), "full"
    deal = bool(discount and not state["used"])
    amount = max(1, prices[level]-deal)
    if cash < amount:
        return state.copy(), "insufficient"
    return dict(stock=stock+int(level == 0), cash=cash-amount, used=deal or state["used"],
                level=level+1, picked=True), ("upgraded" if level else "bought")


def actions(sample, cap_level):
    """Order of the abstract actions issued on the detached screen."""
    op = sample["config"]["action"]
    if op == "cycle":
        return ["buy", "duplicate"]*cap_level + ["cap", "delete"]
    return [op]


def normalize(data, catalog):
    for entry in data["admitted_cash"]:
        if entry["payments"] == {}:
            entry["payments"] = []
    for entry in data["core_actions"]:
        if entry["config"]["ids"] == {}:
            entry["config"]["ids"] = []
        if entry["gains"] == {}:
            entry["gains"] = []
        for row in entry["steps"]:
            if row["owned"] == {}:
                row["owned"] = []
    for entry in data["shop_actions"]:
        if entry["gains"] == {}:
            entry["gains"] = []
    result = {}
    for item, definition in catalog["items_stage1"].items():
        prices = definition["prices"]
        samples = [j for j, r in enumerate(data["shop_actions"]) if r["config"]["item"] == item]
        result[item] = dict(prices=prices, samples=samples,
                            full=sum(prices), initial_discount=sum(prices)-1,
                            at_half=[refund(prices, i, .5) for i in range(1, len(prices)+1)],
                            at_upgraded=[refund(prices, i, .8) for i in range(1, len(prices)+1)])
    data["item_transactions"] = result


def validate_stock(c, data, catalog):
    stock = data["shop_actions"]
    c.check("shop_action", "items", sorted(data["item_transactions"]), sorted(catalog["items_stage1"]))
    for item, row in data["item_transactions"].items():
        c.check("shop_action", item+"/cycle", sum(stock[i]["config"]["action"] == "cycle"
                                                 for i in row["samples"]), 4)
        c.check("shop_action", item+"/price", len(row["prices"]), catalog["items_stage1"][item]["maxLevel"])
    c.check("shop_action", "operations", dict(Counter(x["config"]["action"] for x in stock)),
            {"buy": 726, "delete": 182, "cycle": 168})
    for j, entry in enumerate(stock):
        cfg = entry["config"]
        prices = catalog["items_stage1"][cfg["item"]]["prices"]
        name = f"{cfg['item']}/{j}"
        level = cfg.get("level", 0)
        expected = dict(cash=cfg["cash"], stock=cfg.get("slots", int(level > 0)),
                        level=level, picked=False, used=cfg.get("used", False))
        c.fields("shop_action", name, entry, dict(cap=6+cfg.get("plus", 0), before=expected))
        order = actions(entry, len(prices))
        c.check("shop_action", name+"/steps", len(entry["steps"]), len(order))
        changes = []
        for k, (op, actual) in enumerate(zip(order, entry["steps"])):
            if op != "duplicate":
                expected["picked"] = False
            old = expected["cash"]
            expected, outcome = trade(prices, expected, entry["cap"], discount=cfg.get("discount", False),
                                      delete=op == "delete", rate=cfg.get("rate", .5))
            c.fields("shop_trade", f"{name}/{k}/{outcome}", actual, expected)
            if expected["cash"] != old:
                changes.append(expected["cash"]-old)
        c.check("shop_action", name+"/changes", entry["gains"], changes)


def validate_cores(c, data, catalog):
    rows, defs = data["core_actions"], catalog["cores"]
    c.check("core_action", "operations", dict(Counter(v["config"]["action"] for v in rows)),
            dict(discard=80, replace=80, resume=30, skip=30, select=30, duplicate=28))
    for op in ("discard", "replace"):
        for machine in ("nudge", "blast"):
            covered = [x["config"]["old"] for x in rows
                       if x["config"]["machine"] == machine and x["config"]["action"] == op]
            c.check("core_action", op+"/"+machine, sorted(covered),
                    sorted(k for k, d in defs.items() if not d.get("machine") or d["machine"] == machine))
    for j, row in enumerate(rows):
        cfg, steps = row["config"], row["steps"]
        act = cfg["action"]
        label = f"{act}/{j}"
        cash, count, held = cfg["cash"], cfg["count"], list(cfg["ids"])
        old = cfg.get("old")
        earning = offers.TIERS.index(defs[old]["rarity"]) if old else 0
        c.check("core_action", label+"/reward", row["gains"], [earning] if earning else [])
        hand = steps[0]["offers"]
        sequence = {"replace": ["open", "1", "back", "detail", "discard", "discard", "resume", "1"],
                    "resume": ["open", "back", "resume", "1"], "skip": ["open", "skip"],
                    "discard": ["detail", "discard", "discard"]}
        c.check("core_action", label+"/order", [s["action"] for s in steps], sequence.get(act, ["open", "1"]))
        confirm = resolved = deferred = False
        for i, s in enumerate(steps):
            key = s["action"]
            if key == "back":
                deferred = True
            elif key == "resume":
                deferred = False
                c.check("core_action", label+"/returned", s["offers"], hand)
            elif key == "discard":
                if confirm:
                    held.remove(old)
                    cash += earning
                confirm = not confirm
            accepted = key == "1" and len(held) < 8 and cfg["new"] not in held
            blocked = key == "1" and len(held) >= 8 and cfg["new"] not in held
            if accepted:
                held.append(cfg["new"])
            if accepted or key == "skip":
                count += 1
                resolved = True
            active = key not in ("back", "skip") and (key != "discard" or confirm) and not accepted
            detail = key in ("discard", "detail") and active
            kind = "detail" if detail else "capacity" if len(held) == 8 else "normal"
            c.fields("core_action", f"{label}/{i}", s, dict(
                count=count, balance=cash, wait=offers.wait(count+1) if resolved else 0,
                confirm=confirm, owned=held.copy(), deferred=deferred, active=active, type=kind if active else None,
                pending=deferred or (active and not detail), denied="left" if blocked else None,
                resume=deferred and not active))


def validate(c, data, catalog):
    validate_stock(c, data, catalog)
    validate_cores(c, data, catalog)
    c.check("admission", "cases", len(data["admitted_cash"]), 200)
    for j, r in enumerate(data["admitted_cash"]):
        gain, bank = interest(r["cash"], r["maximum"]), r["bank"]*100
        remaining = 6-r["bank"]
        c.fields("admission", str(j), r, dict(
            admitted=True, at=r["cash"]+gain, chalice=bank, chaliceAfter=0, deployed=1,
            payments=[x for x in (gain, bank) if x], final=r["cash"]+gain+bank,
            remaining=remaining, sack=0, sackAfter=20*remaining, mode="battle", wave=41))
        c.fields("admission", str(j)+"/args", r["args"], dict(remainingBaseSpins=remaining, waveId=41))
    c.check("slot_limit", "cases", len(data["slot_limits"]), 152)
    for j, r in enumerate(data["slot_limits"]):
        n, heavy, capacity = r["n"], r["heavy"], 5+r["bonus"]
        slots = n+heavy
        free = max(0, capacity-slots)
        c.fields("slot_limit", str(j), r, dict(bodies=n, slots=slots, without=free, room=n+free,
                 cost=1+int(0 < n == heavy), first=n > 0 and heavy == 0 and free > 0,
                 allowed=n > heavy and free > 0))
