"""Inspect connected Stage 1 experiments. Each observation is one detached sequence.

Do not pool waves as independent draws. A terminal loss and a non-terminal
end of observation at the declared horizon are different outcomes.
"""
from __future__ import annotations

from collections import defaultdict
from statistics import mean, median

from autobound.mechanics import rules
from autobound.mechanics.combat import formations
from autobound.mechanics.economy import budget, offers
from autobound.mechanics.economy.transactions import interest
from autobound.mechanics.journey.journey import (
    arr,
    validate_market_step,
    validate_steps,
)
from autobound.mechanics.slots import comeback, seal
from autobound.mechanics.slots.study import interval


def acquired(row):
    """Bodies newly supplied by a paid or free draw, a quest or a confirmed hire."""
    for stone in row.get("stones", []):
        if stone["used"]:
            for unit in stone["joined"]:
                yield "stone", unit
    hire = row.get("contract", {})
    if hire.get("member"):
        yield "hire", hire["member"]
    for spin in row["spins"]:
        if spin["ok"]:
            for unit in spin["joined"]:
                yield "slot", unit


def all_hands(row):
    for hand in row["hands"]:
        yield "countdown", hand
    for hand in row.get("door", {}).get("hands", []):
        yield "door", hand


def completed(unit):
    return unit["grade"] == "prism" and len(unit["imprints"]) == 5 and all(
        t["level"] == 5 for t in unit["imprints"])


def draw_view(spin):
    """Separate generated cells, explicit overlays, the pending board and the first visible result."""
    if not spin["ok"]:
        raise ValueError("No grid for a refused draw")
    generated = spin["generated"]
    overlaid = comeback.apply_cells(generated, spin["forced"])
    pending = spin["prepared"]
    first = spin["stages"][0]["code"]

    def describe(a, b):
        if a == b:
            return "same"
        if sum(x != y for x, y in zip(a, b)) == 1:
            return "single"
        for col in (1, 2, 3):
            for direction in (1, -1):
                if rules.nudge(a, col, direction, True) == b:
                    return "rotate"
        return "other"

    return dict(generated=generated, overlaid=overlaid, pending=pending, visible=first,
                preparation=describe(overlaid, pending), reveal=describe(pending, first),
                source_lines=len(rules.evaluate(generated)[0]), fixed_lines=len(rules.evaluate(overlaid)[0]),
                pending_lines=len(rules.evaluate(pending)[0]), initial_lines=len(rules.evaluate(first)[0]),
                delayed=spin["admitEssence"]-spin["before"]["jungsu"],
                initial=spin["stages"][0]["initial"]-spin["admitEssence"])


def check_grids(c, where, spin):
    v = draw_view(spin)
    for k in ("generated", "overlaid", "pending", "visible"):
        c.check("run_board", where+"/"+k, comeback.board(v[k]), v[k])
    c.check("run_board", where+"/placements", len(spin["forced"]),
            spin["mods"]["fixed"]+spin["mods"]["jokers"])
    if spin["before"]["pending"]:
        c.check("run_board", where+"/comeback", v["source_lines"] > 0, True)
    if v["preparation"] == "single":
        c.fields("run_board", where, v, dict(fixed_lines=0, pending_lines=1))
    if v["reveal"] == "rotate":
        c.check("run_board", where+"/rotation", v["pending_lines"]==0 and v["initial_lines"]>0, True)
    c.check("run_board", where+"/cost", v["delayed"] in (0, 1), True)
    c.check("run_board", where+"/gain", v["initial"] in (0, 1, 2), True)


def wave_view(row, opts):
    """A compact report with actual receipts. Every rate has a sequence-level denominator."""
    start = row["open"]
    pre = row["pre"]
    end = row.get("after", row["close"])
    field = arr(row["field"])
    target = row.get("target", opts["target"])
    casts = [s for s in row["spins"] if s["ok"]]
    settled = [t for s in casts for t in s["stages"]]
    forced = [v for t in settled for v in t["members"] if v.get("forcedStep")]
    hands = list(all_hands(row))
    incoming = list(acquired(row))
    prism = [(kind, unit) for kind, unit in incoming if unit["grade"] == "prism"]
    intakes = [x for x in row["steps"] if x["kind"] == "intake"]
    multi = sum(sum(v["grade"]=="prism" for v in q["joined"]) >= 2 for q in casts)
    pairs = sum(sum(bool(v.get("forcedStep")) for t in q["stages"] for v in t["members"]) >= 2
                for q in casts)
    pending = [s for s in casts if s["before"]["pending"]]
    overlap = [s for s in pending if s["mods"]["fixed"] >= 3]
    delayed = (sum(s["admitEssence"]-s["before"]["jungsu"] for s in casts)
               + row["start"]["jungsu"]-pre["jungsu"])
    drawn_essence = sum(s["stages"][0]["initial"]-s["admitEssence"] for s in casts)
    awarded_essence = sum(t["essence"]-t["initial"] for t in settled)
    shop = row.get("shop", {})
    held = row.get("door", row)["held"]
    event = row["event"]
    actors = [u for u in field if u["grade"] == "prism"]
    return dict(
        wave=row["wave"], source=row["source"], outcome="win" if event["victory"] else "loss",
        terminal=end["terminal"], hp=start["hp"], hp_left=end["hp"], elapsed=event["duration"],
        deaths=event["allyDeaths"], gold=start["coins"], before_battle=pre["coins"],
        gold_left=end["coins"], essence=start["jungsu"], essence_left=end["jungsu"],
        battle_income=row["settle"]["coins"]-row["start"]["coins"],
        interest=row["start"]["coins"]-pre["coins"], ready=pre["count"], slots=pre["slots"],
        door=row.get("door", {}).get("grant"), spins=len(casts), paid=pre["paidSpinsInWave"],
        declined=len(row["spins"])-len(casts), paid_gold=sum(s["before"]["coins"]-s["balance"] for s in casts),
        doubled=sum(s["mods"]["rewardMul"] == 2 for s in casts),
        assists=sum(bool(s.get("reel") or s.get("blast")) for s in casts),
        target=target, target_fixed=sum(arr(t["mods"].get("forced")).count(target) >= 3 for t in casts),
        jackpots=sum(t["award"] for t in settled), guaranteed=len(forced),
        target_guaranteed=sum(t["symbol"] == target for t in forced),
        multi=multi, guaranteed_pairs=pairs, lever=len(pending), deferred=int(bool(row.get("deferred"))),
        lever_fixed=len(overlap), lever_blank=sum(not s["stages"][0]["calls"] for s in pending),
        lever_fixed_blank=sum(not s["stages"][0]["calls"] for s in overlap),
        reveal_credit=drawn_essence, jackpot_credit=awarded_essence, delayed_echo=delayed,
        received=len(incoming), new_prism=len(prism), stone_prism=sum(k == "stone" for k, _ in prism),
        prism=len(actors), developed=sum(completed(u) for u in actors),
        level=max((u["level"] for u in field), default=0),
        prism_level=max((u["level"] for u in actors), default=0),
        reserved=row.get("reserve"), redeemed=row.get("redeem"),
        hires=int("member" in row.get("contract", {})), stones=sum(t["used"] for t in row.get("stones", [])),
        purchases=sum("id" in a for a in shop.get("actions", [])),
        shop_cost=shop.get("initial", 0)-shop.get("final", 0),
        intakes=len(intakes), absorbed_prism=sum(x["victim"]["grade"] == "prism" for x in intakes),
        promotions=sum(x["kind"] == "promotion" for x in row["steps"]),
        awakenings=sum(x["kind"] == "awakening" for x in row["steps"]),
        hands=len(hands), rerolls=sum(len(h["tries"])-1 for _, h in hands),
        redraw_cost=sum(h["cost"] for _, h in hands), swaps=sum("replaced" in h for _, h in hands),
        skipped=sum(bool(h.get("skip")) for _, h in hands), held=arr(held),
        targets=len(set(opts["targets"]).intersection(held)))


