"""Rank-three awakening decisions with one draw per milestone and equal-weight target effects."""
from __future__ import annotations

from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from math import comb, prod


def mass(t, successes, picks, hits):
    """Ways to see exactly 'hits' marked cards, sampling without replacement."""
    if not 0 <= successes <= t or not 0 <= picks <= t:
        raise ValueError("Invalid draw population")
    if not 0 <= hits <= min(picks, successes):
        return 0
    return comb(successes, hits) * comb(t-successes, picks-hits)


def chances(size, targets, stage=0, unseen=None, passed=0):
    """Distribution of total picks among targets by stage three, including prior selections.

    The state at stage s is after s accepted choices. Targets are equally valuable.
    Pick a wanted card whenever possible. If a hand contains several, they are
    exchangeable since every card in that hand becomes seen.
    """
    if type(size) is not int or size < 7 or type(targets) is not int or not 0 <= targets <= size:
        raise ValueError("Size must be at least seven and the targets a subset")
    if unseen is None:
        unseen = targets
    if not all(type(x) is int for x in (stage, unseen, passed)) or not 0 <= stage <= 3:
        raise ValueError("Malformed awakening history")
    known = 1 + 2*stage if stage else 0
    picked = targets - unseen - passed
    if not 0 <= picked <= stage or not 0 <= unseen <= size-known or not 0 <= passed <= known-stage:
        raise ValueError("Inconsistent awakening history")

    @lru_cache(None)
    def step(s, fresh, prior):
        picked = targets - fresh - prior
        if s == 3:
            return tuple(Fraction(int(i == picked)) for i in range(4))
        ordinary, old = (size, 0) if s == 0 else (size-1-2*s, s+1)
        new_count, old_count = (3, 0) if s == 0 else (2, 1)
        ways = comb(ordinary,new_count)*comb(old,old_count)
        result = [Fraction(0)] * 4
        for i in range(new_count+1):
            for j in range(old_count+1):
                n = mass(ordinary,fresh,new_count,i)*mass(old,prior,old_count,j)
                if n:
                    after = step(s+1, fresh-i, prior+i-int(i+j>0))
                    for total, p in enumerate(after):
                        result[total] += p * Fraction(n,ways)
        assert sum(result) == 1
        return tuple(result)
    return step(stage, unseen, passed)


def summary(orders):
    widths = {}
    owners = {}
    for owner, row in orders.items():
        size = len(row["pool"])
        key = str(size)
        if key not in widths:
            widths[key] = {}
            for n in range(size+1):
                dist = chances(size,n)
                widths[key][str(n)] = dict(probabilities=list(map(float,dist)),
                        fractions=list(map(str,dist)), expected=float(sum(i*p for i,p in enumerate(dist))),
                        at_least=[float(sum(dist[i:])) for i in range(1,4)])
        owners[owner] = dict(size=size, triples=row["triples"], sets=row["triples"]//6,
                      one=widths[key]["1"]["at_least"][0], two=widths[key]["2"]["at_least"][1],
                      three=widths[key]["3"]["at_least"][2])
    return dict(owners=owners, by_size=widths, ordered_triples=sum(v["triples"] for v in owners.values()),
                distinct_sets=sum(v["sets"] for v in owners.values()))


def validate(c, data, catalog):
    orders, hands = data["awakening_orders"], data["awakening_hands"]
    capacities = catalog["awakening_owners"]
    c.check("awakening_paths", "owners", sorted(orders), sorted(capacities))
    c.check("awakening_paths", "sizes", sorted(hands), sorted({str(len(u["pool"])) for u in orders.values()}))
    c.check("awakening_paths", "candidate_weights", sorted({x["weight"] for x in catalog["awakenings"].values()}), [100])
    for owner, r in orders.items():
        pool = set(capacities[owner]["candidates"])
        n = len(pool)
        c.check("awakening_paths", owner+"/pool", sorted(r["pool"]), sorted(pool))
        c.fields("awakening_paths", owner, r, dict(more=0, mixed=0, levelError=0,
                      singles=n, pairs=n*(n-1), triples=n*(n-1)*(n-2),
                      width=[{str(n):1},{str(n-1):n},{str(n-2):n*(n-1)}],
                      limits=[{f"{n}/{n-1}/{n-2}/3/2":1}, {f"{n-3}/{n-4}/2/3/2":n},
                              {f"{n-5}/{n-6}/3/3/2":n*(n-1)}]))
        c.check("awakening_paths", owner+"/first", sorted(r["byFirst"]), sorted(pool))
        for a, edges in r["byFirst"].items():
            c.check("awakening_paths", owner+"/"+a, sorted(edges), sorted(pool-{a}))
            for b, ends in edges.items():
                c.check("awakening_paths", owner+"/"+a+"/"+b, ends.split(), sorted(pool-{a,b}))
    for size, r in hands.items():
        pool = set(orders[r["owner"]]["pool"])
        selected = set()
        offered = set()
        for i, phase in enumerate(r["stages"]):
            name = size+"/"+str(i+1)
            fresh = sorted(pool - offered)
            unpicked = sorted(offered - selected)
            hist = {}
            for x in combinations(fresh, 3 if not i else 2):
                for y in combinations(unpicked, 1 if i else 0):
                    hist[" ".join(sorted(x+y))] = 36 if not i else 12
            c.check("awakening_hands", name+"/n", phase["n"], prod(phase["limits"]))
            c.check("awakening_hands", name+"/history", sorted(phase["previous"]), sorted(offered))
            c.check("awakening_hands", name+"/repeat", phase["same"], phase["offered"])
            c.check("awakening_hands", name+"/order", phase["ordered"], len(hist)*6)
            c.check("awakening_hands", name+"/hands", phase["hands"], hist)
            offered.update(phase["offered"])
            selected.add(phase["chosen"])
            c.check("awakening_hands", name+"/accept", sorted(phase["selected"]), sorted(selected))
        d=data["awakening_odds"]["by_size"][size]
        c.check("awakening_odds", size+"/single", d["1"]["at_least"][0],7/int(size))
        c.check("awakening_odds", size+"/all", d[size]["probabilities"], [0.,0.,0.,1.])
        for k,v in d.items():
            c.check("awakening_odds", size+"/"+k, sum(v["probabilities"]), 1)
