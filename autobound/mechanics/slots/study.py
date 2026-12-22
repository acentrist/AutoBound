"""Controlled comparisons of first spins. All rates are conditional on the listed prerequisites."""
from __future__ import annotations

from itertools import combinations
from math import comb, fsum, sqrt

from autobound.mechanics import rules


def interval(successes, trials, z=1.959963984540054):
    """Two-sided Wilson intervals, with the usual independent-binomial assumption."""
    if trials <= 0 or not 0 <= successes <= trials:
        raise ValueError("Invalid success count")
    p = successes / trials
    d = 1 + z*z/trials
    center = (p+z*z/(2*trials))/d
    width = z*sqrt(p*(1-p)/trials+z*z/(4*trials**2))/d
    return dict(count=successes, trials=trials, rate=p,
                low=0.0 if successes == 0 else max(0.0, center-width),
                high=1.0 if successes == trials else min(1.0, center+width))


def target_lines(fixed, wild, q, j):
    """Expected lines assigned to the target, excluding pure Joker lines."""
    free = 9-fixed-wild
    if min(free, fixed, wild) < 0 or not 0 <= j <= q <= 1:
        raise ValueError("Incompatible counts or probabilities")
    p = 0.0
    for a in range(4):
        for b in range(4-a):
            n = 3-a-b
            ways = comb(fixed, a)*comb(wild, b)*comb(free, n)
            p += ways * (q**n-(j**n if a == 0 else 0))
    return 8*p/comb(9, 3)


def opening(weights, ids, target="W", ban="A", phase=0, donor=True):
    """An independent-cell model limited to the explicitly tested modifiers.
    A Crown target has to be selected already or selectable on the board.
    A ban target must be present before the spin. An aligned phase is 5 mod 6.
    """
    ids = set(ids)
    if ids - {"04", "07", "12", "13", "14", "15", "19", "22", "36", "39"}:
        raise ValueError("Unmodeled core")
    if len(ids) > 8 or target not in weights or (ban and ban not in weights) or ban == target:
        raise ValueError("Choose at most eight cores and distinct ordinary symbols")
    w = rules.projected(weights, target if "12" in ids else None, ban if "04" in ids else None)[target]
    j = 0.015*("13" in ids)+0.02*("22" in ids)
    f = 3 if donor and "15" in ids else 0
    b = int("19" in ids) + int("14" in ids and phase % 6 == 5)
    q = j+(1-j)*w
    n = 9-f-b
    direct = q**n-(j**n if f == 0 else 0)
    one_miss = n*(1-q)*q**(n-1)
    # One regular incoming draw retains the ordinary weights. Only the
    # indicated downward incoming icon gets Candle's guaranteed Joker.
    bottom = (1+2*w) if "39" in ids else 3*w
    top = 3*w if "36" in ids else 0
    rescue = one_miss*(bottom+top)/9
    if f == 0 and "39" in ids:
        # Exclude the single off-symbol plus eight Joker case ending in all Jokers.
        rescue -= n*(1-q)*j**(n-1)/9
    return dict(ordinary_target=w, random_joker=j, free_hit=q, fixed_target=f, fixed_joker=b,
                independent=n, direct=direct, target_lines=target_lines(f, b, q, j), one_miss=one_miss,
                assist_attempts=one_miss*(1+int("36" in ids))/3, nudge=rescue, combined=direct+rescue)


def calendar(ids, start, counts, spins):
    """Absolute phase before each opener, under a specified non-stone spin schedule."""
    ids = set(ids)
    phase = start % 6
    rows = []
    for n in counts:
        extra = max(n-spins["freePerWave"], 0)
        if n < 1 or extra > spins["paidMaxPerWave"]:
            raise ValueError("Use a legal count of ordinary spins")
        spent = sum(spins["paidStartCost"]+i*spins["paidCostStep"] for i in range(extra))
        rows.append(dict(phase=phase, spins=n, aligned="14" in ids and phase == 5, spin_cost=spent,
                         first_bet=200 if "07" in ids else 0))
        phase = (phase+n) % 6
    return rows