SUMS = """spins paid declined paid_gold doubled assists target_fixed jackpots guaranteed target_guaranteed
    multi guaranteed_pairs lever deferred lever_fixed lever_blank lever_fixed_blank reveal_credit jackpot_credit delayed_echo
    received new_prism stone_prism hires stones purchases shop_cost intakes absorbed_prism promotions
    awakenings hands rerolls redraw_cost swaps skipped battle_income interest""".split()
PEAKS = ["ready", "slots", "targets", "level", "prism", "prism_level", "developed"]
MILESTONES = ["new_prism", "multi", "guaranteed_pairs", "guaranteed", "target_guaranteed", "developed", "awakenings", "swaps", "door"]


def sample(d):
    rows = [wave_view(r, d["opts"]) for r in d["rows"]]
    last = rows[-1]
    granted = d["opts"].get("control", False)
    return dict(
        policy=d["name"], seed=d["seed"], machine=d["machine"], map=d["map"], profile=d["mode"],
        panel=next((k for k, labels in PANELS.items() if d["seed"] in labels), "control"),
        fixture="granted" if granted else "empty" if d["opts"].get("empty") else "from_start", first=rows[0]["wave"], last=last["wave"],
        terminal=last["terminal"], horizon=rows[0]["wave"]+d["opts"]["waves"]-1,
        waves=len(rows), wins=sum(v["outcome"] == "win" for v in rows),
        survived=len(rows)-int(last["terminal"]), doors=sum(bool(v["door"]) for v in rows),
        gold=last["gold_left"], essence=last["essence_left"], hp=last["hp_left"], held=last["held"],
        reserved=sum(bool(v["reserved"]) for v in rows), redeemed=sum(bool(v["redeemed"]) for v in rows),
        reached={k: next((v["wave"] for v in rows if v[k]), None) for k in MILESTONES},
        peak={k: max(v[k] for v in rows) for k in PEAKS},
        **{k: sum(v[k] for v in rows) for k in SUMS})


def group(samples):
    """Restricted survival counts measure waves survived, including recoverable losses."""
    n = len(samples)
    first = samples[0]
    def odds(condition):
        return interval(sum(bool(condition(r)) for r in samples), n)
    survival = [v["survived"] for v in samples]
    return dict(
        n=n, machine=first["machine"], first=first["first"], horizon=first["horizon"], fixture=first["fixture"],
        terminal=sum(v["terminal"] for v in samples), survived_mean=mean(survival), survived_median=median(survival),
        survived_min=min(survival), survived_max=max(survival),
        still_active={str(w): odds(lambda r: r["first"]+r["survived"] > w)
                      for w in (10, 20, 30, 40, 45, 50, 54, 60, 70, 80, first["horizon"])
                      if first["first"] <= w <= first["horizon"]},
        first_event={k: odds(lambda r: r["reached"][k] is not None) for k in MILESTONES},
        full_set=odds(lambda r: r["peak"]["targets"] == 8),
        totals={k: sum(v[k] for v in samples)
                for k in [*SUMS, "waves", "reserved", "redeemed", "wins", "doors"]})


def contrast(treated, baseline):
    """Nominal seed matches. Draw sequences can diverge after different choices."""
    def index(rows):
        result = {v["seed"]: v for v in rows}
        if len(result) != len(rows):
            raise ValueError("Repeated seed in one policy")
        return result
    a, b = index(treated), index(baseline)
    if not a or a.keys() != b.keys():
        raise ValueError("Policies need an identical nonempty seed panel")
    pairs = []
    for seed in sorted(a):
        u, v = a[seed], b[seed]
        if any(u[k] != v[k] for k in ["map", "profile", "first", "horizon", "fixture"]):
            raise ValueError("Incompatible observation windows")
        pairs.append(dict(seed=seed, **{k: u[k]-v[k] for k in (
            "survived", "wins", "spins", "paid_gold", "new_prism", "guaranteed", "doors")}))
    s = [v["survived"] for v in pairs]
    return dict(reference=baseline[0]["policy"], n=len(pairs), longer=sum(t > 0 for t in s),
                equal=s.count(0), shorter=sum(t < 0 for t in s), mean_delta=mean(s), pairs=pairs)


def target_opportunities(d):
    """One planned target position per wave, including missed and refused positions.

    The offer after a spin cannot affect that spin. Reconstruct the pre-spin
    inventory using the selection count and the next hand's 'before' field.
    A position that was not attempted has no pre-spin inventory observation.
    """
    opts = d["opts"]
    if opts.get("control") or opts.get("empty"):
        return []
    result = []
    reserve = None
    for row in d["rows"]:
        position = 2 if row.get("deferred") else opts["consumeAt"]
        target = row.get("target", opts["target"])
        draw = row["spins"][position-1] if position <= len(row["spins"]) else None
        accepted = bool(draw and draw["ok"])
        status = "accepted" if accepted else "refused" if draw else "not_reached"
        held = []
        if draw:
            completed = draw["before"]["coreSelectionsMade"]
            next_hand = next((h for h in row["hands"] if h["order"] > completed), None)
            held = arr(next_hand["before"] if next_hand else row["held"])
        mods = draw["mods"] if accepted else {}
        stages = draw["stages"] if accepted else []
        forced = [u for t in stages for u in t["members"] if u.get("forcedStep")]
        aimed = sum(u["symbol"] == target for u in forced)
        fixed = arr(mods.get("forced")).count(target) >= 3
        doubled = mods.get("rewardMul") == 2
        charged = draw["before"]["coins"]-draw["balance"] if accepted else 0
        donor = row.get("redeem")
        carried = bool(donor and reserve == donor)
        sealed = "15" in held
        ready = accepted and sealed and carried and fixed
        result.append(dict(wave=row["wave"], position=position, target=target, status=status,
                           held=held, target_cores=len(set(held).intersection(opts["targets"])),
                           reserve=reserve, consumed=donor, carried=carried, seal=sealed,
                           bet_owned="07" in held, fixed=fixed, doubled=doubled, ready=ready,
                           paid=charged, jokers=mods.get("jokers", 0), joker_chance=mods.get("jokerChance", 0),
                           named_ban=draw.get("ban") if draw else None, assisted=bool(accepted and (
                               draw.get("reel") or draw.get("blast"))),
                           awarded=sum(x["award"] for x in stages), guaranteed=len(forced), aimed=aimed,
                           incidental=sum(u["grade"] == "prism" for u in draw["joined"])-len(forced)
                           if accepted else 0))
        reserve = row.get("reserve")
    return result


