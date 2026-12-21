"""Stage 1 stones. Stand offers, synthetic reservations and roster receipts."""
from __future__ import annotations

from collections import Counter
from itertools import combinations, product

COST = {"C": 60, "B": 120, "A": 225, "S": 0}
INDEX = {"C": 1, "B": 2, "A": 3, "S": 3}
VISIBLE = frozenset("01 02 08 09 14 15 17".split())
MODES = ("carry", "exact", "poor", "replay", "reserve", "unused")
REJECT = {"failed", "owned", "pending"}


def appearances(profile, stone):
    """A hidden menu or an empty position is never a purchase opportunity."""
    counts = [0] * profile["slots"]
    if profile["show"]:
        for row in profile["offers"]:
            for j, card in enumerate(row["offer"]):
                if card == stone:
                    counts[j] += 1
    return counts


def summary(data, catalog):
    out = {}
    for key, item in catalog["stones"].items():
        pack = data["stone_draws"][key]["pack"]
        stand = data["stand_catalog"]["full"]
        tested = data["stand_receipts"][key]
        full = appearances(stand, key)
        cases = [tag for tag in sorted(data["stone_receipts"]) if tag.startswith(key+"/")]
        out[key] = dict(name=item["name_en"], grade=item["grade"], key=item["key"],
                        price=stand["eligible"][key]["price"], reserved=tested["exact"]["ready"] > 0,
                        full_rolls=len(stand["offers"]), displayed=sum(full), positions=full,
                        grants=pack.get("lines", 1), pick=pack.get("pick", 0), rank=pack.get("rankTarget", 1),
                        prism=pack["probs"].get("prism", 0), special=pack.get("special", 0),
                        cases=cases)
    return out


def normal_charge(before, price):
    after = before.copy()
    if before["spinsLeft"] <= 0 or (before["freeSpinCredits"] <= 0 and before["coins"] < price):
        return False, after
    after["spinsLeft"] -= 1
    if before["freeSpinCredits"] > 0:
        after["freeSpinCredits"] -= 1
    else:
        after["coins"] -= price
        after["paidSpinsInWave"] += 1
        after["spinCost"] += 50
    return True, after


def validate_stand(c, data, catalog):
    menu = "stand_catalog"
    market = data[menu]
    slots = dict(off=0, one=3, two=4, full=4)
    c.check(menu, "profiles", sorted(market), sorted(slots))
    for profile, row in market.items():
        n = slots[profile]
        c.fields(menu, profile, row, dict(show=n > 0, slots=n))
        c.check(menu, profile+"/rolls", len(row["offers"]), 256)
        c.check(menu, profile+"/ids", sorted(row["eligible"]), sorted(catalog["stones"]))
        can_appear = VISIBLE if profile == "full" else {"01", "08", "14"}
        expected = "all" if profile == "full" else "off"
        for k, x in row["eligible"].items():
            grade = catalog["stones"][k]["grade"]
            c.fields(menu, profile+"/"+k, x, dict(grade=grade, price=COST[grade],
                     unlocked=data["unlock_effects"][expected]["stones"][k]["available"],
                     display=k in VISIBLE or k in ("20", "21")))
        for i, deal in enumerate(row["offers"]):
            path = f"{profile}/{i}"
            all_ids = deal["all"]
            chosen = sorted(k for k in all_ids if k)
            grades = [row["eligible"][k]["grade"] for k in all_ids[:3] if k]
            c.fields(menu, path, deal, dict(roll=i, offer=all_ids[:max(1, n)]))
            c.check(menu, path+"/first", grades, list("CBA"))
            c.check(menu, path+"/set", chosen, sorted(can_appear))
            c.check(menu, path+"/holes", all_ids[len(chosen):], [False] * (8-len(chosen)))
    for k, stone in catalog["stones"].items():
        term = "stand_receipts"
        cases = data[term][k]
        c.check(term, k+"/modes", sorted(cases), list(MODES))
        price = COST[stone["grade"]]
        slot = dict(index=INDEX[stone["grade"]], key=stone["key"])
        for name, row in cases.items():
            path = k+"/"+name
            carry = name == "carry"
            purchase = price > 0 and name != "poor"
            spent = price if purchase and not carry else 0
            start = "carry" if carry else "open"
            end = ("open" if carry else "sold") if purchase else start
            before = {"poor": max(0, price-1), "exact": price}.get(name, 1000)
            c.fields(term, path, row, dict(start=start, after=end, price=price, ready=int(purchase),
                     dealt=3-int(purchase), pending=False, again=0, gold=550, before=before,
                     reserved=None if carry else dict(price=price, key=stone["key"]),
                     bought=slot if purchase else None))
            c.fields(term, path+"/wallet", row["wallet"],
                     dict(balance=before-spent, charges=[price] if price and not carry else {}))
            if name in {"unused", "replay"}:
                c.fields(term, path, row, dict(kept=purchase, remaining=[slot["key"]] if purchase else {},
                         stand="carry" if purchase else "open"))
            if name == "replay":
                c.fields(term, path, row, dict(second=3-int(purchase), final=end, restored=slot if purchase else None))


