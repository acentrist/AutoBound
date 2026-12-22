"""Repeated inputs, rarity quantiles and the first observed divergence in detached W1 sequences."""
from __future__ import annotations

from collections import Counter
from itertools import zip_longest
from math import floor

from autobound.mechanics.roster import traits
from autobound.mechanics.slots import draws

LABELS = (137,563,947,1459)
MODES = ("a","b","c","d","shift","e","f")
PAIRS = dict(shared=("a","b"),separate=("c","d"),shifted=("c","shift"),canonical=("e","f"))
METHODS = dict(shared="One private stream supplies the two public draw functions.",
               separate="A second, independent private stream supplies both trait selectors.",
               shifted="Advance the separate trait stream by one sample before the first call.",
               canonical="Use the separate stream with common, rare and legend intervals in that order.")
LIMITS = ("Reference policy, fully supplied research, up to ten waves. A step-one exclusion call can belong "
          "to a mercenary offer. Equal initial streams need not reproduce a whole combat or run.")


def pick(values,weights,u):
    if not 0<=u<1 or len(values)!=len(weights) or not values:
        raise ValueError("Invalid sample or weights")
    mass = u*sum(weights)
    for item,w in zip(values,weights,strict=True):
        if mass<w:
            return item
        mass -= w
    raise ValueError("No positive mass")


def intervals(paths):
    result = {}
    for rank in (1,2,3):
        seq = paths[f"tier/{rank}"]
        bands = []
        for i,(kind,card,n) in enumerate(seq):
            if not bands or kind!=bands[-1]["tier"]:
                bands.append(dict(tier=kind,start=i,end=i+1,midpoint_id=card))
            else:
                bands[-1]["end"] = i+1
        result[str(rank)] = bands
    return result


def key_fields(x):
    return (x["id"],x.get("value")) if x else None


def change(left,right):
    """Compare results first. Calibrated interval representatives may vary between launches."""
    first = None
    for i,(a,b) in enumerate(zip_longest(left["options"],right["options"]),1):
        if key_fields(a)!=key_fields(b):
            first = dict(index=i,wave=(a or b)["wave"],results=[list(key_fields(q)) if q else None for q in (a,b)],
                         same_pool=bool(a and b and a["pool"]==b["pool"]),
                         same_inputs=bool(a and b and a["values"]==b["values"]),
                         rarity=[q and q["tier"] for q in (a,b)])
            if first["same_inputs"]:
                first["uniforms"] = [row[0] for row in a["values"]]
            break
    drift = None
    for i,(a,b) in enumerate(zip_longest(left["rows"],right["rows"]),1):
        if a==b:
            continue
        a,b = a or {},b or {}
        drift = dict(wave=i,fields=sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k)),
                     counters=[k for k in draws.ORDER if a.get("calls",{}).get(k)!=b.get("calls",{}).get(k)])
        break
    return dict(identical=left==right,same_rows=drift is None,same_traits=first is None,
                first_option=first,first_row=drift,public_calls=[left["count"],right["count"]])


def compare(a,b):
    order = [intervals(p) for p in (a,b)]
    pairs = {k:change(a[k],b[k]) for k in sorted(a.keys() & b.keys()) if not k.startswith("tier/")}
    return dict(bands=order,changed=order[0]!=order[1],pairs=pairs,
                agreements={name:sum(t[name] for t in pairs.values()) for name in ("identical","same_rows","same_traits")})


def normalize(data):
    p = data["random_path"]
    tests = {mode:{str(label):change(p[f"{label}/{a}"],p[f"{label}/{b}"]) for label in LABELS}
             for mode,(a,b) in PAIRS.items()}
    data["stream_tests"] = dict(conditions=LIMITS,design=METHODS,bands=intervals(p),panels=tests,
                    agreements={mode:{k:sum(t[k] for t in panel.values()) for k in ("same_traits","same_rows")}
                                for mode,panel in tests.items()})