def target_counts(rows):
    """Keep attempt counts separate from the number of bodies delivered."""
    seen = [t for t in rows if t["status"] == "accepted"]
    ready = [t for t in seen if t["ready"]]
    bet = [t for t in ready if t["doubled"]]
    return dict(waves=len(rows), not_reached=sum(t["status"] == "not_reached" for t in rows),
                refused=sum(t["status"] == "refused" for t in rows), accepted=len(seen),
                reserved=sum(bool(t["reserve"]) for t in rows), consumed=sum(t["carried"] for t in rows),
                seal=sum(t["seal"] for t in seen), full_set=sum(t["target_cores"] == 8 for t in seen),
                carried_and_seal=sum(t["seal"] and t["carried"] for t in seen),
                fixed=sum(t["fixed"] for t in seen), fixed_and_bet=sum(t["fixed"] and t["doubled"] for t in seen),
                ready=len(ready), bet=len(bet), note=sum(t["jokers"] >= 1 for t in bet),
                bet_set=sum(t["target_cores"] == 8 for t in bet),
                hit=sum(t["aimed"] > 0 for t in bet), pairs=sum(t["aimed"] >= 2 for t in bet),
                all_pairs=sum(t["aimed"] >= 2 for t in seen), guaranteed=sum(t["guaranteed"] for t in seen),
                targeted=sum(t["aimed"] for t in seen), incidental=sum(t["incidental"] for t in seen),
                gold=sum(t["paid"] for t in seen), bet_gold=sum(t["paid"] for t in bet),
                **(seal.counts(rows) if rows and "attributed" in rows[0] else {}))


def validate_target(c, key, v, data):
    seq = data["target_windows"][key]
    seal.validate_trace(c, key, data["road"][key], data["seal_events"][key], seq)
    if v["fixture"] != "from_start":
        c.check("run_window", key+"/excluded", seq, [])
        return
    c.check("run_window", key+"/coverage", len(seq), v["waves"])
    rows = data["road"][key]["rows"]
    counts = target_counts(seq)
    c.check("run_window", key+"/redeemed", counts["consumed"], v["redeemed"])
    for k, total in (("gold", "paid_gold"), ("targeted", "target_guaranteed"),
                     ("guaranteed", "guaranteed"), ("all_pairs", "guaranteed_pairs")):
        c.check("run_window", key+"/"+k, counts[k] <= v[total], True)
    for t,r in zip(seq, rows, strict=True):
        pos, w = t["position"], r["wave"]
        label = f"{key}/{w}"
        if t["consumed"]:
            intake = [x for x in r["steps"] if x["kind"] == "intake" and x["victim"]["id"] == t["consumed"]]
            c.check("run_window", label+"/donor", len(intake), 1)
            if intake:
                c.check("run_window", label+"/symbol", intake[0]["victim"]["symbol"], t["target"])
                c.check("run_window", label+"/timing", intake[0]["phase"], f"draw{pos}")
        if t["status"] == "not_reached":
            c.check("run_window", label+"/skipped", len(r["spins"]) < pos, True)
            continue
        s = r["spins"][pos-1]
        c.check("run_window", label+"/seal", t["seal"], s["bloodline"])
        if t["status"] != "accepted":
            continue
        c.check("run_window", label+"/bet", t["doubled"] and not t["bet_owned"], False)
        c.check("run_window", label+"/income", t["incidental"] >= 0, True)
        c.check("run_window", label+"/fixed", t["fixed"] and not t["seal"], False)
        c.check("run_window", label+"/eligibility", t["ready"] and not t["reserve"], False)


def normalize(data):
    config, samples, groups = {}, {}, defaultdict(list)
    for key, d in data["road"].items():
        if "fail" in d or "error" in d:
            raise ValueError(f"Failed series {key}")
        v = samples[key] = sample(d)
        name = v["policy"]
        cfg = dict(opts=d["opts"], profile=d["mode"], machine=d["machine"], map=d["map"], geometry=d["geometry"])
        if config.setdefault(name, cfg) != cfg:
            raise ValueError(f"Inconsistent policy configuration for {name}")
        groups[name].append(v)
    windows = data["target_windows"] = {k: target_opportunities(v) for k,v in data["road"].items()}
    trace = data["seal_events"] = {k: seal.trace(v) for k,v in data["road"].items()}
    for key, series in windows.items():
        seal.match(series, trace[key])
    data["target_counts"] = {k: target_counts([t for key, s in samples.items()
                                              if s["policy"] == k for t in windows[key]])
                             for k, rows in groups.items() if rows[0]["fixture"] == "from_start"}
    data["road_config"] = config
    data["road_samples"] = samples
    data["road_rates"] = {k: group(rows) for k, rows in groups.items()}
    data["road_panels"] = {k: {p: group([r for r in rows if r["panel"] == p])
                                  for p in PANELS if any(r["panel"] == p for r in rows)}
                           for k, rows in groups.items() if rows[0]["fixture"] == "from_start"}
    data["road_pairs"] = {k: contrast(rows, groups["mixed"]) for k, rows in groups.items()
                          if rows[0]["fixture"] == "from_start" and k != "mixed"}

def next_countdown(source, wait, position, total, counter):
    """After hand counter, restore a paused clock or schedule the next ordinary draw."""
    if source == "countdown":
        return offers.wait(counter+1)
    if source != "door" or not 1 <= position <= total or wait is None or wait < 0:
        raise ValueError("Invalid door hand")
    if position < total:
        return 0
    return wait or offers.wait(counter+1)


