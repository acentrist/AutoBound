"""Compare scarce inputs on equal level, owners, layout and seed labels."""
from __future__ import annotations

from collections import Counter
from itertools import product

from autobound.mechanics.combat import formations

GEAR = ("none","02","06","14","44","0206","020614313744","013234384453")
FRONT = ("cheap","plain","major","revive","anchor","support")
SHARES = ("000","100","111","500","050","005","221","212","122","311","131","113","555")
SEEDS = (367,389,431,463,487,521)


def design(name):
    spec = dict(owners=["W09","A09","M09"], layout="line", gear=[])
    if name.startswith("share") and name[5:] in SHARES:
        shares = [int(x) for x in name[5:]]
        base = ["poison","lifesteal","block","relentless"]
        return dict(spec, shares=shares, sets=[base+(["majesty"] if n else []) for n in shares])
    front, gear = name.split("-")
    if front not in FRONT or gear not in GEAR:
        raise ValueError("Unknown trio")
    if gear != "none":
        spec["gear"] = [gear[i:i+2] for i in range(0,len(gear),2)]
    basic = ["poison","volley","relentless","lifesteal","block"]
    a = "majesty" if front in ("major","anchor","support") else "brace"
    b = "revival" if front in ("revive","anchor","support") else "lifesteal"
    warrior = [a,"poison","chill","block",b] if front!="cheap" else basic
    back = ["poison","chill","volley","relentless","revival"] if front=="support" else basic
    return dict(spec, sets=[warrior, back, back])


def schedule(seeds=SEEDS):
    for name, gear, w in product(FRONT, GEAR, (100,150)):
        yield f"{name}-{gear}/{w}/100", list(seeds)
    for share,w in product(SHARES, (65,80,100,150)):
        yield f"share{share}/{w}/100", list(seeds)


def compare(rows, baseline):
    events = []
    prior = {x["seed"]:x for x in baseline}
    for r in rows:
        ref = prior[r["seed"]]
        events.append(dict(seed=r["seed"], equal=formations.signature(r)==formations.signature(ref),
                           choices=[a["chosen"] for a in r["allies"]]==[a["chosen"] for a in ref["allies"]],
                           delta=int(formations.result(r)=="victory")-int(formations.result(ref)=="victory"),
                           base_delta=r["final"]-ref["final"]))
    values = Counter(e["delta"] for e in events)
    return dict(positive=values[1], negative=values[-1], tied=values[0],
                equal_spawns=sum(e["equal"] for e in events),
                equal_choices=sum(e["choices"] for e in events), matches=events)


def comparison_keys(name):
    """No substitution between actor levels. Hold the other inputs constant."""
    if name.startswith("share"):
        yield "four slots", "share000"
        if sum(map(int,name[5:])) == 5:
            yield "five on W", "share500"
    else:
        front, gear = name.split("-")
        yield "remove gear", front+"-none"
        yield "common signatures", "cheap-"+gear
        if front in {"major","anchor"}:
            yield "without Majesty", ("plain" if front=="major" else "revive")+"-"+gear
        if front in {"revive","anchor"}:
            yield "without Revival", ("plain" if front=="revive" else "major")+"-"+gear
        if front=="support":
            yield "common back line", "anchor-"+gear


def panel(data):
    return dict(formations=data["trios"], item_levels=data["item_levels"], waves=data["waves"],
                imprint_paths=data["imprint_paths"])


def normalize(data):
    view = panel(data)
    formations.normalize(view)
    trios = data["trios"]
    cases = trios["cases"]
    costs = data["trio_costs"] = view["formation_costs"]
    rates = data["trio_rates"] = view["formation_rates"]
    pairs = data["trio_pairs"] = {}
    for key,r in rates.items():
        name = r["team"]
        cost = costs[name]
        r.update(copies=cost["donor_count"], essence=cost["essence"],
                 **{g:cost["grades"].get(g,0) for g in ("rare","legendary","prism")})
        for action, base in comparison_keys(name):
            if name==base:
                continue
            peer = f'{base}/{r["wave"]}/100'
            paired = compare(cases[key], cases[peer])
            pairs[key+"/"+action] = dict(case=key, control=peer, action=action, **paired)
    data["trio_interactions"] = factorial(cases)


def factorial(cases):
    """Contrast Majesty for Brace and Revival for Lifesteal on the Warrior."""
    result = {}
    for gear,w in product(GEAR,(100,150)):
        keys = [f"{name}-{gear}/{w}/100" for name in ("plain","major","revive","anchor")]
        stats = []
        for rows in zip(*(cases[k] for k in keys), strict=True):
            if len({r["seed"] for r in rows})!=1:
                raise ValueError(f"Different trio labels for {gear}/{w}")
            wins = [int(formations.result(r)=="victory") for r in rows]
            b,m,v,t = wins
            stats.append(dict(seed=rows[0]["seed"], same=len({formations.signature(r) for r in rows})==1,
                              wins=wins, difference=t-v-m+b))
        result[f"{gear}/{w}"] = dict(cases=keys, labels=stats, equal=sum(r["same"] for r in stats),
                                      delta=sum(r["difference"] for r in stats), n=len(stats))
    return result


def validate(c, data, catalog, seeds=SEEDS):
    rates, costs = data["trio_rates"], data["trio_costs"]
    trials = data["trios"]
    groups = dict(schedule(seeds))
    view = panel(data)
    view.update(formation_costs=costs, formation_rates=rates, formation_pairs={})
    formations.validate(c, view, catalog, groups)
    for name, spec in trials["teams"].items():
        c.check("trio", name+"/design", spec, design(name))
        cost = costs[name]
        if "shares" in spec:
            c.check("trio", name+"/majestic", cost["grades"].get("prism",0), sum(spec["shares"]))
            c.check("trio", name+"/others", cost["donor_count"]-cost["grades"].get("prism",0), 60)
        else:
            front = name.partition("-")[0]
            n = 5 if front in ("major","anchor","support") else 0
            c.check("trio", name+"/rare_input", cost["grades"].get("prism",0), n)
    for key, p in data["trio_pairs"].items():
        a, b = rates[p["case"]], rates[p["control"]]
        n = a["wins"]["trials"]
        c.check("trio_pair", key+"/tally", p["positive"]+p["negative"]+p["tied"], n)
        c.check("trio_pair", key+"/net", p["positive"]-p["negative"],
                a["wins"]["count"]-b["wins"]["count"])
        c.check("trio_pair", key+"/labels", [r["seed"] for r in p["matches"]], list(seeds))
        c.check("trio_pair", key+"/choices", p["equal_choices"], n)
        if p["action"] == "five on W":
            c.check("trio_pair", key+"/copies", [a["prism"],b["prism"]], [5,5])
    for key, p in data["trio_interactions"].items():
        b,m,v,t = (rates[k]["wins"]["count"] for k in p["cases"])
        c.check("trio_interaction", key+"/net", p["delta"], t-v-m+b)
        c.check("trio_interaction", key+"/n", p["n"], len(seeds))