def validate_receipts(c, data, catalog):
    group = "stone_receipts"
    ids = catalog["stones"]
    notes = data["stone_summary"]
    c.check(group, "join", sorted(ids), sorted(notes))
    expected = {"21/broke", "21/empty", "21/reference", "04/pick2", "04/pick3"}
    for k, item in ids.items():
        modes = {"first", "paid", "spent", "credit"} | REJECT
        if item["grade"] != "C":
            modes.add("fate")
        if k in VISIBLE:
            modes.add("stand")
        expected.update(k+"/"+m for m in modes)
        c.check(group, k+"/visible", notes[k]["displayed"] > 0, k in VISIBLE)
    c.check(group, "cases", sorted(data[group]), sorted(expected))
    for tag, row in data[group].items():
        k, mode = tag.split("/")
        item = ids[k]
        ix = INDEX[item["grade"]]
        ok = mode not in REJECT
        ready = int(ok and mode != "fate")
        initial = row["before"]
        c.check(group, tag+"/spent", row["owned"][ix-1], int(mode not in ("stand", "failed", "pending")))
        c.fields(group, tag, row, dict(id=k, index=ix, ready=ready, count=0, allow=True,
                 used=ok, repeatUse=False, prePrice=initial["spinCost"]))
        c.check(group, tag+"/cfg", row["cfg"]["key"], item["key"])
        prior = int(mode == "paid")
        c.fields(group, tag+"/state", initial, dict(coins=0 if mode in ("spent", "broke") else 550-100*prior,
                 spinsLeft=0 if mode in ("spent", "empty") else 6-prior, freeSpinCredits=2*int(mode == "credit"),
                 paidSpinsInWave=prior, spinsInWave=prior, spinCount=110+prior, spinCost=100+50*prior))
        if mode == "fate":
            c.fields(group, tag, row, dict(afterReward=1, granted=True))
            c.fields(group, tag, row["fate"], dict(reward="fate", depth=1, card=ix))
        elif mode == "stand":
            c.check(group, tag+"/dealt", row["dealt"], 2)
        if not ok:
            c.check(group, tag+"/unchanged", row["active"], initial)
            c.check(group, tag+"/grant", "actors" in row, False)
            continue
        c.fields(group, tag, row, dict(tick=31, started=True, postPrice=row["prePrice"],
                 overlay=False, again=False, received=initial, settled=initial))
        for key, phase in (("active", "fadein"), ("wait", "active"), ("charged", "active"), ("post", "fadeout")):
            credit = int(key in ("active", "wait"))
            c.check(group, tag+"/"+key, row[key],
                    dict(initial, phase=phase, freeSpinCredits=initial["freeSpinCredits"]+credit))
        allowed, charged = normal_charge(initial, row["prePrice"])
        c.fields(group, tag, row, dict(follow=allowed, after=charged, nextStone=False if allowed else None))
        pack = data["stone_draws"][k]["pack"]
        c.check(group, tag+"/pack", row["pack"], pack)
        count = pack.get("lines", 1)
        rank = pack.get("rankTarget", 1)
        c.fields(group, tag, row["spin"], dict(isStoneSpin=True, won=True, checked=True))
        c.check(group, tag+"/winners", len(row["spin"]["winningLines"]), count)
        c.check(group, tag+"/actors", len(row["actors"]), count)
        delivered = row["payment"]["members"]
        if "pick" in pack:
            c.fields(group, tag, row, dict(applied=True, picked=row["cfg"].get("pick", 1)))
            c.check(group, tag+"/delayed", delivered, {})
            c.check(group, tag+"/candidates", len(row["options"]), pack["pick"])
            grant = row["options"][row["picked"]-1]
            delivered = [dict(symbol=grant["sym"], grade=grant["grade"])]
        c.check(group, tag+"/paid", len(delivered), count)
        for pos, (a, grant) in enumerate(zip(row["actors"], delivered), 1):
            at = f"{tag}/{pos}"
            level = 1 if rank == 1 else catalog["constants"]["evolution"]["rankThresholds"][a["grade"]][str(rank)]
            c.fields(group, at, a, dict(absorbLV=level, grade=grant["grade"], sym=grant["symbol"],
                     rank=rank, pendingRank=None, _stoneRankTarget=None))
            chances = dict(pack["probs"], special=pack.get("special", 0))
            c.check(group, at+"/possible", chances.get(a["grade"], 0) > 0, True)
            c.check(group, at+"/joker", a["sym"] == "Joker", a["grade"] == "special")
        c.check(group, tag+"/promotions", row["promoted"], rank-1)
        c.check(group, tag+"/handoffs", len(row["choices"]), rank-1)
        for i, choice in enumerate(row["choices"], 2):
            opt = choice["options"][choice["selected"]-1]
            c.fields(group, tag, choice, dict(rank=i, applied=True))
            c.fields(group, tag, choice["before"], dict(rank=i-1, pendingRank=i))
            c.fields(group, tag, choice["after"], dict(rank=i, subclassKey=opt["id"]))


