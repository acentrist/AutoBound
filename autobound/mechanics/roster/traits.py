"""Conditional probabilities for the spawn trait and two promotion hands."""
from __future__ import annotations

import math
from collections import Counter
from functools import lru_cache
from itertools import product

TIERS = ("common", "rare", "legend")
WEIGHTS = {1: (70, 25, 5), 2: (60, 38, 2), 3: (40, 50, 10)}
REQUIRES = {"requiresActiveSkill": "active", "requiresAttackSkill": "attack",
            "requiresBasicAttack": "basic", "requiresRangedBasicAttack": "ranged",
            "requiresBountySource": "bounty"}


def pool(catalog, form, flags, heal, full, room=True):
    """Clean pool before hand exclusions. No tutorial or sandbox bypass."""
    source = "Spawn" if form["rank"] == 1 else "Promotion"
    allowed = []
    for k, card in sorted(catalog.items()):
        if card["source"] not in (source, "Both"):
            continue
        if not card.get("initiallyUnlocked", True) and not (full and card.get("unlock_node")):
            continue
        if "permittedGrades" in card and not card["permittedGrades"].get(form["grade"]):
            continue
        if any(card.get(key) and not flags[name] for key, name in REQUIRES.items()):
            continue
        if heal and card.get("notForHealers") or not room and card.get("requiresDeploymentRoom"):
            continue
        allowed.append(k)
    return allowed


@lru_cache(maxsize=None)
def rarity_steps(counts, rank, steps):
    """Marginal chance of each original ID by pick, grouped by rarity.

    Within a tier every still available ID is exchangeable. Average the chance
    of picking the tier over the remaining counts, then divide by its initial
    size. Previous picks cannot be selected twice in the same hand.
    """
    if steps < 1 or sum(counts) < steps:
        raise ValueError("More choices than candidates")
    weights = WEIGHTS[rank]
    total = sum(w for w, n in zip(weights, counts) if n)
    if not total:
        raise ValueError("No nonempty tiers")
    share = tuple(w/total if n else 0.0 for w, n in zip(weights, counts))
    first = tuple(p/n if n else 0.0 for p, n in zip(share, counts))
    if steps == 1:
        return (first,)
    rest = [[0.0]*len(counts) for _ in range(steps-1)]
    for chosen, chance in enumerate(share):
        if not chance:
            continue
        left = tuple(n-int(i == chosen) for i, n in enumerate(counts))
        for step, row in enumerate(rarity_steps(left, rank, steps-1)):
            for i, p in enumerate(row):
                if counts[i]:
                    rest[step][i] += chance * (left[i]/counts[i]) * p
    return (first, *(tuple(r) for r in rest))


def draw(tiers, ids, rank, skip=(), size=1):
    index = {k: tiers[k] for k in ids if k not in skip}
    counts = Counter(index.values())
    result = rarity_steps(tuple(counts[i] for i in range(3)), rank, size)
    return [{k: chance[tier] for k, tier in index.items()} for chance in result]


def add_weight(counter, values, weight=1):
    for key, p in values.items():
        counter[key] += weight*p


def between(tiers, spawn, options, branch):
    """Probability of a specific ordered pair before the final promotion."""
    if branch not in (1, 2):
        raise ValueError("Choose the first or second class branch")
    out = {}
    for a, pa in draw(tiers, spawn, 1)[0].items():
        first = draw(tiers, options[0], 2, {a})[0]
        if branch == 1:
            offered = first
        else:
            # The earlier alternative removes one trait from the second
            # class even though the player leaves that alternative behind.
            offered = Counter()
            for b, pb in first.items():
                second = draw(tiers, options[1], 2, {a, b})[0]
                add_weight(offered, second, pb)
        for b, pb in offered.items():
            out[(a, b)] = pa*pb
    return out


def chance_for_value(card, maximize):
    vs = card["variants"]
    return vs[-1]["chance"] / sum(x["chance"] for x in vs) if maximize else 1.0


