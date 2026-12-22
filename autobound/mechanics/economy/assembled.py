"""Chance to fill specified core slots without taking an off-list filler.

This finite-horizon calculation values only completion. It models fresh deals,
not survival to the required pick, the opportunity cost of rerolls, or later
replacement windows. All probability mass, including misses, stays in the model.
"""
from __future__ import annotations

from functools import lru_cache
from itertools import combinations
from math import isclose

from autobound.mechanics.economy import offers


def completion(cores, echo, goal, *, boosted=(), guarantees=0, retries=2, mercenary=False):
    """Optimal full-set probability starting empty, for 0..retries total redraws.

    A redraw is one generic token. For a given state, sort acceptable picks by
    their continuation probability. The probability of choosing choice j is the
    increase in the chance of hitting the first j names. This avoids enumerating
    all hands and works with correlated cards. A retry dominates any continuation
    below the retry state's own success probability.
    """
    goal = frozenset(goal)
    if not 1 <= len(goal) <= 8 or goal - echo.keys() or not 0 <= retries <= 8:
        raise ValueError("Use one to eight distinct legal IDs and at most eight redraws")
    if (set(boosted) - echo.keys() or set(boosted).intersection({"10","32"}) or
            len(set(boosted)) > 2 or guarantees not in (0,1,2)):
        raise ValueError("Invalid boosts or guarantee count")
    if "10" in goal and not mercenary:
        return [0.]*(retries+1)

    @lru_cache(maxsize=None)
    def solve(owned):
        if owned == goal:
            return (1.,)*(retries+1)
        j = len(owned)+1
        pool = offers.core_pool(cores, echo, owned, mercenary)
        remaining = sorted(goal.intersection(pool))
        later = {k:solve(owned|{k}) for k in remaining}
        cumulative = {}
        values = []
        retry = 0.
        for budget in range(retries+1):
            value = retry
            seen, prior = frozenset(), 0.
            for k in sorted(remaining, key=lambda x: -later[x][budget]):
                utility = later[k][budget]
                if utility <= retry:
                    break
                seen = seen|{k}
                if seen not in cumulative:
                    cumulative[seen] = 1-offers.distribution(
                        pool, seen, offers.band(j), first=offers.band(j, guaranteed=j<=guarantees),
                        boosted=boosted)[0]
                combined = cumulative[seen]
                value += (combined-prior)*(utility-retry)
                prior = combined
            values.append(value)
            retry = value
        return tuple(values)
    return list(solve(frozenset()))


def group(data, key):
    """Use the extended funded designs when no separate credit trial exists."""
    return data["session_rates"][key] if key in data["session_rates"] else data["funded_rates"][key]


def study(data, catalog, groups):
    """Screen the named sets and retain the first-best ties for all in-set boost pairs."""
    out = {}
    for key in groups:
        r = group(data, key)
        machine, ids = r["machine"], sorted(r["ids"])
        echo = data["echo_targets"][machine]
        def run(pair, count):
            return completion(catalog["cores"], echo, ids, boosted=pair, guarantees=count, retries=2)
        pairs = {"+".join(p):run(p, 2) for p in combinations(ids, 2)}
        best = max(p[-1] for p in pairs.values())
        out[key] = dict(machine=machine, ids=ids, baseline=run([],0), guarantees=run([],2), pairs=pairs,
                        best=best, best_pairs=[k for k,v in pairs.items() if isclose(v[-1], best, rel_tol=1e-10)])
    return out


def validate(c, data):
    for key,r in data["set_odds"].items():
        c.check("sets",key+"/pairs",len(r["pairs"]),28)
        c.check("sets",key+"/ids",r["ids"],sorted(group(data, key)["ids"]))
        for k,probs in {"base":r["baseline"],"first":r["guarantees"],**r["pairs"]}.items():
            c.check("sets",key+"/"+k,len(probs)==3 and 0<=probs[0]<=probs[1]<=probs[2]<=1,True)
        c.check("sets",key+"/best",r["best"],max(p[-1] for p in r["pairs"].values()))