def eligible_triples(available, pairs, third):
    """Quest IDs are ordered by card position, with at most one restriction."""
    pools = [[k for k in sorted(available) if k.startswith(prefix)] for prefix in ("C", "B", third)]
    result = []
    for a in pools[0]:
        for b in pools[1]:
            if a in pairs[b]["conflicts"]:
                continue
            used = int(pairs[a]["restricted"]) + int(pairs[b]["restricted"])
            for k in pools[2]:
                if used + int(pairs[k]["restricted"]) > 1:
                    continue
                if a not in pairs[k]["conflicts"] and b not in pairs[k]["conflicts"]:
                    result.append((a, b, k))
    return result


def hand_sizes(data, catalog, checks=None):
    """Cross-check the Lua draw boundaries and construct a compact lookup."""
    from autobound.mechanics.roster.interactions import quest_eligible
    source = data["quest_hands"]
    pairs = data["quest_pairs"]
    memo = {}
    intro = {}
    for wave in range(1, 1001):
        active = tuple(k for k, d in sorted(catalog["quests"].items()) if quest_eligible(k, d, wave))
        if active not in memo:
            memo[active] = {g: eligible_triples(active, pairs, g) for g in "AS"}
        choices = memo[active]
        counts = {g: len(hands) for g, hands in choices.items()}
        intro[str(wave)] = dict(available=len(active), **counts)
        if checks is None:
            continue
        for kind, cards in source.items():
            for g in "AS":
                first = cards[wave-1][g]
                ids = ["01", "08", "14" if g == "A" else "20"]
                for rec in [first, *first.get("checks", [])]:
                    if "index" in rec:
                        ids = ["04", "11", "17" if g == "A" else "22"]
                    i = rec.get("index", 1)
                    expected = choices[g][i-1] if 0 < i <= counts[g] else ()
                    checks.fields("quest_hands", f"{kind}/{wave}/{g}/{i}", rec,
                                  dict(bound=2, combinations=counts[g], dealt=3, pools=[4, 4, 4 if g == "A" else 3],
                                       quests=list(expected), stones=ids))
    return intro


