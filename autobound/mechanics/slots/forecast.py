"""Forecast a detached paid opener from an explicitly supplied synthetic input stream.

All clocks, weights and transaction guards here belong to the single W41 test field.
This module reads neither a running process nor a save. The inputs are artificial.
"""
from __future__ import annotations

from collections import Counter
from math import floor

from autobound.mechanics import rules
from autobound.mechanics.slots import draws

ORDER = "WASMHD"
DELAYS = (0,1,4)
ARMS = ("immediate","timed","flexible","challenge")
N = 4096
LIMITS = ("Private W41 Nudge fixture, 500 gold, eight supplied cores, five prior preparations and "
          "one donor of each ordinary symbol. The supplied generator values are known before selection. "
          "No inference from a player seed, visible board or ordinary play history.")
DESIGN = {"immediate":"W with A banned, no delay.",
          "timed":"W with A banned, earliest predicted direct hit at 0, 1 or 4 ticks.",
          "flexible":"First predicted direct hit in delay, donor and ban order. Match the Crown to the donor.",
          "challenge":"Cycle through all 108 conditions irrespective of the forecast."}


def offsets(values):
    """Seven effects draw blocks of 7, 9 or 11 numbers in this sample."""
    pos = 0
    for n in range(7):
        pos += 7+2*floor(3*values[pos])
        if n>=4:
            yield pos


def position_draws(x):
    """One uniform Joker proposal and a Fisher-Yates permutation."""
    cell = 1+3*floor(3*x[0])+floor(3*x[1])
    order = list(range(1,10))
    for i,r in zip(range(8,0,-1),x[2:10],strict=True):
        j = floor((i+1)*r)
        order[i],order[j] = order[j],order[i]
    return cell,order


def allocate(jokers,picks,substitutes):
    """Reserve Jokers first, then accept each Seal proposal or the first unused reserve."""
    taken = set()
    def put(cell):
        if cell in taken:
            cell = next(x for x in substitutes if x not in taken)
        taken.add(cell)
        return cell
    wild = [put(x) for x in jokers]
    return [put(x) for x in picks]+wild


def placement(values):
    a,p = position_draws(values[:10])
    b,q = position_draws(values[10:20])
    return allocate([a,b],p[:3],q)


def board(values,weights,joker):
    seq = iter(values)
    result = []
    for _ in range(9):
        if joker>0 and next(seq)<joker:
            result.append("J")
            continue
        v = next(seq)
        for sym in ORDER:
            v -= weights[sym]
            if v<0:
                result.append(sym)
                break
        else:
            raise ValueError("Invalid categorical distribution")
    return "".join(result)


def weighted_choices(weights):
    return [(target,ban,rules.prepared_weights(weights,target,ban))
            for target in ORDER for skip in ORDER for ban in (None if skip==target else skip,)]


def options(values,choices):
    for dt,pos in zip(DELAYS,offsets(values),strict=True):
        fix = placement(values[pos:pos+20])
        for target,ban,weights in choices:
            code = board(values[pos+20:],weights,.035)
            cells = list(code)
            for index,sym in zip(fix,target*3+"JJ",strict=True):
                cells[index-1] = sym
            pending = "".join(cells)
            yield dict(target=target,ban=ban,dt=dt,fix=fix,offset=pos,generated=code,pending=pending,
                       hit=draws.forced(pending,target))


def decide(values,i,choices):
    """Recompute all plans without access to any grant, payment or observed board."""
    if len(values)!=115 or any(not 0<=x<1 for x in values) or i<1:
        raise ValueError("Expected 115 uniform inputs and a positive sample number")
    rows = list(options(values,choices))
    base = rows[1]
    compare = [r for r in rows if r["hit"]]
    timed = next((r for r in compare if r["target"]=="W" and r["ban"]=="A"),base)
    return dict(immediate=base,timed=timed,flexible=next(iter(compare),base),
                challenge=rows[(i-1)%len(rows)]),compare


def summarize(samples):
    results = {}
    base = {i for i,r in enumerate(samples) if r["actual"]["immediate"]["guarantees"]}
    for key in ARMS:
        matches = Counter()
        successful,arms,units = set(),Counter(),0
        for i,r in enumerate(samples):
            t,d = r["actual"][key],r["plans"][key]
            matches.update(generated=int(d["generated"]==t["generator"]),fixed=int(d["fix"]==t["fix"]),
                           grid=int(d["pending"]==t["grid"]),prepared=int(d["pending"]==t["pending"]),
                           hit=int(d["hit"]==bool(t["guarantees"])))
            if t["guarantees"]:
                successful.add(i)
                units += t["guarantees"]
                arms[(t["target"],str(d["dt"]))] += 1
        n = len(samples)
        results[key] = dict(draws.contrast(successful,base,n), design=DESIGN[key],units=units,
                            per_input=units/n,matches=dict(matches),
                            winners={s:sum(arms[s,str(dt)] for dt in DELAYS) for s in ORDER},
                            timing={str(dt):sum(arms[s,str(dt)] for s in ORDER) for dt in DELAYS})
    return dict(conditions=LIMITS,ids=list(draws.IDS),tick_rate=60,profiles=results,
                priority=list(ORDER),delay_ticks=list(DELAYS),sample_size=len(samples))


def normalize(data):
    data["forecasts"] = summarize(data["forecast"])


def validate(c,data,catalog,n=N):
    name = "forecast"
    choices = weighted_choices(catalog["constants"]["slot"]["symbolWeights"])
    trials = data[name]
    c.check(name,"n",len(trials),n)
    for i,r in enumerate(trials,1):
        c.check(name,f"{i}/seed",r["seed"],2400613+251*i)
        pred,_ = decide(r["values"],i,choices)
        c.check(name,f"{i}/targets",sorted(r["plans"]),sorted(ARMS))
        c.check(name,f"{i}/actual",sorted(r["actual"]),sorted(ARMS))
        for key,entry in pred.items():
            at = key+f"/{i}"
            c.fields(name,at+"/choice",r["plans"][key],entry)
            a = r["actual"][key]
            target,ban = entry["target"],entry["ban"]
            c.fields(name,at+"/check",a,dict(prefix=entry["offset"],preparation=20,target=target,ban=ban,
                     generator=entry["generated"],fix=entry["fix"],grid=entry["pending"],pending=entry["pending"],
                     paidSpins=0,x=2,cost=200,after=200,guarantees=2*entry["hit"],
                     seal=dict(used=41,symbol=target),eligibility={"04":ban is None,"07":True,"12":True}))
            draws.validate_payment(c,at,a["grid"],2,a["guarantees"],a["prisms"],a["total"])
    summary = data["forecasts"]["profiles"]
    for key in ARMS:
        r = summary[key]
        c.check(name,key+"/all",list(r["matches"].values()),[n]*5)
        c.check(name,key+"/receipts",sum(r["winners"].values())*2,r["units"])
        c.check(name,key+"/delay",sum(r["timing"].values()),r["win"]["count"])
    for key in ("timed","flexible"):
        c.check(name,key+"/retained",summary[key]["lost"],0)
