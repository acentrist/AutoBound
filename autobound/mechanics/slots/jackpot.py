"""Fresh target jackpots, including optional supplementary grants.

One prepared W41 draw. Keep every Prism. Allow each non-Prism to donate to
one of the two guaranteed recipients. The number of useful transfers is
an optimistic ceiling given the outcomes. No battle or future roll is held
to follow from that allocation.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import cache, lru_cache
from itertools import combinations
from math import comb, fsum, prod

from autobound.mechanics import rules
from autobound.mechanics.slots import settlement

# These IDs can affect preparation or immediate settlement. Torch and Candle
# occupy slots but act outside the direct jackpot measured here.
REQUIRED = ("07", "15")
OPTIONS = ("04", "12", "13", "14", "19", "20", "22", "23", "27", "29", "30", "39")
ADDITIONS = ("20", "22", "23", "29", "30")
EXAMPLES = {
    "reference": "04 07 12 13 15 19 22 39",
    "freshClover": "04 07 12 13 15 19 22 30",
    "goldOnly": "04 07 12 13 15 19 22 23",
    "tornSeed": "04 07 12 13 14 15 19 22",
    "mixed": "04 07 12 13 15 19 27 39",
    "tornCandle": "04 07 12 14 15 19 27 39",
    "tornWild": "04 07 12 14 15 19 22 27",
    "tornGold": "04 07 12 14 15 19 22 23",
    "tornGrin": "04 07 12 14 15 19 23 29",
    "tornClover": "04 07 12 14 15 19 22 30",
    "supply": "07 15 19 20 22 23 29 30",
}
PHASES = {"fresh": 0, "note": 5, "gold": 4, "both": 29}
GRADES = settlement.LEVELS + ("special",)


def masks(wild):
    """One code per distinct placement, regardless of which cells were forced."""
    for positions in combinations(range(9), wild):
        yield "".join("J" if i in positions else "W" for i in range(9))


def joker_weights(q, j, b):
    """P(total Jokers | all remaining cells matched W or J and three W were fixed)."""
    if b not in (0, 1, 2) or not (0 <= j <= q <= 1 and q > 0):
        raise ValueError("Bad Joker or match probabilities")
    extra = j/q
    return {k: comb(6-b, k-b)*extra**(k-b)*(1-extra)**(6-k) for k in range(b, 7)}


def extra_grants(code, anvil, wild, clover):
    """A complete W/J mask. Use the earliest paying line through the clover."""
    if not set(code) <= {"W", "J"} or len(code) != 9:
        raise ValueError("Expected one target W and optional Jokers")
    wins, _ = rules.evaluate(code)
    if clover is not None:
        if clover not in range(1, 10):
            raise ValueError("Clover position must be 1 through 9")
        # On a jackpot every row has already won. Rows precede other lines.
        yield "FourLeafClover", wins[(clover-1)//3+1], 2
    if anvil and code.count("W") >= 4:
        yield "ResonantAnvil", "W", 1
    if wild:
        for i, sym in wins.items():
            if any(code[k] == "J" for k in rules.LINES[i-1]):
                yield "Wildcard", sym, 1


# N is a single grade roll, G a single roll with a golden upgrade,
# D the higher of two rolls, B both effects, J a Special, P a forced Prism.
def schedule(code, count, gold, grin, extras, clover=None):
    """Clover belongs to its winning row. Other extras drain at the first matching symbol."""
    by_symbol = Counter()
    by_line = Counter()
    for source, symbol, n in extras:
        if source == "FourLeafClover":
            if clover not in range(1,10):
                raise ValueError("Missing Clover location")
            by_line[(clover-1)//3+1, symbol] += n
        else:
            by_symbol[symbol] += n
    for grant in settlement.steps(code, gold, count, grin):
        symbol = grant["symbol"]
        kind = "J" if symbol == "Joker" else "P" if grant["forced"] else (
            "B" if grant["grin"] and grant["golden"] else
            "D" if grant["grin"] else "G" if grant["golden"] else "N")
        yield kind, grant["step"], grant["line"]
        if grant["copy"] == count:
            amount = by_symbol.pop(symbol, 0) + by_line.pop((grant["line"],symbol), 0)
            for _ in range(amount):
                yield "J" if symbol == "Joker" else "N", grant["step"], None
    if by_symbol or by_line:
        raise ValueError("Unpaid bonus grants")


@cache
def odds(kind, rare):
    """A fresh jackpot is too short to activate Legendary pity. Rare can activate."""
    if kind == "J":
        return (("special", 1.),)
    if kind == "P":
        return (("prism", 1.),)
    if kind not in ("N", "G", "B", "D"):
        raise ValueError("Unknown grant")
    return settlement.rarity_outcomes(rare if rare >= 20 else 0, 0, kind in "GB", kind in "BD")


def capped(tokens, grade):
    """Distribution of one signature's count, saturated at ten across two Prisms.

    Track only counter states that can still reach Rare pity in time. This
    marginal is sufficient because one ordinary target contributes at most
    four non-Prism signatures. Joker supplies the fifth, never a sixth.
    """
    if grade == "special":
        n = tokens.count("J")
        return min(5, n), min(10, n), n
    if grade not in settlement.LEVELS[:-1]:
        raise ValueError("Only non-Prism donations are counted")
    states = {(0, 0): 1.}
    expected = 0.
    for i, token in enumerate(tokens):
        remaining = len(tokens)-i-1
        nxt = defaultdict(float)
        for (r, total), mass in states.items():
            for result, probability in odds(token, r):
                chance = probability*mass
                is_match = result == grade
                # Once the next opening is too far away all lower counters
                # have the same downstream grade distribution.
                counter = r+1 if result in ("normal", "advanced", "special") else 0
                if counter+remaining <= 20:
                    counter = 0
                nxt[counter, min(10, total+int(is_match))] += chance
                if is_match:
                    expected += chance
        states = nxt
    if abs(fsum(states.values())-1.) > 1e-11:
        raise ValueError("Invalid grade mass")
    return (fsum(min(5, count)*p for (_, count), p in states.items()),
            fsum(count*p for (_, count), p in states.items()), expected)


def canonical(tokens):
    """Commute rolls only if no block between guaranteed resets can trigger pity."""
    if tokens.count("P") != 2:
        raise ValueError("Expected one doubled forced grant")
    if max(map(len, tokens.split("P"))) > 20:
        return tokens
    # Reduce equivalent orders for the expectation cache. No block in
    # either order can consult a counter of 20 at the start of a roll.
    draws = "".join(sorted(tokens.replace("P", "")))
    return draws[:20]+"PP"+draws[20:]


@lru_cache(maxsize=16384)
def moments(tokens):
    """Conditional expectation for two guaranteed Prisms. Keep incidental Prisms too."""
    if tokens.count("P") != 2 or len(tokens)>27:
        raise ValueError("Expected an X2 direct target jackpot")
    one = joint = 0.
    expected = {}
    for grade in GRADES:
        if grade == "prism":
            continue
        a, b, e = capped(tokens, grade)
        one += a
        joint += b
        expected[grade] = e
    # The Rare and Legendary corrections in this domain do not alter the
    # Prism mass. A golden upgrade promotes Legendary, even after Grin.
    rolls = [dict(odds(t, 0)).get("prism", 0.) for t in tokens if t != "P"]
    expected["prism"] = 2+fsum(rolls)
    if abs(fsum(expected.values())-len(tokens)) > 1e-9:
        raise ValueError("Grade expectations do not sum to the number of bodies")
    third = 1-prod(1-p for p in rolls)
    return dict(bodies=len(tokens), any_extra_prism=third, one=one, joint=joint,
                donors=len(tokens)-expected["prism"], **expected)

@cache
def choices(code, with_gold, with_clover):
    """Gold is uniform over actual non-Joker cells. Clover is uniform over cells.

    Independent uniform placements are model conditions. The three cells
    of a given row lead to the same claim and grant order.
    """
    cells = [i+1 for i, ch in enumerate(code) if ch != "J"] if with_gold else [None]
    rows = (1,4,7) if with_clover else (None,)
    if not cells:
        cells = [None]
    return [(g, c, 1/(len(rows)*len(cells))) for g in cells for c in rows]


@cache
def mean_by_jokers(k, rewards):
    """Average over every placement given exactly k Jokers."""
    if k not in range(7):
        raise ValueError("A sealed jackpot has at most six Jokers")
    paths = Counter()
    for code in masks(k):
        for gold, clover, mass in choices(code, "23" in rewards, "30" in rewards):
            extra = extra_grants(code, "20" in rewards, "22" in rewards, clover)
            tokens = "".join(t for t,_,_ in schedule(code, 2, gold, "29" in rewards, extra, clover))
            paths[canonical(tokens)] += mass/comb(9, k)
    if abs(fsum(paths.values())-1.)>1e-10:
        raise ValueError("Invalid layout mass")
    values = Counter()
    for key, weight in paths.items():
        for label, value in moments(key).items():
            values[label] += value*weight
    return dict(values)


def calculate(weights, ids, phase="fresh", target="W", ban="A"):
    """No prior success, forced correction or assists on the measured spin.

    Require an ordinary donor, X2, the chosen ordinary settings when needed,
    fresh once-per-wave grants, and the indicated alignment of core counters.
    """
    codes = tuple(sorted(set(ids)))
    if len(ids)!=len(codes) or len(codes)>8 or set(REQUIRED)-set(codes) or set(codes)-set(REQUIRED+OPTIONS):
        raise ValueError("Use two to eight distinct modeled cores including 07 X2 and 15 Bloodline Seal")
    if target not in weights or ban not in weights or ban == target:
        raise ValueError("Require an ordinary target and a separate ban")
    if phase not in PHASES:
        raise ValueError("Expected fresh, gold, note or both")
    prior = PHASES[phase]
    j = .015*("13" in ids) + .02*("22" in ids)
    fixed = int("19" in ids) + int("14" in ids and (prior+1)%6==0)
    gold = "23" in ids and (prior+1)%5==0
    prepared = rules.prepared_weights(weights, target if "12" in ids else None, ban if "04" in ids else None)
    q = j+(1-j)*prepared[target]
    jackpot = q**(6-fixed)
    rewards = tuple(k for k in ADDITIONS if k in ids and (k!="23" or gold))
    avg = Counter()
    for k, mass in joker_weights(q, j, fixed).items():
        if mass:
            for label, value in mean_by_jokers(k, rewards).items():
                avg[label] += mass*value
    return dict(ids=list(codes), phase=phase, target=target, ban=ban if "04" in ids else None,
                gold=gold, fixed=fixed, joker=j, match=q, direct=jackpot, paid=dict(avg),
                mean_prisms=jackpot*avg["prism"], mean_levels=jackpot*avg["joint"],
                third=jackpot*avg["any_extra_prism"])


def screen(weights):
    """All eight-slot combinations in the selected pool on a Warrior opener."""
    for rest in combinations(OPTIONS, 6):
        ids = sorted((*REQUIRED, *rest))
        for phase in PHASES:
            # Keep all regimes for chance comparisons, including unaffected controls.
            yield "+".join(ids)+"/"+phase, calculate(weights, ids, phase)

RATES = ("direct", "mean_prisms", "mean_levels", "third")
WEIGHTS = Counter("both" if step%30==0 else "gold" if step%5==0 else "note" if step%6==0 else "fresh"
                  for step in range(1,31))
CONDITIONS = (
    "W41, first spin on Nudge, full research, matching Bloodline Seal donor, X2 paid, no pity on entry. "
    "Crown targets the requested symbol and Ban excludes the other when equipped. "
    "Only the fresh direct target jackpot contributes. No assists, rerolls, preparatory failures, "
    "income, acquisition or later battles. Independent ordinary draws, uniform forced layouts and "
    "independent uniform Clover and final non-Joker gold locations are model assumptions."
)


def examples():
    return {k: "+".join(sorted(v.split())) for k,v in EXAMPLES.items()}


def cycles(records):
    """A sensitivity check over all 30 prior alignments with equal weight on each.

    Do not treat this as a run frequency. Cores can be acquired separately
    and the player can change how many prior preparations to make.
    """
    out = {}
    for key, row in records.items():
        code, phase = key.split("/")
        if phase != "fresh":
            continue
        values = {k: fsum(records[code+"/"+a][k]*w for a,w in WEIGHTS.items())/30 for k in RATES}
        out[code] = dict(ids=row["ids"], **values)
    return out


def frontier(records):
    """Non-dominated rows under simultaneous maximization of direct payout measures."""
    groups = {}
    for key, r in sorted(records.items()):
        # Round only for grouping numerical ties. Preserve unrounded values in the data.
        vector = tuple(round(r[k],14) for k in RATES)
        groups.setdefault(vector, []).append(key)

    def dominates(a,b):
        return a!=b and all(x>=y for x,y in zip(a,b))

    return [k for v, cohort in groups.items() if not any(dominates(w,v) for w in groups) for k in cohort]


def normalize(data, catalog):
    rows = data["jackpot_model"] = dict(screen(catalog["constants"]["slot"]["symbolWeights"]))
    average = data["jackpot_cycle"] = cycles(rows)
    panel = data["jackpot_frontier"] = {"cycle": frontier(average)}
    for phase in PHASES:
        subset = {k:r for k,r in rows.items() if r["phase"]==phase}
        panel[phase] = frontier(subset)


def validate_model(c, data, catalog):
    queries = catalog["signature_queries"]
    for sym, defs in queries.items():
        if sym != "Joker":
            tags = [defs[g] for g in settlement.LEVELS[:-1]]+[queries["Joker"]["special"]]
            c.check("direct", sym+"/distinct", len(set(tags)),5)
    rows, cycles_table = data["jackpot_model"], data["jackpot_cycle"]
    c.check("direct", "profiles", len(rows), comb(len(OPTIONS),6)*len(PHASES))
    c.check("direct", "cycles", len(cycles_table), comb(len(OPTIONS),6))
    c.check("direct", "frontier", sorted(data["jackpot_frontier"]),sorted((*PHASES,"cycle")))
    for name, key in examples().items():
        c.check("direct", "examples/"+name, key in cycles_table,True)
    for key,r in rows.items():
        def check(k,v,expected):
            c.check("direct", key+"/"+k,v,expected)
        check("key", "+".join(r["ids"])+"/"+r["phase"],key)
        check("pool",len(set(r["ids"])),8)
        check("direct",r["direct"],r["match"]**(6-r["fixed"]))
        check("cost",r["mean_prisms"],r["direct"]*r["paid"]["prism"])
        check("pair",r["mean_levels"],r["direct"]*r["paid"]["joint"])
        check("third",r["third"],r["direct"]*r["paid"]["any_extra_prism"])
        p = r["paid"]
        check("bodies",p["bodies"],fsum(p[g] for g in GRADES))
        check("bounds",0 < p["one"] <= p["joint"]+1e-10 and p["joint"]<=p["donors"]+1e-10
              and p["donors"]<=25+1e-10 and 16-1e-10 <= p["bodies"]<=27+1e-10,True)
        check("grades",2-1e-10<=p["prism"] and 0<=p["any_extra_prism"]<=p["prism"]-2+1e-10,True)
    for name, v in cycles_table.items():
        phases = [rows[name+"/"+k] for k in PHASES]
        for k in RATES:
            c.check("cycle",name+"/"+k,min(r[k] for r in phases)-1e-12<=v[k]<=max(
                r[k] for r in phases)+1e-12,True)
    for family, candidates in data["jackpot_frontier"].items():
        table = cycles_table if family=="cycle" else {k:v for k,v in rows.items() if v["phase"]==family}
        for k in RATES:
            c.check("frontier",family+"/"+k,max(table[i][k] for i in candidates),max(v[k] for v in table.values()))
