"""Replay Stage 1 preparation in receiver, donor, payment and draw order."""
from autobound.mechanics.journey.journey import arr
from autobound.mechanics.slots.draws import validate_ledger


def slots(u):
    if u.get("follower"):
        return 0
    traits = {x["id"] for x in u["traits"]}
    return 0 if "14" in traits else 1 + int("32" in traits)


def slot_count(units):
    return sum(slots(u) for u in units)


def compacted_bounty(row, award, bounties):
    """Resolve an entry-slot label only for a provable single follower substitution.

    The observer looked up a live roster index in the entry array. Replacing
    a follower can move a paid fighter left during combat. Keep the raw label
    and reject ambiguous payouts, unobserved changes and unrelated shuffles.
    """
    entry = row.get("entryIds", [])
    recorded = award.get("owner")
    actors = {u["id"]: u for u in row["field"]}
    if recorded not in entry or len(set(entry)) != len(entry) or not actors.get(recorded, {}).get("follower"):
        return None
    after = [u["id"] for u in row["finalRoster"]]
    gone = set(entry) - set(after)
    arrived = [x for x in row["combat"]["followers"] if not x["initial"]]
    if len(gone) != 1 or len(arrived) != 1:
        return None
    retired, = gone
    new, = arrived
    if (not actors.get(retired, {}).get("follower") or new["id"] in entry or not 0 < new["tick"] <= row["ticks"]
            or after != [k for k in entry if k != retired] + [new["id"]]):
        return None
    slot = entry.index(recorded)
    owner = after[slot]
    if (slot+1 >= min(len(entry), len(row["fighters"])) or owner != entry[slot+1]
            or not row["finalRoster"][-1].get("follower") or owner not in actors or actors[owner].get("follower")
            or [k for k, v in bounties.items() if v == award["amount"]] != [owner]):
        return None
    fighter = row["fighters"][slot+1]
    if (fighter["id"] != owner or fighter["sym"] != actors[owner]["symbol"]
            or fighter["result"].get("_battleKills", 0) < sum(x["amount"] == award["amount"] for x in row["credits"])):
        return None
    return dict(wave=row["wave"], label=recorded, slot=slot+1, owner=owner, amount=award["amount"],
                departed=retired, recruited=new["id"], replacement_tick=new["tick"])