def validate_hands(c, key, d, definitions, source, rows, balance, wait):
    """Replay each three-card deal, refresh and inventory change in order."""
    owned, counter, free = balance
    owned = list(owned)
    opts = d["opts"]
    order = opts["targets"] + opts.get("other", [])
    def priority(k):
        return len(order)-order.index(k) if k in order else 0
    for i, h in enumerate(rows, 1):
        name = f"{key}/{source}/{i}"
        counter += 1
        c.check("run_hand", name+"/before", arr(h["before"]), owned)
        c.fields("run_hand", name, h, dict(order=counter, wait=0, retries=free))
        if h.get("fixture"):
            c.check("run_hand", name+"/fixture", opts.get("control", False), True)
            c.check("run_hand", name+"/deal", h["tries"][0]["cards"], opts["firstHand"])
        essence, credits = h["initial"], free
        for j, trial in enumerate(h["tries"]):
            local = f"{name}/{j}"
            cards = trial["cards"]
            c.check("run_hand", local+"/size", len(cards), 3)
            c.check("run_hand", local+"/unique", len(set(cards)), len(cards))
            c.check("run_hand", local+"/available", all(k not in owned and
                       definitions[k].get("machine", d["machine"]) == d["machine"] for k in cards), True)
            c.check("run_hand", local+"/legend", sum(definitions[k]["rarity"]=="L" for k in cards) <= 1, True)
            cost = 0 if free else j+1
            c.check("run_hand", local+"/price", trial["price"], cost)
            if j+1 < len(h["tries"]):
                essence -= cost
                free = max(0, free-1)
                c.check("run_hand", local+"/budget", essence >= 0 and h["initial"]-essence <= opts["redraw"], True)
        c.fields("run_hand", name, h, dict(remaining=free, free=credits-free, cost=h["initial"]-essence))
        best = max(cards, key=priority)
        old = min(owned, key=priority) if len(owned) == 8 else None
        take = priority(best) > priority(old)
        if take and old:
            owned.remove(old)
            essence += offers.TIERS.index(definitions[old]["rarity"])
        if take:
            owned.append(best)
        c.fields("run_hand", name, h, dict(grant=best if take else None, skip=None if take else True,
                 replaced=old if take else None, final=essence,
                 next=next_countdown(source, wait, i, len(rows), counter)))
        c.check("run_hand", name+"/after", arr(h["after"]), owned)
    return owned, counter, free


def validate_roster(c, key, row, units, seen, catalog):
    """Track identities through grants, transfers, promotions and battle entry."""
    for origin, u in acquired(row):
        uid = u["id"]
        c.check("run_roster", f"{key}/{origin}/{uid}", uid in seen, False)
        seen.add(uid)
        units[uid] = u
    steps = arr(row["steps"])
    validate_steps(c, key, steps, catalog)
    for i, step in enumerate(steps):
        before = step["before"]
        name = f"{key}/{i}"
        c.check("run_roster", name+"/owner", units.get(before["id"]), before)
        if step["kind"] == "intake":
            v = step["victim"]
            c.check("run_roster", name+"/distinct", before["id"] != v["id"], True)
            c.check("run_roster", name+"/victim", units.pop(v["id"], None), v)
        units[before["id"]] = step["after"]
    field = arr(row["field"])
    c.check("run_roster", key+"/body", len(units), len(field))
    c.check("run_roster", key+"/roster", units, {u["id"]: u for u in field})
    heavy = sum(t["id"] == "32" for u in field for t in u["traits"])
    c.fields("run_roster", key, row["pre"], dict(count=len(field), slots=len(field)+heavy))
    c.check("run_roster", key+"/actors", len(row["fighters"]), len(field))
    for u, actor in zip(field, row["fighters"]):
        c.fields("run_roster", key+"/deployed", actor, dict(id=u["id"], sym=u["symbol"], grade=u["grade"],
                 rank=u["rank"], absorbLV=u["level"]))
    if row.get("reserve"):
        c.check("run_roster", key+"/reserve", row["reserve"] in units, True)


def validate_door(c, key, event, balance, d, cores):
    before, after, end = (event[k] for k in ("before", "after", "final"))
    depth = event["depth"]
    reward = event["grant"]
    ref = rules.depth(depth)
    c.fields("run_door", key, before, dict(finished=30+depth*10, door=depth, terminal=False))
    c.check("run_door", key+"/selection", event["cards"][event["pos"]-1]["reward"], reward)
    choices = {t["reward"] for t in event["cards"]}
    c.check("run_door", key+"/size", len(choices), 3)
    c.check("run_door", key+"/choice", reward, d.get("expected_reward", "core" if "core" in choices else "gold"))
    n = (ref["picks"] if reward == "core" else 0) + int(before["wait"] == 0)
    c.check("run_door", key+"/hands", len(event["hands"]), n)
    c.fields("run_door", key, after, dict(door=None, coins=before["coins"]+(ref["gold"] if reward=="gold" else 0),
             jungsu=before["jungsu"]+(ref["essence"] if reward=="essence" else 0),
             wait=0 if n else before["wait"]))
    owned, counter, free = validate_hands(c, key, d, cores, "door", event["hands"], balance, before["wait"])
    c.check("run_door", key+"/held", arr(event["held"]), owned)
    cash = after["jungsu"]
    for h in event["hands"]:
        c.check("run_door", key+"/cash", h["initial"], cash)
        cash = h["final"]
    resume = next_countdown("door", before["wait"], n, n, counter) if n else before["wait"]
    c.fields("run_door", key, end, dict(door=None, wait=resume, coreSelectionsMade=counter,
             coreFreeRerollsRemaining=free, coins=after["coins"], jungsu=cash))
    return owned, counter, free