def refresh_options(pairs, available, held, seen, grades):
    """Filter a specified grade roll by fixed quests and per-grade history."""
    grades = tuple(grades)
    seen = set(seen)
    held = set(held)
    reset = set()
    remaining = {g: [k for k in available if k.startswith(g)] for g in grades}
    for g, keys in remaining.items():
        if not set(keys) - seen:
            reset.add(g)
    def legal(cards):
        chosen = held.union(cards)
        return (sum(pairs[k]["restricted"] for k in chosen) <= 1 and
                all(b not in pairs[a]["conflicts"] for a, b in combinations(chosen, 2)))
    def pool():
        options = [[k for k in sorted(remaining[g]) if k not in seen or g in reset] for g in grades]
        return [cards for cards in product(*options) if legal(cards)]
    options = pool()
    if not options and set(grades)-reset:
        reset.update(grades)
        options = pool()
    return dict(reset=sorted(reset), kept=sorted(k for k in seen if k[0] not in reset), options=options)


def quest_report(lib, wave, grade, machine, required=(), details=False, fixed=(), seen=()):
    if not 1 <= wave <= 1000 or grade not in ("A", "S"):
        raise ValueError("Use a wave in 1..1000 and optional third grade, e.g. 41/S")
    windows = lib.load("lab", "quest_windows")[machine]
    pairs = lib.load("lab", "quest_pairs")
    if not (set(required) | set(fixed) | set(seen)) <= pairs.keys():
        raise ValueError("Only quest IDs can be supplied as panel constraints")
    if len({k[0] for k in fixed}) != len(fixed) or not {k[0] for k in fixed} <= set("CB"+grade) or len(fixed) > 2:
        raise ValueError("Keep up to two quests belonging to different slots in this panel")
    if (sum(pairs[k]["restricted"] for k in fixed) > 1 or
            any(b in pairs[a]["conflicts"] for a, b in combinations(fixed, 2))):
        raise ValueError("Incompatible fixed quests")
    available = [k for k, t in windows.items() if any(a <= wave <= b for a, b in t)]
    held = {k[0]: k for k in fixed}
    roll = [g for g in "CB"+grade if g not in held]
    model = refresh_options(pairs, available, fixed, set(fixed).union(seen), roll)
    selected = []
    for choices in model["options"]:
        by_grade = held | dict(zip(roll, choices))
        triple = tuple(by_grade[g] for g in "CB"+grade)
        if set(required).issubset(triple):
            selected.append(triple)
    counts = Counter(k for hand in selected for k in hand)
    total = len(model["options"])
    return dict(wave=wave, machine=machine, grades="CB"+grade, required=list(required),
                fixed=list(fixed), seen=list(seen), reset=model["reset"],
                domain="Empty roster, all unlocks, 1000 gold. Conditional on the specified third grade.",
                valid=total, matching=len(selected), fraction=len(selected)/total if total else None,
                occurrences=dict(sorted(counts.items())),
                **(dict(triples=selected) if details else {}))


def validate_history(c, data, catalog):
    from autobound.mechanics.roster.interactions import quest_eligible
    group = "quest_history"
    pairs = data["quest_pairs"]
    definitions = catalog["quests"]
    pools = data["unlock_effects"]["all"]["pools"]
    plans = ("none", "seen", "all", "frozen", "notA", "notS", "mixed", "tiny", "clash", "even", "part", "conflict")
    cases = [f"{w}/{p}/{s}/{i}" for w in (1, 10, 41, 121, 1000) for p in plans
             for s in ("1", "2", "3", "12", "13", "23", "123") for i in (1, 2)]
    c.check(group, "grid", sorted(data[group]), sorted(cases))
    by_key = {v["key"]: k for k, v in catalog["stones"].items()}
    for name, row in data[group].items():
        wave, direction, slots = row["wave"], row["order"], row["slots"]
        active = [k for k, q in definitions.items() if quest_eligible(k, q, wave)]
        grades = [("CBS" if direction == 1 else "CBA")[i-1] for i in slots]
        model = refresh_options(pairs, active, row["before"].values(), row["seen"], grades)
        options = model["options"]
        pos = 0 if direction == 1 else -1
        selected = options[pos] if options else ()
        hand = dict(row["before"])
        for g, q in zip(grades, selected):
            d = catalog["stones"][pools[g][-1 if direction == 1 else 0]]
            hand[d["key"]] = q
        c.fields(group, name, row, dict(result=hand, n=len(slots), after=sorted(set(model["kept"]).union(selected))))
        c.check(group, name+"/tiers", sorted(catalog["stones"][by_key[k]]["grade"] for k in row["result"]),
                sorted(g[0] for g in hand.values()))
        # Only the last few generator bounds are needed. Each pair stores a
        # compressed ascending sequence. Earlier sequences include retries.
        tail = []
        for a, b in row["log"]:
            tail.extend(range(max(a, b-4), b+1))
        expected = [len(options), *(len(pools[g]) for g in grades)]
        c.check(group, name+"/bounds", tail[-len(expected):], expected)