def tier_for(cards,pool,rank,order,u):
    mass = dict(zip(traits.TIERS,traits.WEIGHTS[rank],strict=True))
    available = {cards[k]["rarity"] for k in pool}
    return pick(order,[mass[k] if k in available else 0 for k in order],u)


def validate_option(c,key,t,cards,bands,private,ordered,limit):
    rank = t["step"]
    name = "stream_option"
    shown = [q["tier"] for q in bands[str(rank)]]
    order = traits.TIERS if ordered else shown
    c.check(name,key+"/inputs",len(t["values"]),3)
    v,sub,last = [item[0] for item in t["values"]]
    pool = t["pool"]
    c.check(name,key+"/size",len(set(pool)),len(pool))
    tier = tier_for(cards,pool,rank,order,v)
    choices = [k for k in pool if cards[k]["rarity"]==tier]
    item = choices[floor(sub*len(choices))]
    variants = cards[item]["variants"]
    variant = pick(variants,[x["chance"] for x in variants],last)
    c.fields(name,key,t,dict(step=t.get("rank",1),source="nil",tier=tier,selected=item,id=item,
             after=t["at"]+(0 if private else 3),value=variant.get("value"),
             request=tier if ordered else None))
    if ordered:
        c.check(name,key+"/remap",tier_for(cards,pool,rank,shown,t["remapped"]),tier)
    c.check(name,key+"/clock",0<=t["at"]<=t["after"]<=limit,True)


def validate(c,data,catalog):
    p = data["random_path"]
    cards = catalog["traits"]
    name = "random_path"
    bands = data["stream_tests"]["bands"]
    expected = {f"{n}/{m}" for n in LABELS for m in MODES} | {f"tier/{i}" for i in range(1,4)}
    c.check(name,"keys",sorted(p),sorted(expected))
    for step in (1,2,3):
        seq = p[f"tier/{step}"]
        c.check(name,f"{step}/order",len(bands[str(step)]),3)
        c.check(name,f"{step}/mass",dict(Counter(x[0] for x in seq)),dict(zip(traits.TIERS,traits.WEIGHTS[step],strict=True)))
        for j,(tier,item,count) in enumerate(seq):
            c.check(name,f"{step}/{j}",[cards[item]["rarity"],count],[tier,2])
    for label in LABELS:
        for mode in MODES:
            key = f"{label}/{mode}"
            t = p[key]
            private,ordered = mode not in ("a","b"),mode in ("e","f")
            c.fields(name,key,t,dict(label=label,offset=mode=="shift",private=private,ordered=ordered))
            rows = t["rows"]
            c.check(name,key+"/waves",1<=len(rows)<=10,True)
            last = 0
            for i,row in enumerate(rows,1):
                at = key+f"/{i}"
                c.check(name,at+"/id",row["wave"],i)
                counts = [row["calls"][k] for k in draws.ORDER if k in row["calls"]]
                c.check(name,at+"/calls",counts==sorted(counts) and last<=counts[0]<=counts[-1]<=t["count"],True)
                last = counts[-1]
                for j,(initial,prepared,start,end) in enumerate(row["boards"]):
                    c.check(name,at+f"/{j}/budget",counts[1]<=start<=end<=counts[2],True)
                    c.check(name,at+f"/{j}/boards",all(x is False or len(x)==9 for x in (initial,prepared)),True)
            c.check(name,key+"/options",bool(t["options"]),True)
            for j,d in enumerate(t["options"]):
                validate_option(c,key+f"/{j}",d,cards,bands,private,ordered,t["count"])
            if mode in ("c","d","e","f"):
                initial = p[f"{label}/c"]["options"][0]
                c.check(name,key+"/start",t["options"][0]["values"],initial["values"])
            if mode=="shift":
                initial = p[f"{label}/c"]["options"][0]
                c.check(name,key+"/advance",t["options"][0]["values"][:2],initial["values"][1:])