def scenarios(catalog):
    """Compare opening opportunities and costs. All other spins contribute phase and cost only."""
    weights = catalog["constants"]["slot"]["symbolWeights"]
    prices = catalog["constants"]["economy"]["spins"]
    schedules = dict(free=[3]*12, one_extra=[4]*12, two_extra=[5]*12,
                     all=[6]*12, setup_then_all=[5]+[6]*11, setup_then_free=[5]+[3]*11)
    out = {"scope": "W opener with a W donor and access to A for Ban Stamp. Optional one legal nudge.",
           "excluded": ["wave survival", "other spins' returns", "additional rerolls", "grades outside jackpot",
                        "input availability", "Crown or donor acquisition cost", "unverified live reward dispatch"],
           "builds": {}, "schedules": {}}
    pool = ["04", "07", "12", "13", "14", "19", "22", "36", "39"]
    for picked in combinations(pool, 7):
        ids = sorted([*picked, "15"])
        name = "+".join(ids)
        on = opening(weights, ids, phase=5)
        off = opening(weights, ids)
        m = 2 if "07" in ids else 1
        s = dict(ids=ids, x2_multiplier_if_applied=m, aligned=on, other=off,
                 missing_ban=opening(weights, ids, ban=None), missing_donor=opening(weights, ids, donor=False))
        out["builds"][name] = s
        for label, counts in schedules.items():
            calendar_rows = calendar(ids, 0, counts, prices)
            active = [on if row["aligned"] else off for row in calendar_rows]
            avg = lambda field: fsum(p[field] for p in active)/len(active)
            total = sum(r["spin_cost"]+r["first_bet"] for r in calendar_rows)
            out["schedules"].setdefault(label, {"spins": counts, "entries": {}})["entries"][name] = dict(
                aligned=sum(row["aligned"] for row in calendar_rows), extra_gold=total,
                direct=avg("direct"), combined=avg("combined"), nudge_attempts=avg("assist_attempts"),
                conditional_direct_units=avg("direct")*m, conditional_units=avg("combined")*m)
    return out


def trial_rates(d):
    """No merging across activation order, drop source or distinct spin phases."""
    report = {}
    for key in ("spin_trials", "spore_trials", "torch_trials"):
        report[key] = {}
        for name, trial in d[key].items():
            n = trial["trials"]
            torch = key == "torch_trials"
            direct = trial["direct"] if torch else trial["targetJackpot"]
            rerolls = trial["prismSteps"] if torch else 0
            assists = trial["nudgeSteps"] if torch else trial["assist"]["prismSteps"]
            attempts = trial["nudgeCalls"] if torch else trial["assist"]["attempts"]
            report[key][name] = dict(
                ids=trial["ids"] or [], target=trial.get("target", "W"), prior=trial["priorPaid"],
                ban=trial.get("ban", "A" if torch else None), finished_before_reroll=trial.get("finishBefore"),
                direct=interval(direct, n), extra_torch=interval(rerolls, n), extra_nudge=interval(assists, n),
                combined=interval(direct+rerolls+assists, n), nudges=attempts,
                first_bet=200 if "07" in trial["ids"] else 0,
                blast_event="45" in trial["ids"])
    report["setup_trials"] = setup_rates(d)
    return report


def _setup_rate(groups):
    n = sum(g["n"] for g in groups)
    if not n:
        return None
    totals = {field: sum(g[field] for g in groups) for field in (
        "direct", "reroll", "assisted", "total", "torches", "nudges", "wins")}
    if totals["total"] != sum(totals[k] for k in ("direct", "reroll", "assisted")):
        raise ValueError("Setup branches must be disjoint")
    return {k: interval(totals[k], n) for k in totals}


def setup_rates(data):
    """One target spin per trial. Never condition the overall result on Blast availability."""
    results = {}
    for label, row in data["setup_trials"].items():
        cfg = row["config"]
        n = row["trials"]
        use_blast = cfg["spore"]
        active, inactive = row["active"], row["fallback"]
        if n != active["n"]+inactive["n"] or row["blasts"] != active["n"]:
            raise ValueError("Inconsistent setup population")
        results[label] = dict(
            ids=cfg["ids"], machine="blast" if use_blast else "nudge",
            target=cfg["target"], first_bet=200 if cfg["double"] else 0, phase=(cfg["offset"]+1) % 6,
            selected_spin=2 if cfg["second"] else 1,
            release_before_reroll=cfg["released"], prior_target_pair=interval(row["eligible"], n),
            extra_rows=interval(row["extraRows"], n), row_blasts=interval(row["rowBlasts"], n),
            blast_started=interval(row["blasts"], n), prior_spin_wins=interval(row["setupWins"], n),
            overall=_setup_rate([active, inactive]),
            when_blast_started=_setup_rate([active]) if use_blast else None,
            when_no_blast=_setup_rate([inactive]) if use_blast else None,
            assumed_units_per_trial=(2 if cfg["double"] else 1)*(active["total"]+inactive["total"])/n,
        )
    return results