def validate_quests(c, data, catalog):
    pairs = data["quest_pairs"]
    c.check("quest_pairs", "join", sorted(pairs), sorted(catalog["quests"]))
    c.check("quest_pairs", "restriction", sorted(k for k, row in pairs.items() if row["restricted"]),
            ["A07", "B06", "B07", "C07", "C08"])
    links = [(k, j) for k, row in pairs.items() for j in row["conflicts"]]
    c.check("quest_pairs", "paths", len(links), 316)
    c.check("quest_pairs", "symmetry", set(links) == {(b, a) for a, b in links}, True)
    c.check("quest_pairs", "self", sorted(k for k, j in links if k == j), sorted(pairs))
    c.check("quest_hands", "extent", {m: len(x) for m, x in data["quest_hands"].items()},
            {"nudge": 1000, "blast": 1000})
    c.check("quest_hands", "validated", data["panel_counts"], hand_sizes(data, catalog, c))
    group = "card_cycle"
    waves = (1, 9, 10, 11, 20, 30, 31, 40, 41, 60, 120, 121, 150, 151, 1000)
    expected = (f"{w}/{i}/{m}" for w in waves for i in (1, 2, 3)
                for m in ("active", "complete", "failed", "spent", "closed", "locked", "stand", "claim")
                if w in (40, 41) or m in ("active", "complete", "failed", "spent"))
    c.check(group, "cases", sorted(data[group]), sorted(expected))
    for tag, r in data[group].items():
        w, i, m = tag.split("/")
        wave, slot = int(w), int(i)-1
        boss = wave % 10 == 0
        redraw = m == "active"
        restore = boss and m in ("spent", "failed")
        ready = m in ("stand", "complete")
        c.fields(group, tag, r, dict(wave=wave, slot=slot+1, mode=m, cycle=10*((wave+9)//10),
                 dealt=3-int(m == "stand"), blind=False, outside=False, hit=redraw,
                 lost=0, reopen=int(restore), twice=0, use=True if m == "spent" else None))
        c.fields(group, tag, r["context"], dict(endless=True, machine="nudge", coins=550, wave=wave))
        start, after, nxt = (r[k] for k in ("before", "after", "next"))
        c.fields(group, tag+"/before", start, dict(spent=False, ready=int(ready)))
        c.fields(group, tag+"/status", start["cards"][slot], dict(can=m in ("closed", "active"),
                 owned=int(m == "spent"), bought=m == "stand"))
        c.fields(group, tag+"/redraw", after, dict(spent=redraw, ready=int(ready)))
        c.fields(group, tag+"/next", nxt, dict(spent=redraw and not boss,
                 recover=wave if boss else None, ready=int(ready)))
        if redraw:
            c.fields(group, tag, r, dict(same=False, other=False))
            c.check(group, tag+"/history", after["cards"][slot]["quest"]["id"] in start["seen"], False)
            c.check(group, tag+"/shared", any(card["can"] for card in after["cards"]), False)
        if restore:
            c.fields(group, tag+"/replace", nxt["cards"][slot], dict(owned=0, can=True))
            c.check(group, tag+"/assigned", nxt["cards"][slot]["quest"]["assignedWave"], wave+1)
        else:
            c.check(group, tag+"/keep", nxt["cards"][slot].get("quest"), after["cards"][slot].get("quest"))
        if ready:
            c.check(group, tag+"/use", r["late"], True)
            dealt = boss or m == "stand"
            grant = r["afterUse"]["cards"][slot]
            c.fields(group, tag+"/successor", grant, dict(bought=False, owned=int(not dealt), can=dealt))
            c.check(group, tag+"/age", grant["quest"]["assignedWave"], wave+int(dealt))


def validate(c, data, catalog):
    validate_stand(c, data, catalog)
    validate_receipts(c, data, catalog)
    validate_quests(c, data, catalog)
    validate_history(c, data, catalog)