def validate_shop(c, key, row, catalog, stock, items):
    """Follow the on-screen deal, sold positions and discounted purchase, wave by wave."""
    s = row.get("shop")
    if s:
        visit = s["visit"]
        c.check("run_shop", key+"/open", visit["id"], row["wave"]-1)
        if stock:
            c.check("run_shop", key+"/previous", visit["before"], stock)
        validate_market_step(c, key, visit, 1, False)
        c.check("run_shop", key+"/inventory", arr(s["previous"]), items)
        deals = s["deals"]
        cash = s["initial"]
        page = 0
        stock = visit["after"].copy()
        levels = {x["id"]: x["level"] for x in items}
        used = bool(levels)
        c.fields("run_shop", key+"/deal", deals[0], dict(stock, used=used))
        for j, action in enumerate(s["actions"]):
            where = f"{key}/{j}"
            c.fields("run_shop", where, action, dict(start=cash, deal=page+1, price=stock["price"],
                     free=stock["pending"]))
            if "pos" in action:
                pos = action["pos"]
                bought = stock["cards"][pos-1]
                c.check("run_shop", where+"/card", action["id"], bought)
                c.check("run_shop", where+"/sold", pos in stock["sold"], False)
                level = levels.get(bought, 0)
                definition = catalog["items_stage1"][bought]
                price = max(1, definition["prices"][level]-int(not used))
                cash -= price
                used = True
                stock["sold"] = sorted([*arr(stock["sold"]), pos])
                levels[bought] = level+1
                c.check("run_shop", where+"/capacity", len(levels) <= 8 and level < definition["maxLevel"], True)
            else:
                page += 1
                charge = 0 if stock["pending"] else stock["price"]
                cash -= charge
                deal = deals[page]
                c.fields("run_shop", where, deal, dict(cycle=stock["cycle"], pending=False, used=used,
                         price=stock["price"]+int(not stock["pending"])))
                c.check("run_shop", where+"/fresh", arr(deal["sold"]), [])
                stock = {k: v for k, v in deal.items() if k != "used"}
            c.check("run_shop", where+"/cash", action["left"], cash)
            c.check("run_shop", where+"/allowed", cash >= 0, True)
            items = [dict(id=k, level=n) for k, n in levels.items()]
            c.check("run_shop", where+"/result", arr(action["shop"]), items)
        c.check("run_shop", key+"/deals", len(deals), page+1)
        c.check("run_shop", key+"/items", arr(s["current"]), items)
        c.fields("run_shop", key, s, dict(final=cash, stock=stock))
    c.check("run_shop", key+"/equipped", arr(row["equipment"]), items)
    if stock:
        c.check("run_shop", key+"/stock", row["stock"], stock)
    if "refresh" in row:
        r = row["refresh"]
        c.fields("run_shop", key+"/transition", r, dict(prev=True, id=row["wave"], before=row["stock"]))
        validate_market_step(c, key+"/scheduled", r, 1, False)
        stock = r["after"]
    return stock, items


def validate_draws(c, key, r, d, catalog, held):
    echo_used = False
    pending = 0
    spins = arr(r["spins"])
    for index, stone in enumerate(r.get("stones", [])):
        where = f"{key}/stone{index}"
        source = r["board"][stone["index"]-1]
        c.fields("run_stone", where, source, dict(id=stone["stone"], quest=stone["quest"], owned=0))
        c.check("run_stone", where+"/completed", source["details"]["completed"], True)
        c.check("run_stone", where+"/stone", stone["stone"] in catalog["stones"], True)
        c.check("run_stone", where+"/quest", stone["quest"] in catalog["quests"], True)
        if not stone["used"]:
            c.check("run_stone", where+"/refused", "after" in stone, False)
            continue
        b = stone["before"]
        c.fields("run_stone", where, stone, dict(started=True))
        c.fields("run_stone", where+"/credit", stone["activated"], dict(freeSpinCredits=b["freeSpinCredits"]+1))
        c.fields("run_stone", where+"/settled", stone["after"], {k: b[k] for k in
                 ("coins", "spinCount", "paidSpinsInWave", "spinsLeft", "spinsInWave", "freeSpinCredits", "wait")})
        c.check("run_stone", where+"/received", stone["after"]["count"]-b["count"], len(stone["joined"]))
    hand_index = 0
    for i, spin in enumerate(spins):
        where = f"{key}/draw{i}"
        b = spin["before"]
        c.fields("run_spin", where, b, dict(mode="spin", terminal=False, finished=r["wave"]-1))
        c.check("run_spin", where+"/cap", spin["blink"], b["slots"] > d["limit"])
        c.check("run_spin", where+"/delayed", spin["admitEssence"], b["jungsu"]+pending*spin["ok"])
        c.fields("run_spin", where, spin, dict(mirror="08" in held, bloodline="15" in held))
        if not spin["ok"]:
            c.check("run_spin", where+"/final", i, len(spins)-1)
            c.check("run_spin", where+"/denied", spin["balance"], b["coins"])
            c.check("run_spin", where+"/unchanged", "after" in spin or bool(spin["stages"]), False)
            continue
        check_grids(c, where, spin)
        a = spin["after"]
        mods = spin["mods"]
        c.check("run_spin", where+"/room", spin["blink"], False)
        c.check("run_spin", where+"/arm", mods["rewardMul"], 2 if spin.get("double") else 1)
        c.check("run_spin", where+"/fixed", mods["fixed"], len(mods.get("forced", [])))
        paid = int(spin["paid"])
        c.check("run_spin", where+"/charge", spin["charged"], spin["price"] if paid else 0)
        if not paid:
            c.check("run_spin", where+"/free", spin["price"], 0)
        c.check("run_spin", where+"/pending", spin["comeback"], False)
        if b["pending"] and paid:
            c.check("run_spin", where+"/lever", spin["special"]["specialGuaranteed"], True)
        fixed = [v[1] for v in spin["forced"]]
        c.check("run_spin", where+"/placement", sorted(fixed), sorted(arr(mods.get("forced"))+["J"]*mods["jokers"]))
        charge = (spin["charged"] if paid else 0) + (mods["rewardMul"]-1)*200
        c.check("run_spin", where+"/cash", spin["balance"], b["coins"]-charge)
        c.check("run_spin", where+"/solvent", spin["balance"] >= 0, True)
        c.fields("run_spin", where+"/advance", a, dict(
            spinCount=b["spinCount"]+1, spinsInWave=b["spinsInWave"]+1, spinsLeft=b["spinsLeft"]-1,
            paidSpinsInWave=b["paidSpinsInWave"]+paid, count=b["count"]+len(spin["joined"])))
        c.check("run_spin", where+"/stage", spin["stages"][0]["phase"], "draw")
        earned = pending
        echo_used = echo_used or bool(pending)
        pending = 0
        delivered = []
        for j, t in enumerate(spin["stages"]):
            if j==0:
                reveal = comeback.reveal_income(t["code"], len(t["calls"]), "08" in held and not echo_used)
                echo_used = echo_used or reveal==1
                earned += reveal
            # Reveal and delivery are separate deposits. Follow-ups may
            # claim a jackpot but do not repeat the initial line credit.
            c.check("run_spin", f"{where}/{j}/reveal", t["initial"], b["jungsu"]+earned)
            earned += 2*int(t["award"])
            c.check("run_spin", f"{where}/{j}/delivery", t["essence"], b["jungsu"]+earned)
            if t["award"]:
                c.check("run_spin", where+"/grid", rules.evaluate(t["code"])[1], True)
            for member in t["members"]:
                if member.get("forcedStep"):
                    c.fields("run_spin", where+"/jackpot", member, dict(grade="prism", chance=0))
                    c.check("run_spin", where+"/paid", t["award"], True)
                delivered.append((member["symbol"], member["grade"]))
        c.check("run_spin", where+"/bodies", [(u["symbol"], u["grade"]) for u in spin["joined"]], delivered)
        chosen = int(b["wait"] == 1)
        wait = b["wait"]-1
        if chosen:
            hand = r["hands"][hand_index]
            hand_index += 1
            held = hand["after"]
            pending = comeback.delayed_echo(spin["stages"][0]["code"], paid, len(spin["stages"]) > 1,
                                            hand.get("grant") == "08", echo_used)
            c.check("run_spin", where+"/deal", hand["order"], b["coreSelectionsMade"]+1)
            wait = hand["next"]
            earned += hand["final"]-hand["initial"]
        c.fields("run_spin", where+"/selection", a,
                 dict(wait=wait, coreSelectionsMade=b["coreSelectionsMade"]+chosen, jungsu=b["jungsu"]+earned))
    c.check("run_spin", key+"/choices", hand_index, len(r["hands"]))
    return pending


