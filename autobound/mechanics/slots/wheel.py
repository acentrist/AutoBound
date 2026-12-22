"""Partition model for the opening spin with exactly three forced ordinary cells.

All layouts of the forced symbols are taken to be uniform without replacement.
Remaining cells are independent. These are assumptions about the generator.
The geometry below does not require a uniform distribution of ordinary labels.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import cache
from itertools import combinations, permutations
from math import comb, fsum, prod

from autobound.mechanics import rules


@cache
def patterns(n):
    """Restricted growth strings of length n, with at most five distinct other symbols."""
    if not n:
        return ((),)
    return tuple(prefix+(k,) for prefix in patterns(n-1)
                 for k in range(min(5, max(prefix, default=-1)+2)))


@cache
def shapes(protect_joker=True):
    """Bundle boards by equality pattern, winning lines and cells available to Torch."""
    grouped = defaultdict(Counter)
    cells = set(range(9))
    for target in range(3, 10):
        for wild in range(10-target):
            other = 9-target-wild
            parts = [(p, tuple(sorted(Counter(p).values()))) for p in patterns(other)]
            for fixed in combinations(range(9), target):
                for jokers in combinations(sorted(cells.difference(fixed)), wild):
                    rest = sorted(cells.difference(fixed, jokers))
                    board = ["W"]*9
                    for j in jokers:
                        board[j] = "J"
                    for part, counts in parts:
                        for i, value in zip(rest, part):
                            board[i] = value
                        group = grouped[target, wild, counts]
                        lines, jackpot = rules.evaluate(board)
                        if jackpot:
                            group["direct", 0, 0, 0] += 1
                            continue
                        if not lines:
                            group["lost", 0, 0, 0] += 1
                            continue
                        locks = set(jokers) if protect_joker else set()
                        for k in lines:
                            locks.update(rules.LINES[k-1])
                        free = cells - locks
                        n = len(free)
                        blocked = len(locks.intersection(rest))
                        # Every line crossing a free cell is new. A payout can
                        # require a fresh target cell when all such lines lack W.
                        old_target = any(free.intersection(line) and locks.intersection(line).intersection(fixed)
                                         for line in rules.LINES)
                        # Bottom and top single-miss opportunities. Counts are
                        # per cell for free misses, per layout for locked misses.
                        if blocked == 0:
                            kind = "open" if old_target else "needs_target"
                            eligible = free
                        elif blocked == 1:
                            kind = "one"
                            eligible = locks.intersection(rest)
                        else:
                            kind = "blocked"
                            eligible = set()
                        group[kind, n, sum(i >= 6 for i in eligible), sum(i < 3 for i in eligible)] += 1
    return dict(grouped)


@cache
def other_mass(weights, counts):
    return fsum(prod(p**n for p, n in zip(seq, counts))
                for seq in permutations(weights, len(counts)))


def probabilities(weights, target, joker, forced, *, redraw=None, redraw_joker=None,
                  protect_joker=True):
    """Conditional probabilities given a target donor, a fresh Torch and a prepared spin."""
    if not 0 <= forced <= 6 or not 0 <= joker < 1 or len(weights) != 6 or min(weights.values()) < 0:
        raise ValueError("Invalid inputs to conditioned spin")
    if abs(fsum(weights.values())-1) > 1e-12:
        raise ValueError("Ordinary weights must sum to one")
    redrawn = weights[target] if redraw is None else redraw
    j = joker if redraw_joker is None else redraw_joker
    if not 0 <= j < 1 or not 0 <= redrawn <= 1:
        raise ValueError("Invalid reroll distribution")
    q = redrawn*(1-j)+j
    p = weights[target]*(1-joker)
    others = tuple(sorted(x*(1-joker) for s, x in weights.items() if s != target))
    totals = Counter()
    free_hist = [0.0]*10
    layouts = comb(9, 3)*comb(6, forced)
    for (w, wild, counts), buckets in shapes(protect_joker).items():
        if wild < forced:
            continue
        labels = other_mass(others, counts)
        mass = comb(w, 3)*comb(wild, forced)/layouts * p**(w-3) * joker**(wild-forced) * labels
        if not mass:
            continue
        for (kind, n, bottom, top), number in buckets.items():
            m = mass*number
            totals["mass"] += m
            totals[kind] += m
            if kind in ("direct", "lost"):
                continue
            free_hist[n] += m
            if kind == "blocked":
                continue
            if kind == "one":
                miss = q**n
            else:
                totals["after"] += m*q**n
                totals["extra"] += m*(q**n - (j**n if kind == "needs_target" else 0))
                miss = q**(n-1)*(1-q)
            totals["bottom"] += m*miss*bottom
            totals["top"] += m*miss*top
    if abs(totals["mass"]-1) > 1e-10:
        raise ValueError("Mass conservation failed")
    return dict(direct=totals["direct"], win=1-totals["lost"], queued=fsum(free_hist),
                mean_draws=fsum(i*x for i, x in enumerate(free_hist)), free=free_hist,
                extra_target_jackpot=totals["after"], extra_step=totals["extra"],
                combined=totals["direct"]+totals["extra"],
                bottom_miss=totals["bottom"], top_miss=totals["top"])

@cache
def _prepared(weights, target, favorite, ban, spore, joker, forced, release):
    base = dict(weights)
    ordinary = rules.prepared_weights(base, favorite, ban, spore, joker)
    kwargs = dict(redraw=base[target], redraw_joker=0.0) if release else {}
    return probabilities(ordinary, target, joker, forced, **kwargs)


def forecast(weights, ids, target="W", ban="A", *, aligned=False, released=False, blast=False):
    """A W41 first spin. Require Seal. Condition on whether a previous Blast marked the target."""
    ids = set(ids)
    if "15" not in ids or ids - set("04 07 12 13 14 15 19 22 27 36 39 41 45".split()) or len(ids) > 8:
        raise ValueError("Use a modeled set of up to eight cores with Bloodline Seal")
    if ids.intersection({"41", "45"}) and ids.intersection({"36", "39"}):
        raise ValueError("Cannot combine Blast-only and Nudge-only cores")
    if target not in weights or (ban and ban not in weights) or target == ban:
        raise ValueError("Use a valid target and optional distinct ban")
    j = .015*("13" in ids)+.020*("22" in ids)
    b = int("19" in ids)+int("14" in ids and aligned)
    crown = target if "12" in ids else None
    ban = ban if "04" in ids else None
    spore = target if blast and "45" in ids else None
    prob = rules.prepared_weights(weights, crown, ban, spore, j)
    q = prob[target]*(1-j)+j
    direct = q**(6-b)
    out = dict(target_draw=q-j, joker_draw=j, fixed_joker=b, direct=direct, extra_step=0., combined=direct)
    if "27" in ids:
        out.update(_prepared(tuple(sorted(weights.items())), target, crown, ban, spore, j, b, released))
    else:
        out["bottom_miss"] = out["top_miss"] = (6-b)*(1-q)*q**(5-b)/3
    # A fresh winning-line claim after moving a column is a separate test.
    # Treat edge opportunities times incoming mass only as a Nudge estimate.
    incoming = weights[target] if released else prob[target]
    below = (1+2*incoming)/3 if "39" in ids else incoming
    out["estimated_nudge"] = 0.0 if ids.intersection({"41", "45"}) else (
        out["bottom_miss"]*below + out["top_miss"]*incoming*("36" in ids))
    return out


def compare(d, catalog):
    """Same fixed preconditions as torch_trials. Expose model and observation separately."""
    weights = catalog["constants"]["slot"]["symbolWeights"]
    table = {}
    for name, row in d["torch_trials"].items():
        p = forecast(weights, row["ids"], aligned=row["priorPaid"] == 5, released=row["finishBefore"],
                     blast="45" in row["ids"])
        n = row["trials"]
        actual = {key: row[k]/n for key, k in (("direct", "direct"), ("extra_step", "prismSteps"),
                  ("win", "firstWins"), ("queued", "queued"), ("estimated_nudge", "nudgeSteps"))}
        actual["combined"] = actual["direct"]+actual["extra_step"]
        actual["mean_draws"] = sum(row["draws"].values())/n
        table[name] = dict(trials=n, observed=actual, model=p,
                           difference={k: v-p[k] for k, v in actual.items()})
    return table


def prior_blast(p, joker):
    """Disjoint opportunities under independent cell draws on the previous board.

    The first event requires at least two target symbols. The second requires
    exactly one, in the first position of a row with another ordinary symbol,
    or after one Joker with an ordinary third cell. Ignore any action budget.
    """
    if not 0 <= p <= 1 or not 0 <= joker <= 1-p:
        raise ValueError("Invalid previous-board probabilities")
    other = 1-p-joker
    pair = 1-(1-p)**9-9*p*(1-p)**8
    row = 3*p*other*(other+3*joker)*(1-p)**6
    return max(0, pair), row


def loadouts(catalog):
    """Conditional eight-slot screen. Compare expected target steps and possible X2 units separately."""
    weights = catalog["constants"]["slot"]["symbolWeights"]
    pools = {"blast": "04 07 12 13 14 15 19 22 27 41 45", "nudge": "04 07 12 13 14 15 19 22 27 36 39"}
    out = {}
    # W/A/S, M/H and D are distinct ordinary weight classes.
    for target in ("W", "M", "D"):
        for machine, pool in pools.items():
            rows = {}
            for ids in combinations(pool.split(), 8):
                if "15" not in ids:
                    continue
                double = "07" in ids
                chance = .015*("13" in ids)+.02*("22" in ids)
                prev = (weights[target]+.05*("12" in ids))*(1-chance)
                # W40 last spin without a forced Joker, without a ban or an extra Torch.
                pair, extra = prior_blast(prev, chance)
                row = extra if "41" in ids else 0.0
                available = (pair+row) if "45" in ids else 0.0
                cases = dict(bet=200 if double else 0, prior_pair=pair,
                             extra_row=row, spore_available=available)
                for aligned in (False, True):
                    for release in (False, True):
                        name = ("aligned" if aligned else "ordinary")+("_released" if release else "_held")
                        def state(blast):
                            return forecast(weights, ids, target, aligned=aligned, released=release, blast=blast)
                        active, fallback = state(True), state(False)
                        def mix(k):
                            return available*active[k]+(1-available)*fallback[k]
                        rate = mix("combined")
                        nudge = mix("estimated_nudge") if machine == "nudge" else 0
                        cases[name] = dict(direct=mix("direct"), torch=mix("extra_step"), steps=rate,
                                           nudge_estimate=nudge, with_assist_estimate=rate+nudge,
                                           units_if_doubled=(rate+nudge)*(2 if double else 1))
                rows["+".join(ids)] = cases
            out[machine+"_"+target] = rows
    return out


def layout_stats(d):
    """Descriptive deviations from uniform positions. Stationarity is not established by this statistic."""
    result = {}
    for key, row in d["forced_layouts"].items():
        w = int(key)
        n = row["trials"]
        total = comb(9, 3)*comb(6, w)
        expected = n/total
        counts = row["layouts"]
        absent = total-len(counts)
        chi = fsum((i-expected)**2/expected for i in counts.values())+absent*expected
        result[key] = dict(n=n, unique=len(counts), possible=total, absent=absent, mean=expected,
                           minimum=0 if absent else min(counts.values()), maximum=max(counts.values()),
                           chi_square=chi, df=total-1,
                           target=[sum(i for k, i in counts.items() if k[j] == "W") for j in range(9)],
                           joker=[sum(i for k, i in counts.items() if k[j] == "J") for j in range(9)])
    return result


def validate(c, d):
    for key, row in d["forced_layouts"].items():
        positions = row["layouts"]
        c.check("layouts", key+"/trials", sum(positions.values()), row["trials"])
        c.check("layouts", key+"/possible", len(positions) <= comb(9, 3)*comb(6, int(key)), True)
        for k, count in positions.items():
            c.check("layouts", key+"/"+k, (len(k), k.count("W"), k.count("J"), k.count("."), count > 0),
                    (9, 3, int(key), 6-int(key), True))
    geo = d["torch_geometry"]
    c.fields("torch_geometry", "patterns", geo, dict(count=d["extra_patterns"]["n"], failures=0,
             won=d["extra_patterns"]["won"], queued=geo["won"]-geo["jackpot"]))
    c.check("torch_geometry", "mask", sum(geo["mask"].values()), geo["queued"])
    for key, comp in d["torch_comparison"].items():
        item = comp["model"]
        c.check("conditioned", key+"/free", sum(item["free"]), item["queued"])
        c.check("conditioned", key+"/queued", item["queued"], item["win"]-item["direct"])
        c.check("conditioned", key+"/bounds", 0 <= item["direct"] <= item["combined"] <= item["win"] <= 1, True)
        c.check("conditioned", key+"/extra", item["extra_step"] <= item["extra_target_jackpot"], True)
    for name, group in d["conditioned_openers"].items():
        machine = name.split("_")[0]
        for loadout, rows in group.items():
            ids = loadout.split("+")
            c.check("conditioned", name+"/"+loadout, len(set(ids)), 8)
            c.check("conditioned", name+"/"+loadout+"/machine", all(d["core_filters"][i][machine] for i in ids), True)
            for sel in ("ordinary_held", "ordinary_released", "aligned_held", "aligned_released"):
                z = rows[sel]
                c.check("conditioned", name+"/"+loadout+"/"+sel, 0 <= z["direct"] <= z["steps"]
                        <= z["with_assist_estimate"] <= 1, True)
