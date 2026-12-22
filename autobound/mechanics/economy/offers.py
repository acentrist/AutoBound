"""Stage 1 deal probabilities after ownership, rate-ups and selection order.

A deal is a three-card draw without replacement. The model uses the measured
rarity thresholds and uniform residual draws. It has no access to player data.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
from itertools import accumulate, product
from math import floor, sqrt

from autobound.mechanics import rules

TIERS = "CURL"
WEIGHTS = (
    (800, 180, 20, 0), (740, 210, 45, 5), (680, 240, 70, 10), (600, 280, 100, 20),
    (520, 310, 140, 30), (440, 330, 190, 40), (360, 340, 240, 60), (300, 350, 280, 70),
)
WAITS = (5, 10, 10, 15, 15, 15, 20, 20, 25)


def wait(order, early=False):
    if order < 1:
        raise ValueError("The first choice is 1")
    return WAITS[min(order, len(WAITS))-1] - int(order == 1 and early)


def band(order, *, guaranteed=False, locked=False):
    if order < 1:
        raise ValueError("The first choice is 1")
    c, u, r, l = WEIGHTS[min(order, len(WEIGHTS))-1]
    return (0 if guaranteed else c, u, r+l if locked else r, 0 if locked else l)


def core_pool(cores, echo, held=(), mercenary=False, locked=()):
    """Echo maps IDs to the single-owner tests for one machine."""
    held = set(held)
    if len(held) > 8 or held - echo.keys():
        raise ValueError("The held set must fit the selected machine and eight slots")
    if set(locked) - cores.keys() or held.intersection(locked):
        raise ValueError("Unknown or already held ID in the locked set")
    eligible = set(echo) - held - set(locked)
    if not mercenary:
        eligible.discard("10")
    if not any(echo[k]["offer"] for k in held):
        eligible.discard("32")
    return {k: cores[k]["rarity"] for k in sorted(eligible)}


def pool_size(pool):
    return tuple(sum(x == t for x in pool.values()) for t in TIERS)


def _routes(weights, sizes, shop, locked):
    """Resolve an empty rarity before drawing an ID. One L per core offer."""
    available = [i for i,n in enumerate(sizes) if n and not (i==3 and locked)]
    if not available:
        return
    if not shop and not weights[0] and available[-1] > 0:
        available = [i for i in available if i]
    for tier, w in enumerate(weights):
        if not w:
            continue
        dest = tier
        if tier not in available:
            if shop:
                dest = available[0]
            else:
                dest = max((i for i in available if i < tier), default=available[0])
        yield dest, w / sum(weights)


@lru_cache(maxsize=32768)
def _draw(groups, weights, first, shop, locked=False, slots=3):
    """Counts per rarity split into ordinary, wanted, boosted and both."""
    sizes = tuple(sum(g) for g in groups)
    if not slots or not any(sizes):
        return (1., 0., 0., 0.)
    result = [0., 0., 0., 0.]
    for i, tier_probability in _routes(first, sizes, shop, locked):
        group = groups[i]
        direct = .30 * (group[2] + group[3])
        for group_id, count in enumerate(group):
            if not count:
                continue
            p = tier_probability * count * ((.30 if group_id >= 2 else 0) + (1-direct)/sizes[i])
            remainder = group[:group_id] + (count-1,) + group[group_id+1:]
            state = groups[:i] + (remainder,) + groups[i+1:]
            follow = _draw(state, weights, weights, shop, locked or (not shop and i == 3), slots-1)
            for hits in range(slots):
                result[hits + (group_id & 1)] += p*follow[hits]
    result[0] = min(1., max(0., 1.-sum(result[1:])))
    return tuple(result)


def distribution(pool, wanted, weights, *, boosted=(), first=None, shop=False):
    """Probability of 0, 1, 2 or 3 desired cards. Held or absent targets give zero."""
    wanted, boosted = set(wanted), set(boosted)
    if len(boosted) > 2 or (shop and boosted):
        raise ValueError("Rate-ups are limited to two cores")
    rows = [[0]*4 for _ in TIERS]
    for k, t in pool.items():
        rows[TIERS.index(t)][(k in wanted) + 2*(k in boosted)] += 1
    return _draw(tuple(map(tuple, rows)), tuple(weights), tuple(first or weights), shop)


def core_odds(cores, echo, wanted, order, *, held=(), boosted=(), guarantees=0, mercenary=False, locked=()):
    if set(wanted) - cores.keys() or set(boosted) - echo.keys() or not 0 <= guarantees <= 2:
        raise ValueError("Check core IDs, rate-up eligibility and first-offer upgrades")
    if set(boosted).intersection({"10", "32"}) or set(boosted).intersection(locked):
        raise ValueError("A rate-up must be eligible for the pre-run selection")
    pool = core_pool(cores, echo, held, mercenary, locked)
    return distribution(pool, wanted, band(order), boosted=boosted,
                        first=band(order, guaranteed=order <= guarantees))


def shop_odds(items, wanted, wave, capped=()):
    if wave < 1 or wave > 1000 or (set(wanted) | set(capped)) - items.keys():
        raise ValueError("Use a tested wave and Stage 1 item IDs")
    pool = {k: v["rarity"] for k, v in items.items() if k not in capped}
    weights = rules.shop_weights(wave)
    return distribution(pool, wanted, tuple(weights[k] for k in TIERS), shop=True)


def reroll_step(shop, cash, price, free):
    """Free shop refresh preserves the paid price. Free core reroll advances it."""
    if min(cash, price, free) < 0:
        raise ValueError("Negative reroll inputs")
    ask = 0 if free else price
    ok = cash >= ask
    return dict(success=ok, charge=ask if ok else 0, balance=cash-ask*ok,
                price=price+int(ok and not (shop and free)), free=free-int(ok and free > 0))


def reroll_plan(shop, cash, free=0, price=1, attempts=8):
    if not 0 <= attempts <= 8 or not 0 <= free <= (1 if shop else 2):
        raise ValueError("Use up to eight attempts, two free core rerolls or one free shop refresh")
    result = []
    for _ in range(attempts):
        row = reroll_step(shop, cash, price, free)
        result.append(row)
        cash, price, free = row["balance"], row["price"], row["free"]
    return result


def describe(dist, cash, free=0, price=1, shop=False):
    plan = reroll_plan(shop, cash, free, price)
    n = sum(int(r["success"]) for r in plan)
    return dict(count_distribution=list(dist), one_offer=1-dist[0], expected=sum(j*x for j,x in enumerate(dist)),
                affordable_rerolls_through_eight=n, cost_if_used=sum(r["charge"] for r in plan),
                at_least_one_in_repeated_offers=1-dist[0]**(n+1),
                assumption="Independent fresh deals, fixed pool, no purchase, unchanged order, stop after eight rerolls.")


def summary(data, catalog):
    cores, items = catalog["cores"], catalog["items_stage1"]
    result = dict(cores={}, items={}, windows={})
    for order in range(1, 15):
        all_wait = sum(map(wait, range(1, order+1)))
        result["windows"][str(order)] = dict(spins=wait(order), cumulative=all_wait,
                    early=all_wait-1, per_thousand=dict(zip(TIERS,band(order))))
    for machine, echo in data["echo_targets"].items():
        by_id = result["cores"][machine] = {}
        for key in sorted(echo):
            row = by_id[key] = {}
            for order in range(1, 9):
                def rate(boost=False, guarantee=False):
                    if boost and key not in data["core_eligibility"][machine]["CURL"]["seen"]:
                        return None
                    dist = core_odds(cores, echo, [key], order, boosted=[key] if boost else (),
                                     guarantees=2 if guarantee else 0)
                    return 1-dist[0]
                row[str(order)] = dict(base=rate(), boosted=rate(True), upgraded=rate(False,True),
                                       both=rate(True,True))
    for key in items:
        result["items"][key] = {str(w): 1-shop_odds(items, [key], w)[0] for w in (1,5,11,15,21)}
    return result


def scans(weights):
    """Counts produced by the 1,000 fixed midpoint grid, including conditioning."""
    edges = [floor(1000*x/sum(weights)+.5) for x in accumulate(weights)]
    return {k: b-a for k, a, b in zip(TIERS, [0]+edges, edges) if b>a}


def check_deal(c, mode, key, ids, pool, first, legendary_cap=True):
    c.check(mode, key+"/distinct", len(set(ids)), min(3, len(pool)))
    c.check(mode, key+"/allowed", set(ids) <= pool.keys(), True)
    tiers = [pool[k] for k in ids]
    if legendary_cap:
        c.check(mode, key+"/max", tiers.count("L") <= 1, True)
    if first:
        c.check(mode, key+"/priority", tiers[0] != "C", True)


def validate_bands(c, data, catalog):
    cores = catalog["cores"]
    for machine, echo in data["echo_targets"].items():
        result = data["core_bands"][machine]
        base = core_pool(cores, echo)
        for mode in ("bands", "locked"):
            orders = [*range(11),15,21,41,100,1000]
            if mode == "locked":
                orders = orders[2:]
            c.check("bands", machine+mode+"/indices", sorted(map(int,result[mode])), orders)
            for j, row in result[mode].items():
                path = machine+"/"+mode+"/"+j
                expected = scans(band(max(int(j), 1), locked=mode=="locked"))
                sizes = Counter(base.values())
                edges, cursor = [], 1
                for k, n in expected.items():
                    edges.append(dict(i=cursor, tier=k))
                    cursor += n
                c.fields("bands", path, row, dict(positions=expected,
                         sizes={k:sizes[k] for k in expected}, steps=edges))
        for case, sample in result["pool"].items():
            pool = core_pool(cores, echo, sample["held"], sample.get("options",{}).get("MercContract",False))
            for tier, t in sample["tiers"].items():
                prefix = f"{machine}/{case}/{tier}"
                ids = {k for k,v in pool.items() if v == tier}
                boosted = ids.intersection(sample["boost"])
                n = len(ids)
                c.check("pool",prefix+"/size", t["n"],n)
                if boosted:
                    c.check("pool",prefix+"/residual",t["others"],dict.fromkeys(ids,10))
                    c.check("pool",prefix+"/direct",{k.split("/")[0]:v for k,v in t["first"].items()
                            if k.endswith("/2")},dict.fromkeys(boosted,3*n))
                    c.check("pool",prefix+"/remainder",sum(v for k,v in t["first"].items()
                            if k.endswith("/3")),n*(10-3*len(boosted)))
                else:
                    c.check("pool",prefix+"/uniform",t["first"],{k+"/2":10 for k in ids})
        for name, r in data["core_later"][machine].items():
            first = r["cards"][:-1]
            remain = set(r["boost"])-set(first)
            path = machine+"/"+name
            c.check("later",path+"/n",sum(r["draws"].values()),1000)
            c.check("later",path+"/position",len(r["cards"]),r["slot"])
            id_counts = Counter()
            for k, v in r["draws"].items():
                ident, rolls = k.split("/")
                id_counts[ident] += v
                c.check("later",path+"/"+k,ident not in first and ident not in r["held"],True)
            if name == "empty":
                c.check("later",path+"/fallback",{cores[k]["rarity"] for k in id_counts}=={"R"},True)
            elif name == "heldThree":
                c.check("later",path+"/echo",dict(id_counts),{"32":1000})
            elif remain:
                c.check("later",path+"/favorites",{k:id_counts[k] for k in remain},dict.fromkeys(remain,300))
            else:
                allowed = {k for k,t in base.items() if t=="C"}-set(first)
                c.check("later",path+"/spread",set(id_counts)==allowed and max(id_counts.values())-
                        min(id_counts.values()) <= 1,True)
        for code, row in data["core_guarantees"][machine].items():
            j, f = map(int, code.split("/"))
            for axis in (1,3,5,7,9):
                first = "U" if j<=f else "C"
                obs = row["ranges"][str(axis)]
                expected = Counter()
                for tier, n in scans(band(j, guaranteed=j<=f and axis==1)).items():
                    cells = [first,"C","C"]
                    if axis <= 5:
                        cells[axis//2] = tier
                    expected["".join(cells)+"/6"] += n
                c.check("guarantee",f"{machine}/{code}/{axis}",obs,dict(expected))
            for idx,s in enumerate(row["complete"]):
                label = f"{machine}/{code}/full/{idx}"
                check_deal(c,"guarantee",label,s["ids"],base,j<=f)
                c.check("guarantee",label+"/tiers",s["r"],[base[k] for k in s["ids"]])


def validate_windows(c, data, catalog):
    echo = data["echo_targets"]["nudge"]
    c.check("windows","counts",sorted(map(int,data["core_windows"])),list(range(14)))
    for prior, samples in data["core_windows"].items():
        c.check("windows",prior+"/tests",len(samples),4)
        for j, row in enumerate(samples):
            cfg, order = row["config"], int(prior)+1
            path = f"{prior}/{j}"
            free, cost = cfg["free"]>0, cfg["cost"]
            wait_time = wait(order, cfg["early"])
            merc = cfg["merc"]>0
            pool = core_pool(catalog["cores"], echo, cfg.get("held",()), merc)
            c.fields("windows", path, row, dict(count=order-1, changed=order-1, next=wait_time,
                     args=dict(n=3,index=order,guarantee=cfg["guarantee"],options=dict(MercContract=merc)),
                     cache=dict(order=order,waveId=cfg["wave"]-1)))
            c.fields("windows",path+"/price",row["modal"],dict(active=True,fromCountdown=False,
                     _usesUpgradeFreeReroll=free, _paidRerollCost=cost, rerollCost=0 if free else cost))
            c.fields("windows",path+"/skip",row["after"],dict(spinCountdown=wait_time,
                     countdownModalPending=False,countdownModalTriggered=False))
            check_deal(c,"windows",path,row["order"],pool,order<=cfg["guarantee"])
    c.check("reroll","samples",len(data["reroll_prices"]),42)
    for j, r in enumerate(data["reroll_prices"]):
        cfg = r["config"]
        shop = cfg["shop"]
        cash = cfg["cash"]
        initial = int(cfg["pending"]) if shop else cfg["free"]
        steps = reroll_plan(shop,cash,initial)
        requests = []
        c.check("reroll",f"{j}/attempts",len(r["steps"]),8)
        for i,(x,t) in enumerate(zip(r["steps"],steps)):
            if t["success"]:
                requests.append(dict(n=3,j=cfg["wave"]-1,inv="table",d="nil",stage=1,mode=False) if shop else
                                dict(n=3,j=cfg["count"]+1,rare=cfg["guarantee"],allow={"MercContract":False}))
            price = 1 if shop else t["price"]
            free = 0 if shop else t["free"]
            c.fields("reroll",f"{j}/{i}",x,dict(balance=t["balance"],cost=price,
                     item=t["price"] if shop else 1, pending=bool(shop and t["free"]),rerolls=free,
                     r=dict(_paidRerollCost=price,rerollCost=0 if free else price,_usesUpgradeFreeReroll=bool(free))))
        c.check("reroll",f"{j}/requests",r["requests"],requests or {})


def validate_market(c,data,catalog):
    items = catalog["items_stage1"]
    expected = [(w,"".join(t for t,on in zip(TIERS,flags) if on))
                for w in (1,4,5,10,11,14,15,20,21,41,100,1000)
                for flags in product((False,True),repeat=4)]
    rows = data["shop_bands"]
    c.check("market","grid",sorted((r["wave"],r["sold"])for r in rows),sorted(expected))
    for r in rows:
        w, sold = r["wave"], r["sold"]
        pool = {k:v["rarity"] for k,v in items.items() if v["rarity"] not in sold}
        sizes = pool_size(pool)
        path = f"{w}/{sold}"
        raw = rules.shop_weights(w)
        freq = Counter()
        seen, changes, at = None, [], 1
        for tier in TIERS:
            if not raw[tier]:
                continue
            dest = tier if tier not in sold else next((x for x in TIERS if x not in sold), "none")
            if dest != seen:
                changes.append(dict(i=at,tier=dest))
                seen = dest
            freq[dest] += 10*raw[tier]
            at += 10*raw[tier]
        c.fields("market",path,r,dict(capped=len(items)-len(pool),frequency=dict(freq),changes=changes))
        for mode in ("high","low"):
            check_deal(c,"market",path+"/"+mode,r[mode],pool,False,False)
            calls = []
            for index,ident in enumerate(r[mode]):
                t = pool[ident]
                c.check("market",path+"/"+mode+str(index),t,changes[-1 if mode=="high" else 0]["tier"])
                calls.extend([0,sizes[TIERS.index(t)]-index])
            c.check("market",path+"/"+mode+"/calls",r["calls"][mode],calls or [0,0,0])


def validate(c, data, catalog):
    validate_bands(c, data, catalog)
    check_eligibility(c, data, catalog)
    validate_windows(c, data, catalog)
    validate_market(c, data, catalog)
    for machine, by_id in data["deal_odds"]["cores"].items():
        for j in range(1,9):
            for kind in ("base","upgraded"):
                total = sum(row[str(j)][kind] for row in by_id.values())
                c.check("odds",f"{machine}/{j}/{kind}",total,3.)
    for w in ("1","5","11","15","21"):
        total = sum(v[w] for v in data["deal_odds"]["items"].values())
        c.check("odds","shop/"+w,total,3.)


def _grid(weights, sizes, locked=False):
    result = Counter()
    for i, p in _routes(weights, sizes, False, locked):
        result[TIERS[i]] += round(1000*p)
    return dict(result or {"none":1000})


def check_eligibility(c, data, catalog):
    cores = catalog["cores"]
    for machine, echo in data["echo_targets"].items():
        rows = data["core_eligibility"][machine]
        c.check("eligibility", machine+"/cases", len(rows), 17)
        for case,r in rows.items():
            locked = {k for k,v in cores.items() if (v.get("unlock_node") if case=="base"
                                                     else v["rarity"] not in case)}
            pool = core_pool(cores,echo,locked=locked)
            size = pool_size(pool)
            path = machine+"/"+case
            c.fields("eligibility",path,r,dict(
                sizes=dict(Counter(pool.values())), dist=_grid(band(8),size),
                first=_grid(band(1,guaranteed=True),size),
                afterL=_grid(band(8),size,True) if size[3] else {}, unseen={}))
            c.check("eligibility",path+"/seen",sorted(r["seen"]),sorted(cores.keys()-locked-{"10","32"}))
        tests = data["core_counts"][machine]
        c.check("deal_samples", machine+"/cases", len(tests),10)
        for case,r in tests.items():
            path = machine+"/"+case
            n = r["trials"]
            dist = core_odds(cores, echo, r["wanted"],r["order"],held=r["held"],boosted=r["boost"],
                             guarantees=r["guarantee"])
            c.check("deal_samples",path+"/n",n,8000)
            c.check("deal_samples",path+"/deals",sum(r["counts"].values()),n)
            c.check("deal_samples",path+"/choices",sum(r["selected"].values()),3*n)
            c.check("deal_samples",path+"/targets",sum(int(k)*v for k,v in r["counts"].items()),
                    sum(r["selected"].get(k,0) for k in r["wanted"]))
            for j,p in enumerate(dist):
                observed = r["counts"].get(str(j),0)
                tolerance = 7*sqrt(n*p*(1-p))+4 if 0<p<1 else 0
                c.check("deal_samples",f"{path}/{j}",abs(observed-n*p)<=tolerance,True)