def validate_wave_cash(c, key, r, d, pending):
    """Reconcile payments, body count, start interest, combat and settlement independently."""
    w = r["wave"]
    enter, pre, start, closing, close = (r[k] for k in ("open", "pre", "start", "settle", "close"))
    t = r["event"]
    spins = [x for x in r["spins"] if x["ok"]]
    stones = [x for x in r.get("stones", []) if x["used"]]
    intakes = [x for x in r["steps"] if x["kind"] == "intake"]
    hire = r.get("contract", {})
    shop = r.get("shop", {})
    hired = int("member" in hire)
    def delta(field):
        return sum(x["after"][field]-x["before"][field] for x in spins+stones)
    cash = enter["coins"]+delta("coins")+sum(x["gold"] for x in intakes)-200*hired
    essence = (enter["jungsu"]+delta("jungsu")+sum(x["gain"] for x in intakes)+
               shop.get("final", 0)-shop.get("initial", 0))
    count = enter["count"]+delta("count")-len(intakes)+hired
    c.fields("run_cash", key+"/pre", pre, dict(coins=cash, jungsu=essence, count=count, hp=enter["hp"],
             spinCount=enter["spinCount"]+len(spins), spinsInWave=len(spins), mode="spin", finished=w-1))
    c.fields("run_cash", key+"/admit", r, dict(can=True, armed=True, entered=True))
    essence += pending
    c.fields("run_cash", key+"/start", start, dict(coins=cash+interest(cash), jungsu=essence,
             count=count, mode="battle", finished=w))
    c.fields("run_cash", key+"/battle", closing,
             dict(coins=start["coins"]+sum(r["income"]), jungsu=start["jungsu"]))
    c.check("run_cash", key+"/payouts", [x["amount"] for x in r["credits"]], arr(r["income"]))
    holders = {u["id"]: int(t["value"]) for u in r["field"] for t in u["traits"] if t["id"] == "31"}
    for award in r["credits"]:
        c.check("run_cash", key+"/bounty", award["amount"], holders.get(award.get("owner")))
    reward = budget.settlement(w, t["victory"], t["duration"], t["allyDeaths"], r.get("loot", 0),
                               5, 150, close["terminal"])
    c.check("run_cash", key+"/payment", r["payments"], [*arr(r["income"]), reward["reward"], reward["grant"]])
    c.fields("run_cash", key+"/end", close, dict(coins=closing["coins"]+reward["total"],
             jungsu=closing["jungsu"]+reward["essence"], terminal=close["hp"] <= 0, finished=w, spinCost=100,
             spinsLeft=6, paidSpinsInWave=0, spinsInWave=0, mode="spin", count=count))
    c.check("run_cash", key+"/boundary", t["waveId"], w)
    c.check("run_cash", key+"/elapsed", 0 < r["ticks"] <= 10800 and t["duration"] >= 0, True)
    c.check("run_cash", key+"/actors", r["actors"], count+len(r["guests"]))
    c.check("run_cash", key+"/dummy", sum(bool(x.get("isDecoyDummy")) for x in r["guests"]),
            int(any(item["id"] == "51" for item in r["equipment"])))
    if t["victory"]:
        c.check("run_cash", key+"/gate", close["hp"], min(7, start["hp"] + int(w % 5 == 0)))
    else:
        c.check("run_cash", key+"/breach", close["hp"] <= start["hp"], True)
    c.check("run_cash", key+"/door", "door" in r, bool(w >= 40 and w % 10 == 0 and t["victory"]))
    if not close["terminal"]:
        c.check("run_cash", key+"/next", r["after"], r["door"]["final"] if "door" in r else close)
    else:
        c.check("run_cash", key+"/stop", "after" in r, False)


COMMON = {"W": "brace", "A": "volley", "S": "pierce", "D": "relentless", "M": "transfer"}


def next_target(levels, donors, grid, fallback):
    """Use only the current roster, imprint levels and previous visible grid."""
    candidates = [k for k, sig in COMMON.items() if levels.get(sig, 0) < 5]
    return max(candidates, default=fallback, key=lambda k: (
        k in donors, k in grid, levels.get(COMMON[k], 0)))


def transfer_request(tag, slots, limit, ordered):
    """First minimum in the declared order loses the tie for replacement."""
    if len(slots) < limit or tag in (x["id"] for x in slots):
        return None, None
    rank = {x: len(ordered)-i for i, x in enumerate(ordered)}
    if slots:
        grades = [rank.get(x["id"], 0) for x in slots]
        if min(grades) < rank.get(tag, 0):
            return "replace", 1+grades.index(min(grades))
    return "convert", None


def validate_plan(c, key, row, opts, catalog, current):
    """Reconstruct the pre-trim roster and test every requested transfer."""
    initial = opts["target"]
    train = opts.get("train")
    units = {u["id"]: u for u in row["field"]}
    for j in reversed(range(len(row["steps"]))):
        t = row["steps"][j]
        if t["kind"] != "intake":
            continue
        a, v = t["before"], t["victim"]
        if t["phase"] == "field":
            units[a["id"]], units[v["id"]] = a, v
        if train == "frequency" and a["grade"] == "prism":
            continue  # Reconstructed in order, across all receivers, in allocation.validate_frequency.
        prefer = list(COMMON.values()) if train and a["grade"] == "prism" else opts["imprints"]
        limit = catalog["constants"]["imprint"]["slots"][a["grade"]]
        action, pos = transfer_request(t["tag"], a["imprints"], limit, prefer)
        c.fields("run_plan", f"{key}/{j}", t, dict(request=action, slot=pos))
    selected = initial
    rotate = train == "rotate"
    c.check("run_plan", key+"/target", row.get("target"), current if rotate else None)
    reserve = next((u for u in units.values() if u["id"] == row.get("reserve")), None)
    eligible = [u for u in units.values() if u["grade"] == "prism"]
    c.check("run_plan", key+"/rotate", "planReceiver" in row, rotate and bool(eligible))
    if "planReceiver" in row:
        a = units[row["planReceiver"]]
        slots = {x["id"]: x["level"] for x in a["imprints"]}
        donors = {u["symbol"]: True for u in units.values()
                  if u["id"] != a["id"] and u["grade"] != "prism" and u["level"] == 1}
        c.check("run_plan", key+"/receiver", a["grade"], "prism")
        c.fields("run_plan", key, row, dict(planSlots=slots, planDonors=donors))
        grid = comeback.board(row["planGrid"])
        selected = next_target(slots, donors, grid, initial)
        c.check("run_plan", key+"/selected", row["nextTarget"], selected)
    if reserve:
        c.fields("run_plan", key+"/donor", reserve, dict(symbol=selected, level=1))
        c.check("run_plan", key+"/grade", reserve["grade"] != "prism", True)
    return selected