def preparation(c, key, row, limit, cores):
    """Never allow a payout from a later spin to fund a current decision."""
    units = {u["id"]: u for u in row["openRoster"]}
    cash, essence = row["open"]["coins"], row["open"]["jungsu"]
    validate_ledger(c, key, dict(rows=[row], randomCalls=row["calls"].get("close", row["calls"]["battle"])))

    def admit(point, before):
        c.fields("availability", key + "/" + point, before,
                 dict(coins=cash, jungsu=essence, count=len(units), slots=slot_count(units.values())))

    def collect(grant):
        for unit in grant["joined"]:
            units[unit["id"]] = unit

    steps = arr(row["steps"])
    cursor = 0

    def transfers(phase, *, grants=False):
        nonlocal cursor, cash, essence
        while cursor < len(steps):
            x = steps[cursor]
            if x["kind"] == "intake" and x["phase"] != phase:
                break
            # Promotions from a Stone are applied before its receipt.
            # A later Stone can add a different recipient in the same phase.
            if grants and x["before"]["id"] not in units:
                break
            path = f"{key}/{phase}/{cursor}"
            uid = x["before"]["id"]
            c.check("availability", path + "/receiver", units.get(uid), x["before"])
            if x["kind"] == "intake":
                c.fields("availability", path, x, dict(cash=cash, essence=essence))
                v = x["victim"]
                c.check("availability", path + "/donor", units.pop(v["id"], None), v)
                c.check("availability", path + "/paid", not (v.get("follower") or x["before"].get("follower")), True)
                cash += x["gold"]
                essence += x["gain"]
            units[uid] = x["after"]
            cursor += 1

    transfers("open", grants=True)
    for index, stone in enumerate(row["stones"], 1):
        at = f"stone{index}"
        admit(at, stone["before"])
        if stone["used"]:
            actual = [(x["symbol"], x["grade"]) for x in stone["joined"]]
            if stone.get("omen"):
                # Choice cards are presented by the game instead of drain().
                c.check("availability", key + "/" + at + "/omen",
                        stone["stone"] == "04" and 1 <= stone["omen"] <= 3 and len(actual) == 1, True)
            else:
                c.check("availability", key + "/" + at + "/payout", actual,
                        [(x["symbol"], x["grade"]) for x in stone["draw"]["members"]])
            collect(stone)
            transfers(at, grants=True)
            admit(at + "/receipt", stone["after"])

    hire = row.get("contract")
    if hire:
        c.fields("availability", key + "/merc", hire["pre"], dict(cash=cash, bodies=len(units)))
        c.check("availability", key + "/merc/held", arr(hire["pre"]["cores"]), cores)
        if "member" in hire:
            c.fields("availability", key + "/merc", hire, dict(allowed=True, open=True))
            c.fields("availability", key + "/merc", hire["pre"], dict(available=True, cost=200))
            c.check("availability", key + "/merc/solvent", cash >= 200, True)
            candidate = hire["after"]["candidates"][hire["choice"]-1]
            u = hire["member"]
            c.check("availability", key + "/merc/choice", u["symbol"], candidate["sym"])
            cash -= 200
            units[u["id"]] = u
            c.fields("availability", key + "/merc", hire["post"], dict(cash=cash, bodies=len(units)))
    if "shop" in row:
        c.check("availability", key + "/shop", row["shop"]["initial"], essence)
        essence = row["shop"]["final"]

    held = arr(hire["post"]["cores"]) if hire and "member" in hire else cores
    for i, spin in enumerate(row["spins"], 1):
        at = f"draw{i}"
        transfers(at)
        b = spin["before"]
        admit(at, b)
        c.check("availability", key + "/" + at + "/owned", b["slots"] <= limit, True)
        cost = spin["price"] + 200 * int(bool(spin.get("double")))
        c.check("availability", key + "/" + at + "/quote", 0 <= spin["price"] <= b["spinCost"], True)
        c.check("availability", key + "/" + at + "/funded", spin["ok"], cash >= cost and b["spinsLeft"] > 0)
        if spin.get("armedHammer"):
            c.check("availability", key + "/" + at + "/hammer", "26" in held, True)
        if spin.get("double"):
            c.check("availability", key + "/" + at + "/double", "07" in held, True)
        if not spin["ok"]:
            continue
        cash -= cost
        essence = spin["after"]["jungsu"]  # Independently reconstructed in road.validate_draws.
        collect(spin)
        admit(at + "/receipt", spin["after"])
        if b["wait"] == 1:
            hand = next(h for h in row["hands"] if h["order"] == b["coreSelectionsMade"] + 1)
            held = arr(hand["after"])
    transfers("field")
    c.check("availability", key + "/finished", cursor, len(steps))
    admit("field", row["pre"])
    c.check("availability", key + "/paid-order", list(units), [u["id"] for u in row["field"]])


def identities(field):
    return {u["id"]: u for u in field if u.get("follower")}


def source(u):
    # Current combat stats can be recalculated with a new owner level.
    return {k: v for k, v in u.items() if k not in ("initial", "tick", "stats")}


def follower_history(c, key, row):
    opening = identities(row["openRoster"])
    initial = identities(row["field"])
    final = identities(row["finalRoster"])
    trace = row.get("combat", {}).get("followers", [])
    seen = {x["id"]: x for x in trace}
    c.check("followers", key + "/unique", len(seen), len(trace))
    c.check("followers", key + "/before", {uid: source(x) for uid, x in initial.items()},
            {uid: source(x) for uid, x in opening.items()})
    c.check("followers", key + "/entrants", [x["id"] for x in trace if x["initial"]], list(initial))
    tick = 0
    for x in trace:
        uid = x["id"]
        if x["initial"]:
            c.check("followers", key + "/initial", {k: v for k, v in x.items() if k not in ("initial", "tick")},
                    initial.get(uid))
        c.check("followers", key + "/arrival", tick <= x["tick"] <= row["ticks"] and
                x["initial"] == (x["tick"] == 0), True)
        tick = x["tick"]
    for uid, unit in final.items():
        c.check("followers", key + "/origin", source(unit), source(seen.get(uid, {})))
    c.check("followers", key + "/limit", max(len(initial), len(final)) <= 4, True)
    return dict(new=[u["id"] for u in trace if not u["initial"]], left=sorted(set(initial) - set(final)),
                stayed=sorted(set(initial) & set(final)), added=sorted(set(final) - set(initial)),
                at_cap=len(initial) == len(final) == 4 and initial.keys() != final.keys())
