"""Paired controls on isolated W41 first draws. No process-state or player inputs."""
from __future__ import annotations

from math import comb
from statistics import mean

from autobound.mechanics import rules
from autobound.mechanics.slots import delivery, study

N = 4096
ARMS = ("start","repeat","reverse","single","pause","long","skipM","skipL","map","heavy","light","base","alt")
DELAYS = (0,1,2,60)
SYMS = "WASMDH"
IDS = ("04","07","12","13","14","15","19","22")
MATCH = ("generator","fix","pending","grid","total","prisms","guarantees","calls")
LIMITS = ("Private Nudge opener at W41. Five prior preparations. Crown and donor match, X2 funded "
          "unless marked single. Initial private states are paired within a panel only. "
          "A union over alternative decisions is a retrospective upper count, unavailable at decision time.")


def ban_arms():
    for target in SYMS:
        for banned in "-"+SYMS:
            if target!=banned:
                yield target+"/"+banned, target, None if banned=="-" else banned


def chance(weights, target, ban):
    if target not in weights or target==ban or ban is not None and ban not in weights:
        raise ValueError("Use an ordinary target and an optional different banned symbol")
    p = rules.prepared_weights(weights,target,ban)[target]
    return (.035+.965*p)**4


def forced(grid, target):
    return len(grid)==9 and target in grid and set(grid)<={target,"J"}


def discordance_p(gained, lost):
    """Exact two-sided conditional binomial tail for a paired binary outcome.

    This is a descriptive symmetry check on one contrast. It assumes iid
    labels and does not adjust for choosing among several alternatives.
    """
    if any(type(i) is not int or i < 0 for i in (gained, lost)):
        raise ValueError("Expected two counts")
    n = gained+lost
    if gained == lost:
        return 1.
    return sum(comb(n,k) for k in range(min(gained,lost)+1)) / (1 << (n-1))


def contrast(hits, baseline, n):
    """Pair by shared PRIVATE input index. Never subtract two unpaired rates."""
    both = len(hits & baseline)
    a,b = len(hits-baseline),len(baseline-hits)
    if n<1 or a+b+both>n:
        raise ValueError("Invalid paired comparison")
    return dict(both=both, gained=a, lost=b, neither=n-a-b-both, net=a-b,
                difference=(a-b)/n, discordance_p=discordance_p(a,b), win=study.interval(len(hits),n))


def compare(pairs, reference):
    n = len(reference)
    return {name:dict(n=n, identical={field:sum(v[field]==b[field] for v,b in zip(rows,reference,strict=True))
                                      for field in MATCH},
                      love=sum(x["l"] for v in rows for x in v["calls"].values()),
                      lua=sum(x["m"] for v in rows for x in v["calls"].values()),
                      phases={phase:sum(v["calls"].get(phase,{}).get("l",0) for v in rows)
                              for phase in sorted({k for v in rows for k in v["calls"]})},
                      hits=sum(v["guarantees"]>0 for v in rows))
            for name,rows in pairs.items()}


def summarize(draws, timing, attempts, weights):
    base = {k:[draws[f"{i}/{k}"] for i in range(1,25)] for k in ARMS}
    checks = compare(base,base["start"])
    times = {}
    hits = {key:{i for i,r in enumerate(v) if r[1]} for key,v in timing.items()}
    for label,values in timing.items():
        reference = timing["0"]
        calls = [x[4] for x in values]
        times[label] = dict(contrast(hits[label],hits["0"],len(reference)),
                identical=sum(r[0]==ref[0] for r,ref in zip(values,reference,strict=True)),
                delays=[min(calls),max(calls)], draws=mean(calls), bodies=mean(x[3] for x in values),
                mean_prisms=mean(x[2] for x in values))
    choose = {}
    for key, target, ban in ban_arms():
        values = attempts[key]["rows"]
        ref = attempts[target+"/-"]["rows"]
        hits[key] = {i for i,(code,pos,calls) in enumerate(values) if forced(code,target)}
        choose[key] = dict(contrast(hits[key],hits[target+"/-"],len(ref)),
                identical=sum(r[0]==r0[0] for r,r0 in zip(values,ref,strict=True)),
                target=target, ban=ban, direct=chance(weights,target,ban))
    unions = {target:len(set.union(*(hits[k] for k in choose if k[0]==target))) for target in SYMS}
    unions["delay"] = len(set.union(*(hits[k] for k in times)))
    return dict(conditions=LIMITS, ids=list(IDS), repeat=checks, delays=times, bans=choose,
                hindsight=unions, labels=dict(delay="1000159+199*i",ban="307209+131*i",repeat="201039+73*i",
                start=1,math_offset=23))