def validate_run(c, name, d, catalog):
    from autobound.mechanics.slots import draws
    draws.validate_ledger(c, name, d)
    ctrl = d["opts"].get("control", False)
    empty = d["opts"].get("empty", False)
    first = 39 if ctrl else 1
    rows = d["rows"]
    initial = d["initial"]
    c.fields("run_trace", name, d, dict(geometry=formations.FIELD, map=44, limit=8, difficulty=3, mode="full"))
    c.check("run_trace", name+"/key", name, f'{d["name"]}/{d["seed"]}')
    c.check("run_trace", name+"/boost", d["choices"], {catalog["cores"][i]["key"]: True for i in d["opts"]["boost"]})
    c.check("run_trace", name+"/end", len(rows) <= d["opts"]["waves"] and
            (rows[-1]["close"]["terminal"] or len(rows) == d["opts"]["waves"]), True)
    c.fields("run_trace", name+"/initial", initial, dict(coins=550, jungsu=2, hp=7, spinCount=0,
             freeSpinCredits=0, finished=first-1, spinCost=100, spinsLeft=6, count=3 if ctrl else 0,
             coreFreeRerollsRemaining=2, coreSelectionsMade=7 if ctrl else 0, wait=1 if ctrl else 4))
    c.check("run_trace", name+"/setup", "setup" in d, ctrl)
    if ctrl:
        setup = d["setup"]
        c.check("run_trace", name+"/roles", [u["owner"] for u in setup["field"]], ["W09", "A09", "M09"])
        for u in setup["field"]:
            c.fields("run_trace", name+"/bench", u, dict(grade="prism", level=100, awakened=3, rank=3))
            c.check("run_trace", name+"/five", completed(u), True)
        validate_steps(c, name+"/setup", setup["steps"], catalog)
        c.check("run_trace", name+"/costless", sum(v["kind"]=="intake" for v in setup["steps"]), 3*26)
        c.check("run_trace", name+"/held", len(d["cores"]), 8)
        c.check("run_trace", name+"/hand", rows[0]["hands"][0].get("fixture"), True)
        c.check("run_trace", name+"/removed", rows[0]["hands"][0]["replaced"], "10")
        c.check("run_trace", name+"/door", "door" in rows[1], True)
    else:
        c.check("run_trace", name+"/owned", d["cores"], ["10"])
    if empty:
        c.check("run_trace", name+"/loss", rows[-1]["close"]["terminal"], True)
        c.check("run_trace", name+"/none", sum(len(r["field"]) for r in rows), 0)

    expected = initial
    balance = d["cores"], initial["coreSelectionsMade"], initial["coreFreeRerollsRemaining"]
    units = {u["id"]: u for u in d.get("setup", {}).get("field", [])}
    seen = set(units)
    items, stock = [], None
    current_target = d["opts"]["target"]
    for i, r in enumerate(rows):
        w = first+i
        key = f"{name}/W{w}"
        c.check("run_trace", key+"/wave", r["wave"], w)
        c.fields("run_map", key, r, dict(geometry=formations.FIELD, admitted=formations.RECT))
        for actor_idx, actor in enumerate(r["fighters"]):
            xy = [actor["x"], actor["y"]]
            c.check("run_map", f"{key}/{actor_idx}", xy, formations.clamp(xy))
        c.check("run_trace", key+"/state", r["open"], expected)
        c.check("run_trace", key+"/active", r["open"]["terminal"], False)
        if i:
            previous = rows[i-1]
            if d["opts"]["quests"]:
                c.check("run_trace", key+"/quests", previous["closing"], r["board"])
            if previous.get("reserve"):
                uid = previous["reserve"]
                consumed = [x["victim"]["id"] for x in r["steps"] if x["kind"] == "intake"]
                c.check("run_trace", key+"/saved", uid in consumed or uid == r.get("expired"), True)
        if r.get("redeem"):
            c.check("run_trace", key+"/redeem", r["redeem"], rows[i-1].get("reserve") if i else None)
        if r.get("reserve"):
            c.check("run_trace", key+"/planned", d["opts"]["save"], True)
        held, count, free = balance
        hire = r.get("contract")
        if hire:
            c.check("run_trace", key+"/hire", arr(hire["pre"]["cores"]), held)
            if "member" in hire:
                c.check("run_trace", key+"/contract", hire["pre"]["cash"]-hire["post"]["cash"], 200)
                held = arr(hire["post"]["cores"])
        balance = validate_hands(c, key, d, catalog["cores"], "countdown", r["hands"], (held, count, free), None)
        c.check("run_trace", key+"/held", arr(r["held"]), balance[0])
        c.fields("run_trace", key+"/countdown", r["pre"], dict(coreSelectionsMade=balance[1],
                 coreFreeRerollsRemaining=balance[2]))
        stock, items = validate_shop(c, key, r, catalog, stock, items)
        pending = validate_draws(c, key, r, d, catalog, held)
        validate_roster(c, key, r, units, seen, catalog)
        current_target = validate_plan(c, key, r, d["opts"], catalog, current_target)
        validate_wave_cash(c, key, r, d, pending)
        if "door" in r:
            c.check("run_door", key+"/start", r["door"]["before"], r["close"])
            balance = validate_door(c, key, r["door"], balance, d, catalog["cores"])
        expected = r.get("after")

# The fixed panel was chosen before either published capture. The two
# artificial controls never enter a from-start comparison.
HORIZON = 90
PANELS = {"original": (137, 259, 431, 563, 719, 821, 947, 1103),
          "fresh": (1193, 1327, 1459, 1597, 1699, 1811, 1933, 2081)}
SEEDS = PANELS["original"] + PANELS["fresh"]
TRAINING = {"growW": "mixed", "growA": "archer", "rotateW": "mixed", "rotateA": "archer",
            "frequencyW": "mixed", "frequencyA": "archer",
            "frequencyCandle": "tornCandle", "frequencySeed": "tornSeed"}