def calculate(catalog, pools, branch, size, wanted=(), highest=False):
    """Fix a branch before either class roll. Choose the final option after seeing all cards."""
    tiers = {k: TIERS.index(x["rarity"]) for k, x in catalog.items()}
    goals = set(wanted)
    if len(goals) != len(wanted) or not goals <= catalog.keys() or len(goals) > 3:
        raise ValueError("Choose up to three distinct trait IDs from the catalog")
    pairs = between(tiers, pools[0], pools[1:3], branch)
    first, selected, picked, last, available = (Counter() for _ in range(5))
    success = initial = 0.0
    for (a, b), prior in pairs.items():
        first[a] += prior
        selected[b] += prior
        hand = draw(tiers, pools[3], 3, {a, b}, size)
        add_weight(picked, hand[0], prior)
        add_weight(last, hand[-1], prior)
        for pos in hand:
            add_weight(available, pos, prior)
        remaining = goals - {a, b}
        if not remaining:
            success += prior
            initial += prior
        elif len(remaining) == 1:
            key = next(iter(remaining))
            success += prior*sum(row.get(key, 0.0) for row in hand)
    all_ids = first + selected + available
    maxima = {k: chance_for_value(catalog[k], True)*p for k, p in all_ids.items()}
    result = dict(first=dict(first), selected=dict(selected), picked=dict(picked), lastOffered=dict(last),
                  available=dict(available), all=dict(all_ids), allMax=maxima)
    if goals:
        variant = math.prod(chance_for_value(catalog[k], highest) for k in sorted(goals))
        result["target"] = dict(ids=sorted(goals), require_last_variant=highest, variant_factor=variant,
                                before_final=initial*variant, can_finish=success*variant)
    return result


def owner_route(forms, owner):
    final = next((k for k, v in forms.items() if v.get("owner") == owner), None)
    if not final:
        raise ValueError("Use an owner ID such as W09")
    second = forms[final]["parent"]
    base = forms[second]["parent"]
    mids = forms[base]["promotions"]
    return [base, *mids, final], mids.index(second)+1


def owner_chance(catalog, forms, pools, owner, mode, room=True, wanted=(), highest=False):
    codes, branch = owner_route(forms, owner)
    size = 3 if mode == "full" else 1
    ids = [[k for k in pools[mode][code]["ids"] if room or not catalog[k].get("requiresDeploymentRoom")]
           for code in codes]
    odds = calculate(catalog, ids, branch, size, wanted, highest)
    return dict(owner=owner, profile=mode, room=room, forms=codes, branch=branch, hand=size, **odds)

def normalize(data, catalog):
    data["trait_pools"] = data["trait_deals"].pop("pools")
    data["trait_deals"] = data["trait_deals"]["paths"]
    odds = {}
    for form in data["forms"].values():
        if form.get("owner"):
            owner = form["owner"]
            odds[owner] = {mode: owner_chance(catalog["traits"], data["forms"], data["trait_pools"], owner, mode)
                           for mode in ("base", "full")}
    data["trait_chances"] = odds