def normalize(data,catalog):
    data["random_inputs"] = summarize(data["draw_repeat"],data["phase_draw"],data["draw_pairs"],
                                       catalog["constants"]["slot"]["symbolWeights"])


def validate_payment(c,key,grid,x,actual,prisms,bodies):
    f = delivery.payment(grid,multiplier=x,ids=("22",))
    c.check("draw_grants",key+"/guarantee",actual,f["guaranteed"])
    c.check("draw_grants",key+"/balance",bodies,f["base"]+sum(n for _,_,n in f["extras"]))
    c.check("draw_grants",key+"/rarity",actual<=prisms<=bodies,True)


def validate(c,data,catalog,n=N):
    out = data["random_inputs"]
    weights = catalog["constants"]["slot"]["symbolWeights"]
    repeat = data["draw_repeat"]
    keys = ["methods"]+[f"{i}/{k}" for k in ARMS for i in range(1,25)]
    c.check("draw_control","keys",sorted(repeat),sorted(keys))
    c.check("draw_control","methods",repeat["methods"],
            {k:"function" for k in ("getRandomSeed","setRandomSeed","getRandomState","setRandomState")})
    for arm in ARMS:
        for i in range(1,25):
            key = f"{i}/{arm}"
            t = repeat[key]
            m = 1 if arm=="single" else 2
            cash = 400 if m==1 else 200
            target = "A" if arm=="alt" else "W"
            ban = dict(base=None,heavy="S",light="D",alt="W").get(arm,"A")
            c.fields("draw_control",key,t,dict(seed=2014,code=arm,x=m,before=500,after=cash,cost=cash,
                     paidSpins=0,ban=ban,target=target,recipient="W",j=.035,post={"used":41},
                     seal=dict(used=41,symbol=target),eligibility={"04":ban is None,"07":True,"12":True}))
            fixed = t["fix"]
            c.check("draw_control",key+"/position",len(set(fixed))==len(fixed)==5,True)
            board = list(t["generator"])
            c.check("draw_control",key+"/legal", len(board)==9 and set(board)<=(set(SYMS+"J")-{ban}),True)
            for j,v in zip(fixed,target*3+"JJ",strict=True):
                if not 1<=j<=9:
                    raise ValueError("Invalid forced cell")
                board[j-1] = v
            c.fields("draw_control",key,t,dict(pending="".join(board),grid="".join(board)))
            c.check("draw_control",key+"/sampled",bool(t["trace"]),i<=4)
            c.check("draw_control",key+"/lua",sum(q["m"] for q in t["calls"].values()),0)
            c.check("draw_control",key+"/love",all(t["calls"][k]["l"]>0
                    for k in ("prepare","draw","layout","reveal")),True)
            c.check("draw_control",key+"/trace",all(x[0]=="l" and x[1] in t["calls"] for x in t["trace"]),True)
            if arm in ("repeat","reverse","skipM","map","single"):
                base = repeat[f"{i}/start"]
                fields = MATCH if arm!="single" else ("generator","fix","pending","grid")
                for field in fields:
                    c.check("draw_control",key+"/"+field,t[field],base[field])
            validate_payment(c,key,t["grid"],m,t["guarantees"],t["prisms"],t["total"])

    phases = data["phase_draw"]
    c.check("draw_delay","keys",sorted(phases),sorted(map(str,DELAYS)))
    for key,rows in phases.items():
        c.check("draw_delay",key+"/n",len(rows),n)
        for j,(grid,guaranteed,prisms,bodies,draws,cash,pending) in enumerate(rows,1):
            at = f"delay/{key}/{j}"
            c.check("draw_delay",at+"/price",cash,200)
            c.check("draw_delay",at+"/preparation",grid,pending)
            c.check("draw_delay",at+"/calls",draws>0,True)
            c.check("draw_delay",at+"/legal",len(grid)==9 and set(grid)<=set("WSMDHJ")
                    and grid.count("W")>=3 and grid.count("J")>=2,True)
            validate_payment(c,at,grid,2,guaranteed,prisms,bodies)
        c.check("draw_delay",key+"/hits",out["delays"][key]["win"]["count"],sum(x[1] for x in rows)//2)
    cases = data["draw_pairs"]
    c.check("draw_ban","keys",sorted(cases),sorted(k for k,_,_ in ban_arms()))
    base = cases["W/-"]["rows"]
    for key,target,ban in ban_arms():
        r = cases[key]
        pred = rules.prepared_weights(weights,target,ban)
        c.fields("draw_ban",key,r,dict(target=target,ban=ban,multiplier=2,joker=.035))
        c.fields("draw_ban",key,r["weights"],pred)
        c.check("draw_ban",key+"/n",len(r["rows"]),n)
        allowed = set(SYMS+"J")-{ban}
        hits = 0
        for i,(board,marks,count) in enumerate(r["rows"]):
            path = f"{key}/{i+1}"
            c.check("draw_ban",path+"/support",len(board)==9 and set(board)<=allowed,True)
            c.check("draw_ban",path+"/positions",marks,base[i][1])
            c.check("draw_ban",path+"/distinct",len(set(marks))==5 and set(marks)<=set("123456789"),True)
            c.check("draw_ban",path+"/forced","".join(board[int(j)-1] for j in marks),target*3+"JJ")
            c.check("draw_ban",path+"/calls",count>0,True)
            hits += not board.translate(str.maketrans("","",target+"J"))
        summary = out["bans"][key]
        c.check("draw_ban",key+"/hits",summary["win"]["count"],hits)
        c.check("draw_ban",key+"/net",summary["net"],hits-out["bans"][target+"/-"]["win"]["count"])
        c.check("draw_ban",key+"/probability",summary["direct"],(r["joker"]+(1-r["joker"])*pred[target])**4)

ORDER = ("open","shop","spins","ready","battle","refresh","close")


def ledger(row):
    """Convert cumulative calls to counts per section. Calls need not consume equal time."""
    values = row["calls"]
    stages = ["setup","actions","formation","combat","restock","door"]
    deltas = {name:values[b]-values[a] for name,a,b in zip(stages,ORDER,ORDER[1:]) if b in values}
    starts = [dict(ordinal=i, from_call=s["drawStart"], to_call=s["drawEnd"],
                   calls=s["drawEnd"]-s["drawStart"], admitted=s["ok"]) for i,s in enumerate(row["spins"],1)]
    return dict(first=values["open"],last=values.get("close",values["battle"]),sections=deltas,starts=starts)


def validate_ledger(c,key,run):
    previous = None
    for row in run["rows"]:
        at = f"{key}/{row['wave']}"
        log = ledger(row)
        axes = row["calls"]
        if previous is not None:
            c.check("run_calls",at+"/carry",log["first"],previous)
        c.check("run_calls",at+"/coverage",sorted(axes),sorted(ORDER if "after" in row else ORDER[:-2]))
        c.check("run_calls",at+"/counts",min(log["sections"].values())>=0,True)
        c.check("run_calls",at+"/total",sum(log["sections"].values()),log["last"]-log["first"])
        x = axes["shop"]
        for k,d in enumerate(log["starts"]):
            c.check("run_calls",at+f"/{k}",x<=d["from_call"]<=d["to_call"]<=axes["spins"],True)
            if d["admitted"]:
                c.check("run_calls",at+f"/{k}/generated",d["calls"]>0,True)
            x = d["to_call"]
        previous = log["last"]
    c.check("run_calls",key+"/total",previous,run["randomCalls"])
