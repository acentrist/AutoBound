"""Manual stop experiments and W41 golden-cell, Joker and rarity interactions."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
from math import floor, fsum

from autobound.mechanics import rules

SEEDS = (25,85,137,197,263,331,457,503,611,719,821,947,1103,1259,1471,1597)
TIMES = (0,1,2,4,7,8,9,10,18,25,33,40,47,55,63,70,78,85,100,170,250,490,501)
SPLIT = dict(left=(30,85,180), right=(180,85,30), early=(10,10,18),
             aligned=(18,18,25), late=(25,25,33))
LEVELS = ("normal","advanced","rare","legendary","prism")
CODES = ("WJWAMDHAS","WJWWWWWWW","JJJAMDHAS","WWJJJAWWJ","JJJJJJJJJ",
         "WWWWWWWWW","WJJJJJJJJ","WWWWWWWWJ","JJJJJJJJW","AHSWMDWAS")


def hammer_cases():
    for kind in ("plain","assisted"):
        for seed in SEEDS:
            for label in (*TIMES, *SPLIT):
                yield f"{kind}/{seed}/{label}"


def golden_cases():
    for code in CODES:
        for count in (1, 2):
            for mode in ("base", "pity"):
                for cell in range(1,10):
                    yield f"{code}/{count}/{mode}/{cell}/223"
    for i in range(1,65):
        code = CODES[int(i>48)]
        yield f"{code}/2/base/{1+i%2}/{2039+i*2}"


def shift(ticks, speed=8, accel=.12, period=64):
    """Fixed increments of 1/60 s. Position integrates the speed after each update."""
    if ticks < 0 or accel <= 0 or speed <= 0 or period <= 0:
        raise ValueError("Invalid timing")
    position = fsum(speed*(1-max(0, 1-j/(60*accel))**2)/60 for j in range(1, ticks+1))
    move = floor(position)+1
    return dict(position=position, shift=move, stop=(-move)%period+1,
                phase="accelerate" if ticks < 60*accel else "cruise")


def planned_fixed(row):
    """Which reserved strip indices and intended screen locations actually coincide?"""
    kept = []
    for cell, char in row["fixed"]:
        y, x = divmod(cell-1, 3)
        reel = row["stops"][x]
        mark = (62,62,61)[x]+y
        visible = (mark-reel["stop"])%reel["period"]
        kept.append(dict(cell=cell, symbol=char, column=x+1, mark=mark,
                         final=visible*3+x+1 if visible<3 else None,
                         aligned=visible==y, same=row["grid"][cell-1]==char))
    return kept


def hammer_summary(rows):
    groups = defaultdict(Counter)
    for key, row in rows.items():
        kind, _, timing = key.split("/")
        v = groups[kind+"/"+timing]
        reserved = planned_fixed(row)
        v.update(trials=1, fixed=len(reserved), visible=sum(p["final"] is not None for p in reserved),
                 aligned=sum(p["aligned"] for p in reserved), coincident=sum(p["same"] for p in reserved),
                 all_aligned=int(bool(reserved) and all(p["aligned"] for p in reserved)),
                 equal=int(row["grid"]==row["pending"]), jackpot=int(rules.evaluate(row["grid"])[1]))
    return {key:dict(v) for key,v in sorted(groups.items())}


def check_hammer(c, rows):
    c.check("hammer", "panel", sorted(rows), sorted(hammer_cases()))
    for key,v in rows.items():
        kind, seed, timing = key.split("/")
        dates = SPLIT[timing] if timing in SPLIT else (int(timing),)*3
        c.fields("hammer", key, v, dict(done=True, seed=int(seed), kind=kind))
        c.check("hammer", key+"/cols", len(v["stops"]), 3)
        c.check("hammer", key+"/fixed", sorted(p[1] for p in v["fixed"]),
                ["J","W","W","W"] if kind=="assisted" else [])
        marks = planned_fixed(v)
        for j, (reel, ticks) in enumerate(zip(v["stops"], dates)):
            ref = key+f"/{j+1}"
            keep = {str(p["mark"]):p["symbol"] for p in marks if p["column"] == j+1}
            c.fields("hammer", ref, reel, dict(shift(ticks), speed=8, accel=.12, period=64,
                     valid=True, ok=True, already=False, at=ticks, keep=keep, still=keep,
                     settled=v["grid"][j::3]))
        for p in marks:
            c.check("hammer", key+"/pending", v["pending"][p["cell"]-1], p["symbol"])
            if p["final"] is not None:
                c.check("hammer", key+"/visible", v["grid"][p["final"]-1], p["symbol"])
            if timing == "aligned":
                c.check("hammer", key+"/aligned", p["final"], p["cell"])


def pity(rare=0, legend=0):
    return dict(unitsSinceRare=rare, unitsSinceLegendary=legend)


def advance(rare, legend, grade):
    top = grade in ("legendary", "prism")
    return 0 if top or grade == "rare" else rare+1, 0 if top else legend+1


def steps(code, cell, count, grin=True):
    """A fully evaluated fresh 3x3 draw. Cell is the actual 1-based location after relocation."""
    if len(code)!=9 or set(code)-set("WASMDHJ") or count not in (1,2):
        raise ValueError("Expected nine Stage 1 symbols (J for Joker), one or two bodies per line")
    if cell is not None and (cell not in range(1,10) or code[cell-1]=="J"):
        raise ValueError("Use a final non-Joker position, or omit the golden cell")
    wins, _ = rules.evaluate(code)
    last = rules.payout(code)["prism"]
    for step, (line, sym) in enumerate(wins.items(), 1):
        indices = rules.LINES[line-1]
        forced = step == last
        golden = cell is not None and cell-1 in indices
        best = grin and not forced and sym!="Joker" and any(code[k]=="J" for k in indices)
        if best:
            grin = False
        for pos in range(1,count+1):
            yield dict(step=step, line=line, symbol=sym, forced=forced, golden=golden,
                       grin=best and pos==1, copy=pos)


def upgrade(grade):
    return LEVELS[min(4, LEVELS.index(grade)+1)]


@lru_cache(maxsize=2048)
def rarity_outcomes(rare, legend, golden, grin):
    """Full Stage 1 research. Higher of two independent rolls, then a one-grade increase."""
    p = rules.grade_boost(rare, legend, True, True, 3)[0]
    out = defaultdict(float)
    smaller = 0.0
    for grade in LEVELS:
        chance = p[grade]
        if chance:
            mass = chance * (chance+2*smaller) if grin else chance
            out[upgrade(grade) if golden else grade] += mass
        smaller += chance
    return tuple(out.items())


@lru_cache(maxsize=1024)
def prism_distribution(code, cell, count=2, rare=0, legend=0, grin=True):
    """Conditional on board, actual gold location, fresh claims and entering counters.

    This does not model the frequency or acquisition cost of those conditions.
    State transitions use the grade after all measured upgrades. The rare and
    legendary pity counters are shared by successive grants on this board.
    """
    if min(rare, legend) < 0:
        raise ValueError("Negative counter")
    states = {(rare,legend,0):1.}
    for grant in steps(code, cell, count, grin):
        nxt = defaultdict(float)
        for (r,l,n), mass in states.items():
            if grant["symbol"] == "Joker":
                grades = (("special", 1.),)
            elif grant["forced"]:
                grades = (("prism", 1.),)
            else:
                grades = rarity_outcomes(r,l,grant["golden"],grant["grin"])
            for g,chance in grades:
                nxt[(*advance(r,l,g), n+int(g=="prism"))] += mass*chance
        states = nxt
    dist = defaultdict(float)
    for (_,_,n),p in states.items():
        dist[n] += p
    total = fsum(dist.values())
    if abs(total-1)>1e-10:
        raise ValueError("Invalid probability mass")
    return tuple(sorted((n,p/total) for n,p in dist.items()))


def forecast(code, cell, count=2, rare=0, legend=0, grin=True):
    odds = dict(prism_distribution(code, cell, count, rare, legend, grin))
    guaranteed = sum(x["forced"] for x in steps(code, cell, count, grin))
    def at_least(limit):
        return min(1.0, fsum(p for n,p in odds.items() if n>=limit))
    return dict(code=code, actual_cell=cell, multiplier=count, grin_available=grin,
                counters=pity(rare,legend), guaranteed=guaranteed,
                mean=fsum(n*p for n,p in odds.items()), one_or_more=at_least(1),
                two_or_more=at_least(2), beyond_guaranteed=at_least(guaranteed+1),
                distribution={str(n):p for n,p in odds.items()})


def annotate(row):
    """Pair each noteSpawn with the actual candidate grades and preceding upgrades."""
    seq = []
    current = None
    for event in row["log"]:
        name = event["name"]
        if name == "goldenLeverClaim":
            current = dict(line=event["args"][1], golden=event["out"][0] == "prism", grin=False)
        elif name == "claim":
            current["symbol"] = event["args"][2]
            current["claimed"] = event["out"][0]
        elif name == "chooseGrade":
            current["grin"] = True
            current["draws"] = event["args"][::2]
            current["kept"] = event["out"][0]
        elif name == "upgradeGoldenLeverGrade":
            current["rolled"] = event["args"][0]
            current["upgraded"] = event["out"][0]
        elif name == "noteSpawn":
            member = row["award"]["members"][len(seq)]
            grade = event["args"][0]
            forced = member.get("forcedStep") is not None
            case = dict(current, grade=grade, forced=forced, counters=event["pity"],
                        step=1+len(seq)//row["count"], copy=1+len(seq)%row["count"])
            if grade=="prism":
                case["origin"] = ("guaranteed" if forced else "lever" if case.get("rolled")=="legendary"
                                  else "roll")
            seq.append(case)
            current = dict(line=case["line"], symbol=case["symbol"], golden=case["golden"],
                           grin=False, claimed=False)
    return seq


def normalize(data):
    data["hammer_summary"] = hammer_summary(data["hammer_time"])
    grants = {}
    for key, row in data["golden_delivery"].items():
        x = annotate(row)
        f = forecast(row["code"], row.get("chosen"), row["count"],
                     row["before"]["unitsSinceRare"], row["before"]["unitsSinceLegendary"])
        grants[key] = dict(actual=row.get("chosen"), initial=row["cell"], forecast=f,
                           records=x, origins=dict(Counter(t["origin"] for t in x if "origin" in t)))
    data["golden_grants"] = grants


def check_delivery(c, key, row, summary):
    code, count, mode, cell, seed = key.split("/")
    count, cell, seed = int(count), int(cell), int(seed)
    lines, jackpot = rules.evaluate(code)
    payout = rules.payout(code)
    r, l = (200,1000) if mode=="pity" else (0,0)
    c.fields("golden", key, row, dict(code=code, count=count, flavor=mode, cell=cell, seed=seed,
                                     cycle=True, max="prism", before=pity(r,l)))
    chosen = row.get("chosen")
    choices = [j+1 for j,symbol in enumerate(code) if symbol!="J"]
    c.check("golden", key+"/source", row["source"] in range(1,10), True)
    c.check("golden", key+"/chosen", chosen in choices if choices else chosen is None, True)
    if cell in choices:
        c.check("golden", key+"/unchanged", chosen, cell)
    stage = dict(slot=chosen, input=chosen) if chosen is not None else {}
    track = dict(before=stage, after=stage)
    c.fields("golden", key, row, dict(applyPostEvaluate=track, applyWinPostEvaluate=track if lines else None))
    award = row["award"]
    c.fields("golden", key, award, dict(award=jackpot, code=code))
    n = len(lines)*count
    log = row["log"]
    bodies = list(award["members"])
    calls = list(award["calls"])
    seq = list(steps(code, chosen, count))
    c.check("golden", key+"/size", len(bodies), n)
    c.check("golden", key+"/calls", len(calls), len(lines))
    c.check("golden", key+"/notes", len(summary["records"]), n)
    for pos,(line,sym) in enumerate(lines.items(),1):
        special = (payout["prism"] or (len(lines) if jackpot else None)) == pos
        c.fields("golden", key+f"/{pos}", calls[pos-1], dict(step=pos,line=line,sym=sym,n=count,special=special))
    counts = Counter(e["name"] for e in log)
    c.check("golden", key+"/claims", counts["goldenLeverClaim"], len(calls))
    c.check("grin_delivery", key+"/claims", counts["claim"], len(calls))
    c.check("grin_delivery", key+"/choices", counts["chooseGrade"], sum(g["grin"] for g in seq))
    c.check("golden", key+"/upgrades", counts["upgradeGoldenLeverGrade"], sum(g["golden"] for g in seq))
    for e in log:
        if e["name"] == "chooseGrade":
            a, pa, b, pb = e["args"]
            selected = (a,pa) if LEVELS.index(a)>=LEVELS.index(b) else (b,pb)
            c.check("grin_delivery", key+"/higher", e["out"], list(selected))
            state = e["pity"]
            odds = rules.grade_boost(state["unitsSinceRare"],state["unitsSinceLegendary"],True,True,3)[0]
            for grade,chance in ((a,pa),(b,pb)):
                c.check("grin_delivery", key+"/odds/"+grade, chance, odds[grade])
    for i,(grant,body,trace) in enumerate(zip(seq, bodies, summary["records"]),1):
        ref = key+f"/{i}"
        c.fields("golden", ref, trace, dict(grant, claimed=grant["grin"], counters=pity(r,l)))
        grade = trace["grade"]
        c.fields("golden", ref, body, dict(symbol=grant["symbol"], grade=grade,
                 marker=grade=="prism", forcedStep=grant["step"] if grant["forced"] else None))
        if grant["symbol"]=="Joker" or grant["forced"]:
            c.check("golden", ref+"/guarantee", grade, "special" if grant["symbol"]=="Joker" else "prism")
        if grant["grin"]:
            c.check("grin_delivery", ref+"/order", trace["kept"], trace.get("rolled",grade))
        if grant["golden"]:
            c.fields("golden", ref, trace, dict(upgraded=grade))
            c.check("golden", ref+"/tier", grade, upgrade(trace["rolled"]))
        r,l = advance(r,l,grade)
    c.check("golden", key+"/end", row["after"], pity(r,l))
    fc = summary["forecast"]
    c.check("golden", key+"/mass", fsum(fc["distribution"].values()), 1)
    c.check("golden", key+"/minimum", fc["guaranteed"], count if payout["prism"] else 0)
    c.check("golden", key+"/support", str(sum(summary["origins"].values())) in fc["distribution"], True)


def validate(c, data):
    check_hammer(c, data["hammer_time"])
    rows = data["golden_delivery"]
    c.check("golden", "panel", sorted(rows), sorted(golden_cases()))
    for key, row in rows.items():
        check_delivery(c, key, row, data["golden_grants"][key])
