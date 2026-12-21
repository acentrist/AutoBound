"""Stage 1 field items. Use the measured two-dimensional coordinates in combat space."""
from __future__ import annotations

from math import floor

from autobound.mechanics.combat import formations

ITEMS = {"11": "healPerSecond", "24": "atkRatio", "40": "cooldownCut"}
SPOTS = {"11": dict(x=399, y=229, rx=30, ry=12), "40": dict(x=279, y=229, rx=28, ry=28*.4),
         "24": dict(x=240, top=196, bottom=280, footY=251)}
HEALTH = (25,48,100,200,267,333,500,1000)


def level_param(item, field, level):
    if level == item["maxLevel"]+1:
        return item["gearLevel"][field]
    if not 1 <= level <= item["maxLevel"]:
        raise ValueError("Invalid item level")
    base = item[field]
    return base[level-1] if isinstance(base, list) else base


def contains(item, x, y):
    """Foot projection for the sampled rank-two actors at the configured scale."""
    s = SPOTS[item]
    return ((x-s["x"])/s["rx"])**2+((y+32-s["y"])/s["ry"])**2<=1


def cross_sections(item):
    s = SPOTS[item]
    result = []
    for dx in range(-50,51):
        valid = [dy for dy in range(-100,61) if contains(item, s["x"]+dx, s["y"]+dy)]
        if valid:
            result.append([dx,min(valid),max(valid)])
    return result


def pulses(frames, step, interval, ready, elapsed=0.):
    """Rearm relative to the observed contact time."""
    for tick in range(1, frames+1):
        elapsed += step
        if elapsed >= ready:
            yield tick
            ready = elapsed+interval


def verify_area(c,key,test,value,params,bands):
    item = test["id"]
    pos = SPOTS[item]
    x,y = pos["x"],pos["y"]-32
    c.fields("footprint",key,test,dict(spot=pos,bands=bands,center=[x,y]))
    c.check("footprint",key+"/points",len(test["cases"]),4)
    for i,(q,off) in enumerate(zip(test["cases"],(0,pos["rx"],pos["rx"]+1,0))):
        at = key+f"/{i}"
        inside = contains(item,x+off,y)
        c.fields("footprint",at,q,dict(off=off,inside=inside))
        if item == "11":
            amounts = [[hp,max(1,floor(hp*value+.5)) if inside else 0] for hp in HEALTH]
            c.check("spring",at+"/hp",q["results"],amounts)
        else:
            active = inside and test["symbol"]=="M"
            inc = (1/(1-value)-1)*.1 if active else 0
            c.fields("circle",at,q,dict(inZone=active,active=True if active else None,
                     damage=100*(1+params["damageTakenBonus"]*active),timer=.2+inc))
    if item == "11":
        actual = [[tick,floor(1000*value+.5)] for tick in (64,127,190,253)]
        c.fields("spring",key,test,dict(reset=0,pulses=actual))


def verify_line(c,key,test,value):
    attack = test["unit"]["dmg"]
    c.fields("totem",key,test,dict(spot=SPOTS["24"],atk=attack))
    c.check("totem",key+"/cases",len(test["ranges"]),73*3)
    c.check("totem",key+"/design",[(w,d) for w,d,_ in test["ranges"]],
            [(w,d) for w in (2,21,38) for d in range(-48,25)])
    for width,d,hit in test["ranges"]:
        c.check("totem",key+f"/{width}/{d}",hit,-width-1<=d<=1)
    ticks = list(pulses(600, 1/60, 2, 0, sum([.95/60]*60)))
    c.check("totem",key+"/contacts",[v["tick"] for v in test["touches"]],ticks)
    for v in test["touches"]:
        c.fields("totem",key+f"/{v['tick']}",v,dict(p1="e", p2=floor(attack*value+.5)))