def validate_gates(c, data, cards):
    weights = data["trait_weights"]
    c.check("trait_weights", "masks", len(weights), 21)
    for name, t in weights.items():
        count = Counter(cards[k]["rarity"] for k in t["ids"])
        dark = {k: v for k, v in zip(TIERS, WEIGHTS[t["rank"]]) if k in count}
        c.check("trait_weights", name+"/mask", sorted(dark), sorted(t["mask"].split()))
        expected = {k: round(v/sum(dark.values())*10000) for k, v in dark.items()}
        c.fields("trait_weights", name, t, dict(shares=expected, bins=10000, counts={"2": 120*len(dark)}))
        for key in dark:
            within = {k: 120//count[key] for k in t["ids"] if cards[k]["rarity"] == key}
            c.check("trait_weights", name+"/"+key, t["within"][key], within)
    tests = data["trait_controls"]
    c.check("trait_controls", "ids", sorted(tests["variants"]), sorted(cards))
    for k, v in tests["variants"].items():
        disabled = k == "14"
        c.fields("trait_controls", k, v, dict(bins=1000, missed=1000 if disabled else 0,
                 values=[0 if disabled else round(1000*item["chance"]) for item in cards[k]["variants"]]))
        source = cards[k]["source"]
        c.fields("trait_controls", k, tests["isolated"][k],
                 dict(spawn=k if source != "Promotion" and not disabled else False,
                      promotion=k if source != "Spawn" and not disabled else False))
    c.check("trait_controls", "capacity", len(tests["capacity"]), 40)
    for v in tests["capacity"]:
        allowed = v["bodies"] < 5+v["bonus"]
        c.fields("trait_controls", str(v["bonus"])+"/"+str(v["bodies"]), v,
                 dict(acquire=allowed, offered=allowed, pick=allowed, slots=v["bodies"]))
    all_ids = tests["requires"][0]
    for i, keys in enumerate((["22"], ["25", "27", "28"], ["30"], ["29"], ["31"]), 1):
        c.check("trait_controls", "flag/"+str(i), tests["requires"][i], [k for k in all_ids if k not in keys])
    for k in ("14", "32"):
        c.fields("trait_conflict", k, tests["conflicts"][k], dict(open=True, skip=True, held=False))


def validate_paths(c, data, catalog):
    cards = catalog["traits"]
    forms = data["forms"]
    for mode, configs in data["trait_pools"].items():
        c.check("trait_pools", mode, sorted(configs), sorted(forms))
        for code, record in configs.items():
            form = forms[code]
            eligible = pool(cards, form, record["flags"], record.get("heal", False), mode == "full")
            c.fields("trait_pools", mode+"/"+code, record, dict(ids=eligible, choice=form.get("id")))
            if form["rank"] > 1:
                c.check("trait_pools", mode+"/"+code+"/flags", record["flags"], record["test"])
    expected = []
    for code, form in forms.items():
        if form["rank"] == 1:
            for branch, src, mode in product((1, 2), ("donor", "stone"), ("base", "full")):
                expected.extend(f"{code[:-1]}{mode}/{branch}/{i}/{src}" for i in range(1, 4 if mode == "full" else 2))
    c.check("trait_deals", "grid", sorted(data["trait_deals"]), sorted(expected))
    for key, row in data["trait_deals"].items():
        cfg = data["trait_pools"][row["mode"]]
        root = row["base"]
        form = forms[root]
        count = 3 if row["mode"] == "full" else 1
        mids = form["promotions"]
        dest = forms[mids[row["branch"]-1]]["promotions"][0]
        route = [root, *mids, *([dest]*count)]
        draws, steps = row["draws"], row["promotions"]
        c.check("trait_deals", key+"/path", [r["code"] for r in draws], route)
        c.check("trait_deals", key+"/selection", len(steps), 2)
        c.check("trait_deals", key+"/count", row["promoted"], 2)
        held = [draws[0]["id"]]
        for i, r in enumerate(draws):
            name = key+"/"+str(i)
            if i == 0:
                skip = []
            elif i < 3:
                skip = held[:1]+[x["id"] for x in draws[1:i]]
            else:
                skip = held[:2]+[x["id"] for x in draws[3:i]]
            if i > 0:
                c.fields("trait_draw", name, r, dict(held=held, skip=sorted(skip)))
            available = [k for k in cfg[r["code"]]["ids"] if k not in skip]
            c.check("trait_draw", name+"/pool", r["pool"], available)
            c.check("trait_draw", name+"/id", r["id"] in available, True)
            values = [{k: v for k, v in t.items() if k not in ("chance", "weight")}
                      for t in cards[r["id"]]["variants"]]
            c.check("trait_draw", name+"/variant", r["variant"] in values, True)
            if i == 2:
                held.append(draws[row["branch"]]["id"])
        for rank, step in enumerate(steps, 2):
            sel = row["branch"] if rank == 2 else row["final"]
            batch = draws[1:3] if rank == 2 else draws[3:]
            cards_in_hand = [dict(id=forms[r["code"]]["id"], trait=r["id"], locked=False) for r in batch]
            if rank == 3:
                held.append(batch[sel-1]["id"])
            c.fields("trait_promotion", key+"/"+str(rank), step,
                     dict(applied=True, choices=cards_in_hand, choice=cards_in_hand[sel-1]["id"],
                          prior=held[:rank-1], after=held[:rank], pos=sel, rank=rank))
        limits = catalog["constants"]["evolution"]["rankThresholds"][form["grade"]]
        c.fields("trait_result", key, row["endState"], dict(rank=3, owner=forms[dest]["owner"],
                 subclassKey=forms[dest]["id"], traits=held, absorbLV=limits["3"]))
        c.check("trait_result", key+"/distinct", len(set(held)), 3)
        if row["source"] == "donor":
            for i, case in enumerate(row["inputs"], 2):
                prior = 1 if i == 2 else limits["2"]
                new = limits[str(i)]
                c.fields("trait_result", key+"/"+str(i), case, dict(donor=3*(new-prior-1), n=1, actual=new,
                         pending=i, prior=prior, action="insert" if i == 2 else "upgradeLevel"))
        c.check("trait_result", key+"/donors", len(row["inputs"]), 2 if row["source"] == "donor" else 0)

METRICS = ("first", "selected", "picked", "lastOffered", "available", "all", "allMax")


def validate_probabilities(c, data, catalog):
    odds = data["trait_chances"]
    cards = catalog["traits"]
    modes = ("base", "full")
    c.check("trait_chances", "owners", len(odds), 62)
    for owner, pair in odds.items():
        c.check("trait_chances", owner, sorted(pair), list(modes))
        for mode in modes:
            x = pair[mode]
            label = owner+"/"+mode
            for m in METRICS[:-1]:
                total = {"available": x["hand"], "all": 2+x["hand"]}.get(m, 1)
                c.check("trait_chances", label+"/"+m+"/total", sum(x[m].values()), total)
            for k in cards:
                def p(m):
                    return x[m].get(k, 0.0)
                valid = all(0 <= p(m) <= 1+1e-12 for m in METRICS)
                valid &= p("allMax") <= p("all")+1e-12
                valid &= max(p("lastOffered"), p("picked")) <= p("available")+1e-12
                c.check("trait_chances", label+"/"+k+"/range", valid, True)
                c.check("trait_chances", label+"/"+k, p("all"), p("first")+p("selected")+p("available"))
            c.check("trait_chances", label+"/disabled", "14" in x["all"], False)
    c.check("trait_chances", "W10/22", odds["W10"]["full"]["all"]["22"], 0.16169776013927153)
    for owner in ("W09", "A09"):
        c.check("trait_chances", owner+"/22", "22" in odds[owner]["full"]["all"], False)
    trials = data["trait_trials"]
    c.check("trait_trials", "groups", len(trials), 14)
    for key, obs in trials.items():
        owner = data["forms"][obs["code"]]["owner"]
        x = odds[owner][obs["mode"]]
        n = obs["n"]
        c.fields("trait_trials", key, obs, dict(branch=x["branch"], code=x["forms"][-1],
                 seed=1193+x["branch"], n=8000))
        for m in METRICS:
            c.check("trait_trials", key+"/"+m+"/support", sorted(obs[m].keys() - x[m].keys()), [])
            if m != "allMax":
                c.check("trait_trials", key+"/"+m+"/total", sum(obs[m].values()), round(n*sum(x[m].values())))
            for k in cards:
                got = obs[m].get(k, 0)
                p = min(1.0, x[m].get(k, 0.0))
                # Drift alarm per marginal. Each draw may appear in several
                # columns. Groups reuse seeds and are never pooled as IID.
                tolerance = max(8, 7*math.sqrt(n*p*(1-p))) if 0 < p < 1 else 0
                valid = type(got) is int and 0 <= got <= n and abs(got-n*p) <= tolerance
                c.check("trait_trials", key+"/"+m+"/"+k, valid, True)
        for k in cards:
            c.check("trait_trials", key+"/union/"+k, obs["all"].get(k, 0),
                    sum(obs[m].get(k, 0) for m in ("first", "selected", "available")))
            c.check("trait_trials", key+"/max/"+k, obs["allMax"].get(k, 0) <= obs["all"].get(k, 0), True)


def validate(c, data, catalog):
    validate_gates(c, data, catalog["traits"])
    validate_paths(c, data, catalog)
    validate_probabilities(c, data, catalog)