POLICIES = ("reference", "torchReverse", "tornCandle", "hotSecond", "tornHot", "mixed",
            "deferLever", "value", "spread", "focus", "noHold", "noMerc", "noBet", "noStones", "noShop", "archer",
            "duelist", "mage", *TRAINING, "freshClover", "goldOnly", "tornSeed", "tornGold", "tornWild", "tornClover")
CONTROLS = ("control", "empty")


def validate(c, data, catalog, seeds=SEEDS):
    panel = set(f"{name}/{seed}" for name in POLICIES for seed in seeds)
    panel.update(name+"/611" for name in CONTROLS)
    names = sorted((*POLICIES, *CONTROLS))
    rates, config = data["road_rates"], data["road_config"]
    samples = data["road_samples"]
    for key in ("road", "road_samples"):
        c.check("run_design", key, sorted(data[key]), sorted(panel))
    c.check("run_design", "summary", sorted(rates), names)
    c.check("run_design", "configuration", sorted(config), names)
    c.check("run_design", "planned_counts", sorted(data["target_counts"]), sorted(POLICIES))
    c.check("run_design", "deltas", sorted(data["road_pairs"]), sorted(set(POLICIES)-{"mixed"}))
    for name, cfg in config.items():
        opts = cfg["opts"]
        c.fields("run_design", name, cfg, dict(map=44, profile="full",
                 machine="blast" if name in ("hotSecond", "tornHot") else "nudge"))
        desired = opts["targets"]
        c.check("run_design", name+"/favorites", opts["boost"], desired[:2])
        c.check("run_design", name+"/unique", len(set(desired)), 8)
        train = None
        if name in TRAINING:
            baseline = config[TRAINING[name]]["opts"]
            train = "frequency" if name.startswith("frequency") else name[:-1]
            c.check("run_design", name+"/parent", opts, dict(baseline, train=train))
        c.check("run_design", name+"/available", all(catalog["cores"][key].get("machine", cfg["machine"])
                == cfg["machine"] for key in desired), True)
        if name in POLICIES:
            second = name in ("hotSecond", "tornHot")
            c.fields("run_design", name, opts, dict(waves=HORIZON, draws=6, save=name!="noHold",
                     contract=name!="noMerc", claim=name!="noStones", quests=True,
                     deferLever=True if name=="deferLever" else None,
                     train=train,
                     target=baseline["target"] if train else {"mage":"M", "archer":"A", "duelist":"D"}.get(name, "W"),
                     consumeAt=2 if second else 1, double=None if name=="noBet" else 2 if second else 1,
                     trim=8 if name=="spread" else 4, split=None if name in ("focus", "spread") else 31))
            c.check("run_design", name+"/shopping", bool(opts.get("items")), name!="noShop")
            c.check("run_design", name+"/start", bool(opts.get("from") or opts.get("firstHand")
                    or opts.get("control") or opts.get("empty")), False)
        rows = [v for v in samples.values() if v["policy"] == name]
        g = rates[name]
        c.check("run_rates", name+"/count", g["n"], len(seeds) if name in POLICIES else 1)
        c.check("run_rates", name+"/terminal", g["terminal"], sum(x["hp"] <= 0 for x in rows))
        c.check("run_rates", name+"/sum", g["totals"]["waves"], sum(x["survived"] for x in rows)+g["terminal"])
        previous = g["n"]
        for w, cell in sorted(g["still_active"].items(), key=lambda x: int(x[0])):
            survivors = sum(v["last"] > int(w) or
                            v["last"] == int(w) and not v["terminal"] for v in rows)
            c.check("run_rates", name+"/"+w, cell, interval(survivors, len(rows)))
            c.check("run_rates", name+"/survival", survivors <= previous, True)
            previous = survivors
        for k in MILESTONES:
            total = sum(bool(v[k if k != "door" else "doors"]) for v in rows) if k != "developed" else sum(
                v["peak"]["developed"] > 0 for v in rows)
            c.check("run_rates", name+"/"+k, g["first_event"][k], interval(total, len(rows)))
        if name in data["road_pairs"]:
            p = data["road_pairs"][name]
            c.check("run_rates", name+"/pairs", p["longer"]+p["shorter"]+p["equal"], len(seeds))
            c.check("run_rates", name+"/matched", [x["seed"] for x in p["pairs"]], sorted(seeds))
            c.check("run_rates", name+"/mean", p["mean_delta"], g["survived_mean"]-rates["mixed"]["survived_mean"])
    c.check("run_design", "panels", sorted(data["road_panels"]), sorted(POLICIES))
    for name, parts in data["road_panels"].items():
        c.check("run_design", name+"/coverage", sum(v["n"] for v in parts.values()), len(seeds))
        for p, panel in PANELS.items():
            expected = set(seeds).intersection(panel)
            subset = [s for s in samples.values() if s["policy"] == name and s["panel"] == p]
            c.check("run_design", name+"/"+p, sorted(x["seed"] for x in subset), sorted(expected))
            if expected:
                c.check("run_design", name+"/"+p+"/count", parts[p]["n"], len(expected))
        c.check("run_design", name+"/waves", sum(g["totals"]["waves"] for g in parts.values()),
                rates[name]["totals"]["waves"])
    for name, d in data["road"].items():
        validate_run(c, name, d, catalog)
        s = samples[name]
        validate_target(c, name, s, data)
        c.check("run_trace", name+"/calls", d["randomCalls"] > 0, True)
        c.check("run_trace", name+"/prism", s["new_prism"]-s["absorbed_prism"]+
                sum(u["grade"] == "prism" for u in d.get("setup", {}).get("field", [])),
                sum(u["grade"] == "prism" for u in d["rows"][-1]["field"]))
        c.check("run_trace", name+"/bodies", s["received"]-s["intakes"]+d["initial"]["count"],
                d["rows"][-1]["pre"]["count"])
        c.check("run_trace", name+"/spins", s["spins"], d["rows"][-1]["close"]["spinCount"])
        c.check("run_trace", name+"/committed", s["redeemed"] <= s["reserved"], True)
        c.check("run_trace", name+"/claimed", s["target_guaranteed"] <= s["guaranteed"] <= s["new_prism"], True)
        c.check("run_trace", name+"/pairs", s["guaranteed_pairs"] <= s["multi"] <= s["new_prism"]//2, True)
        c.check("run_trace", name+"/lever", s["lever_fixed_blank"] <= s["lever_fixed"] <= s["lever"] <= 1, True)
        c.check("run_trace", name+"/deferred", s["deferred"] <= int(d["opts"].get("deferLever", False)), True)