def validate_zones(c,cases,catalog,symbols="MAWHSD"):
    n = 0
    for item,field in ITEMS.items():
        params = catalog["items_stage1"][item]
        bands = cross_sections(item) if item!="24" else None
        for level in range(1,params["maxLevel"]+2):
            value = level_param(params,field,level)
            for sym in symbols:
                n += 1
                key = f"{item}/{level}/{sym}"
                test = cases[key]
                c.fields("zone",key,test,dict(id=item, level=level, symbol=sym, seed=937,
                                             geometry=dict(bounds=formations.BOUNDS,rect=formations.RECT)))
                c.check("zone",key+"/sym",test["unit"]["sym"],sym)
                if item=="24":
                    verify_line(c,key,test,value)
                else:
                    verify_area(c,key,test,value,params,bands)
    c.check("zone","size",len(cases),n)

GEAR = ("none","11","40","1140","24","112440")
LAYOUTS = ("line","zones")
WAVES = (100,150)
SEEDS = (367,389,431,463,487,521)


def grid():
    from itertools import product
    for layout,gear,wave in product(LAYOUTS,GEAR,WAVES):
        yield f"{layout}-{gear}/{wave}/100",layout,gear,wave


def panel(data):
    return dict(formations=data["placements"], item_levels=data["item_levels"], waves=data["waves"],
                imprint_paths=data["imprint_paths"])


def reachable(t):
    return formations.clamp([t["x"],t["y"]-32])


def inside(t,x,y):
    return ((x-t["x"])/t["rx"])**2+((y+32-t["y"])/t["ry"])**2<=1


def summarize(rows):
    from collections import Counter
    results = {}
    for order,tries in rows.items():
        d = results[order] = dict(n=len(tries),calls=dict(sorted(Counter(str(t["randomCalls"]) for t in tries).items())),
                                  spots={})
        for item in ("11","40"):
            if item not in order:
                continue
            values = [t[item] for t in tries]
            d["spots"][item] = dict(unique=len({(v["x"],v["y"]) for v in values}),
                    x=[min(v["x"] for v in values),max(v["x"] for v in values)],
                    y=[min(v["y"] for v in values),max(v["y"] for v in values)],
                    reachable=sum(inside(v,*reachable(v)) for v in values),
                    matched=sum(v==ref[item] for v,ref in zip(values,rows[item],strict=True)))
    return results


def validate_rolls(c,rows,stats):
    c.check("zone_roll","orders",sorted(rows),["11","1140","40","4011"])
    for order,tries in rows.items():
        c.check("zone_roll",order+"/n",len(tries),1024)
        for i,t in enumerate(tries):
            at = order+f"/{i+1}"
            c.fields("zone_roll",at,t,dict(seed=i+1,gear=order))
            c.check("zone_roll",at+"/calls",t["randomCalls"]>=len(order) and t["randomCalls"]%2==0,True)
            for k in ("11","40"):
                if k not in order:
                    continue
                v = t[k]
                c.fields("zone_roll",at+"/"+k,v,dict(rx=SPOTS[k]["rx"],ry=SPOTS[k]["ry"],
                       repeatX=v["x"],repeatY=v["y"],clamp=reachable(v)))
                c.check("zone_roll",at+"/map"+k,207<=v["y"]<=263 and v["y"]%2==1 and v["x"]%2==1 and
                        (385<=v["x"]<=431 if k=="11" else 249<=v["x"]<=393),True)
            if len(order)==4:
                x,y = t["11"],t["40"]
                c.check("zone_roll",at+"/first",t[order[:2]],rows[order[:2]][i][order[:2]])
                c.check("zone_roll",at+"/separate",(x["x"]-y["x"])**2+((x["y"]-y["y"])/.4)**2>=58**2,True)
        c.check("zone_roll",order+"/distribution",sum(stats[order]["calls"].values()),1024)


