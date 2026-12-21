"""Evaluate fixed core lists over several selection windows on the measured deal model.

Allow skips, shared redraw tokens and removal of previously held off-list cores
at capacity. Maximize only the probability of finishing the requested list.
"""
from __future__ import annotations

from functools import lru_cache
from itertools import groupby
from math import isclose

from autobound.mechanics.economy import offers


def chances(cores, echo, goal, *, held=(), order=None, windows=14, boosted=(), guarantees=0,
            retries=2, mercenary=False, locked=()):
    """For each horizon and redraw budget, optimize selection from independent new hands.

    The state is a held set, the next deal index and remaining opportunities. All
    offers are sampled before any discard. Skipping advances the selection index.
    An existing goal member is always retained. Declining a deal never adds a filler.
    """
    if any(len(x) != len(set(x)) for x in (goal, held, boosted, locked)):
        raise ValueError("An ID may appear only once in each list")
    goal, initial, boosted, locked = map(frozenset, (goal, held, boosted, locked))
    if order is None:
        order = len(initial)+1
    if not 1 <= len(goal) <= 8 or goal - echo.keys() or not 1 <= windows <= 32 or order < 1:
        raise ValueError("Use one to eight compatible targets, a positive order and 1 to 32 windows")
    if not 0 <= retries <= 8 or not 0 <= guarantees <= 2 or len(boosted) > 2:
        raise ValueError("Use up to eight redraws, two first-card upgrades and two rate-ups")
    if boosted-echo.keys() or boosted & (locked | {"10", "32"}):
        raise ValueError("Rate-ups must be eligible at the start")
    offers.core_pool(cores, echo, initial, mercenary, locked)
    success, failure = (1.,)*(retries+1), (0.,)*(retries+1)

    def group(k):
        # Two IDs with identical availability, rarity, favorite status and
        # ability to qualify Echo have identical continuation probabilities.
        return cores[k]["rarity"], k in boosted, echo[k]["offer"], k if k in {"10", "32"} else ""

    def classes(keys):
        return [tuple(g) for _, g in groupby(sorted(sorted(keys), key=group), key=group)]

    @lru_cache(None)
    def transitions(owned):
        pool = offers.core_pool(cores, echo, owned, mercenary, locked)
        removals = [frozenset([g[0]]) for g in classes(owned-goal)] if len(owned)==8 else [frozenset()]
        options = {}
        for keys in classes(goal.intersection(pool)):
            states = []
            for drop in removals:
                rest = owned-drop
                if keys[0] == "32" and not any(echo[k]["offer"] for k in rest):
                    continue
                states.append(rest | {keys[0]})
            if states:
                options[keys] = states
        return pool, options

    @lru_cache(None)
    def hit(owned, tier_index, wanted):
        pool, _ = transitions(owned)
        return 1-offers.distribution(pool, wanted, offers.band(tier_index), boosted=boosted,
                first=offers.band(tier_index, guaranteed=tier_index <= guarantees))[0]

    @lru_cache(None)
    def solve(owned, j, left):
        if goal <= owned:
            return success
        if len(goal-owned) > left:
            return failure
        skip = solve(owned, j+1, left-1)
        _, options = transitions(owned)
        downstream = {}
        for keys, states in options.items():
            futures = [solve(s, j+1, left-1) for s in states]
            downstream[keys] = tuple(map(max, zip(*futures)))
        values = []
        for b in range(retries+1):
            fallback = max(skip[b], values[-1] if b else 0.)
            value, prior = fallback, 0.
            wanted = frozenset()
            for keys in sorted(downstream, key=lambda k: -downstream[k][b]):
                benefit = downstream[keys][b]-fallback
                if benefit <= 0:
                    break
                wanted = wanted.union(keys)
                cumulative = hit(owned, min(j, len(offers.WEIGHTS)), wanted)
                value += (cumulative-prior)*benefit
                prior = cumulative
            values.append(min(1., value))
        return tuple(values)

    rows = []
    countdown = 0
    for n in range(1, windows+1):
        countdown += offers.wait(order+n-1)
        rows.append(dict(windows=n, last=order+n-1, countdown=countdown,
                         probability=list(solve(initial, order, n))))
    solve.cache_clear()
    hit.cache_clear()
    transitions.cache_clear()
    return rows


def study(data, catalog):
    rows = {}
    for key, record in sorted(data["set_odds"].items()):
        machine = record["machine"]
        start_id = "reference" if machine == "nudge" else "hotSecond"
        start = data["set_odds"][start_id]
        for mode in ("empty", "swap"):
            source = None if mode == "empty" else start_id
            held = [] if source is None else start["ids"]
            boost = (record if source is None else start)["best_pairs"][0].split("+")
            rows[key+"/"+mode] = dict(machine=machine, scenario=key, source=source, held=held,
                    targets=record["ids"], rate_up=boost, guarantees=2,
                    horizon=chances(catalog["cores"], data["echo_targets"][machine], record["ids"],
                                    held=held, windows=14-len(held), boosted=boost, guarantees=2))
    return rows


def validate(c, data):
    study_rows = data["core_paths"]
    c.check("core_paths", "cases", len(study_rows), 2*len(data["set_odds"]))
    for key, row in study_rows.items():
        target = data["set_odds"][row["scenario"]]
        start = data["set_odds"][row["source"]] if row["source"] else None
        held = start["ids"] if start else []
        missing = len(set(target["ids"])-set(held))
        c.fields("core_paths", key, row, dict(held=held, targets=target["ids"], machine=target["machine"],
                 rate_up=(start or target)["best_pairs"][0].split("+")))
        c.check("core_paths", key+"/windows", len(row["horizon"]), 14-len(held))
        prev, total = [0.]*3, 0
        for n, event in enumerate(row["horizon"], 1):
            name = key+"/"+str(n)
            index = len(held)+n
            total += data["deal_odds"]["windows"][str(index)]["spins"]
            c.fields("core_paths", name, event, dict(windows=n, last=index, countdown=total))
            p = event["probability"]
            c.check("core_paths", name+"/budget", len(p)==3 and 0 <= p[0] <= p[1] <= p[2] <= 1, True)
            c.check("core_paths", name+"/time", all(b+1e-13 >= a for a,b in zip(prev,p)), True)
            if missing == 0 or n < missing:
                c.check("core_paths", name+"/boundary", p, [float(not missing)]*3)
            elif not start and n == missing:
                best = target["pairs"]["+".join(row["rate_up"])]
                c.check("core_paths", name+"/tight", all(isclose(a,b,rel_tol=1e-12)
                        for a,b in zip(p,best)), True)
            prev = p