def recovery(data, weights, joker=0):
    """Weight each losing shape by all distinct assignments of its ordinary labels.

    Results condition on a natural losing board. Each hitting move is an isolated
    availability test. Multiple hits on a board only count once for a union.
    """
    dist = rules.distribution(data["slot_patterns"], weights, joker)
    loss = dist["lines"][0]
    if not loss:
        raise ValueError("No losing boards")
    outcomes = data["rescue_patterns"]
    correction = data["correction_patterns"]["shapes"]
    if outcomes["shapes"].keys() != correction.keys():
        raise ValueError("Correction and rescue partitions disagree")
    weighted = {k: [] for k in outcomes["hits"]}
    corrections = {k: [] for k in data["correction_patterns"]["counts"]}
    total = []
    for name, shape in outcomes["shapes"].items():
        mass = rules.shape_mass(weights, joker, shape["counts"], shape["wild"])
        if sum(correction[name].values()) != shape["n"]:
            raise ValueError("Mismatched shape totals")
        total.append(shape["n"]*mass)
        for target, count in shape["hits"].items():
            weighted[target].append(mass*count)
        for count, boards in correction[name].items():
            corrections[count].append(mass*boards)
    if abs(fsum(total)-loss) > 1e-12:
        raise ValueError("Inconsistent loss probability")
    rates = {k: fsum(v)/loss for k, v in weighted.items()}
    histogram = {k: fsum(v)/loss for k, v in corrections.items()}
    # Candle designates one column. downWithJoker allows a free choice of column.
    rates["candleRandomColumn"] = fsum(i*rates[f"candleColumns{i}"] for i in range(4))/3
    return dict(ordinary=weights, random_joker=joker, loss=loss, any_win=dist["any_win"],
                jackpot=dist["jackpot"], given_loss=rates, correction_candidate_count_given_loss=histogram,
                no_legal_correction=histogram["0"]*loss, legal_correction=loss*(1-histogram["0"]))


def recovery_profiles(data, catalog):
    w = catalog["constants"]["slot"]["symbolWeights"]
    favored = rules.projected(w, "W", "A")
    return {"bare": recovery(data, w), "wildcard": recovery(data, w, .02),
            "seed_wildcard": recovery(data, w, .035), "crown_ban": recovery(data, favored),
            "crown_ban_seed_wildcard": recovery(data, favored, .035)}


def imprint_observations(data):
    """Contrast one fixed-window screen with its same-owner, same-mode reference."""
    results = {}
    for owner, treatments in data["imprint_combat"].items():
        report = results[owner] = {}
        for label, modes in treatments.items():
            group = report[label] = {}
            for mode, row in modes.items():
                control = treatments["none"][mode]
                def fields(t):
                    targets = len(t["remaining"])
                    return dict(actor_damage=t["damage"], skill_damage=t["skill"],
                                net_hp_lost=t["netLoss"], max_hp_reduced=(200 if mode == "kill" else 8000)*targets-
                                t["finalMaxTotal"], actor_hp=t["unit"]["hp"], ticks=t["ticks"],
                                kills=t["unit"]["_battleKills"], team_peak=t["peak"],
                                healing=t["unit"]["_battleHealed"], shield=t["unit"]["_battleTakenShield"])
                observed, base = fields(row), fields(control)
                group[mode] = dict(absolute=observed, delta={k: v-base[k] for k, v in observed.items()},
                                   alive=observed["actor_hp"] > 0, revived=row["revived"],
                                   full_window=row["ticks"] == control["ticks"] == 480,
                                   imprints=list(row["imprints"]), effects=row["effects"],
                                   seed=row["seed"], draws=row["randomCalls"],
                                   draw_difference=row["randomCalls"]-control["randomCalls"])
    return results