def normalize(data):
    data["zone_stats"] = summarize(data["zone_rolls"])
    from autobound.mechanics.combat import trios
    setup = panel(data)
    formations.normalize(setup)
    rates = data["placement_rates"] = setup["formation_rates"]
    cases = setup["formations"]["cases"]
    costs = data["placement_costs"] = setup["formation_costs"]
    for key,layout,gear,wave in grid():
        sample = rates[key]
        observations = cases[key]
        sample.update(layout=layout, gear=gear, essence=costs[sample["team"]]["essence"])
        sample["contacts"] = {k:sum(r["zones"][k] for r in observations) for k in observations[0]["zones"]}
        peers = {}
        if layout=="zones":
            peers["layout"] = f"line-{gear}/{wave}/100"
        if gear!="none":
            peers["gear"] = f"{layout}-none/{wave}/100"
        sample["peers"] = {action:dict(baseline=name,**trios.compare(observations,cases[name]))
                           for action,name in peers.items()}


def validate(c,data,catalog,seeds=SEEDS):
    from autobound.mechanics.combat import trios
    validate_zones(c,data["zones"],catalog)
    validate_rolls(c,data["zone_rolls"],data["zone_stats"])
    p = panel(data)
    p.update(formation_costs=data["placement_costs"],formation_rates=data["placement_rates"],formation_pairs={})
    formations.validate(c,p,catalog,{key:list(seeds) for key,*_ in grid()})
    cases = p["formations"]["cases"]
    for key,layout,gear,wave in grid():
        rate = data["placement_rates"][key]
        own = p["formations"]["teams"][rate["team"]]
        other = trios.design("anchor-none")
        other.update(layout=layout,gear=[] if gear=="none" else [gear[i:i+2] for i in range(0,len(gear),2)])
        c.check("placement",key+"/spec",own,other)
        for i in range(3):
            pos = formations.place(layout,i)
            c.check("placement",key+f"/{i}/legal",formations.clamp(pos),pos)
            for item,j in (("11",0),("40",2)):
                c.check("placement",key+f"/{i}/start/"+item,contains(item,*pos),layout=="zones" and i==j)
        for trial in cases[key]:
            at = key+f"/{trial['seed']}"
            locations = trial["spots"]
            c.check("placement",at+"/zones",sorted(locations),sorted(set(own["gear"]) & {"11","40"}))
            for item,spot in locations.items():
                m = spot["actual"]
                i = 0 if item=="11" else 2
                x,y = formations.place(layout,i,locations)
                unit = spot["actor"]
                c.fields("placement",at+"/"+item,spot,dict(actual=spot["before"],desired=reachable(m),
                         inside=inside(m,unit["x"],unit["y"])))
                c.check("placement",at+"/unit"+item,unit["sym"],"W" if i==0 else "M")
                c.check("placement",at+"/motion"+item,(unit["x"]-x)**2+(unit["y"]-y)**2<=1,True)
                c.check("placement",at+"/"+item+"/start",formations.clamp([x,y]),[x,y])
            t = trial["zones"]
            for item, fields in (("11",("spring","inside","heals","restored")),("40",("circle","advanced")),
                                 ("24",("requests","amount"))):
                for f in fields:
                    c.check("placement",at+"/"+f,t[f]>=0 if item in own["gear"] else t[f]==0,True)
            c.check("placement",at+"/cap",t["heals"]<=t["inside"]<=t["spring"]*trial["peak"],True)
            c.check("placement",at+"/gain",t["heals"]>0,t["restored"]>0)
            c.check("placement",at+"/observed",t["circle"]<=trial["ticks"],True)
            c.check("placement",at+"/totem",t["requests"]>0,t["amount"]>0)
            if layout=="zones" and "40" in own["gear"]:
                c.check("placement",at+"/exposed",t["circle"]>0,True)
        for action,peer in rate["peers"].items():
            diff = rate["wins"]["count"]-data["placement_rates"][peer["baseline"]]["wins"]["count"]
            c.check("placement",key+"/"+action+"/changes",peer["positive"]-peer["negative"],diff)
            c.check("placement",key+"/"+action+"/options",peer["equal_choices"],len(seeds))
