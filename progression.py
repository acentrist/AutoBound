"""Replay upgrade, promotion, door and local score queries on detached inputs."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import product

GRADES = ("normal", "advanced", "rare", "legendary", "prism", "special")
MODES = ("default", "convert", *GRADES, "lunch1", "lunch3", "lunch5")
PANEL = ("---", "nnn", "yyy", "nyy", "yny", "yyn", "nbn", "nnb", "ffn", "nfn", "non", "nno", "nnf")
QUESTS = ("C19", "B02", "A02")


def grade_odds(advanced, rare, legendary, prism):
    """Four synthetic cumulative research tiers in full edition."""
    if any(type(n) is not int or not 0 <= n <= 3 for n in (advanced, rare, legendary, prism)):
        raise ValueError("Each grade tier must be 0 to 3")
    points = {"advanced": 1500 if rare else 500*advanced,
              "rare": (0, 200, 300, 450)[rare],
              "legendary": (0, 10, 20, 40)[legendary] if rare else 0,
              "prism": (0, 2, 5, 10)[prism] if rare else 0}
    points["normal"] = 10_000 - sum(points.values())
    return {grade: n / 10_000 for grade, n in points.items()}


def validate_profiles(c, data, catalog):
    x = data["research_profiles"]
    suite = "profile"
    c.check(suite, "names", len(set(x["names"])), 115)
    for variant in ("only", "allExcept"):
        c.check(suite, variant, sorted(x[variant]), x["names"])
    c.check(suite, "machine", x["machine"], {"blast": False, "nudge": True})
    for label in ("base", "full"):
        v = x[label]
        end = int(label == "full")
        c.fields(suite, label, v, dict(startingGold=450+100*end, getStartGoldBonus=100*end,
                 getStartEssenceBonus=2*end, getCoreFreeRerollBonus=2*end, getCoreFavoriteSlots=2*end,
                 getFirstCoreSpinReqDelta=-end, getFirstCoreUncommonGuarantee=2*end, getMaxUnitBonus=3*end,
                 getItemInventoryAdd=2*end, getWinGoldBonus=5*end, getStartingMercContractCount=end,
                 getMaxInterestBonus=50*end, getItemRefundRate=.5+.3*end, getLastSpinDiscount=50*end,
                 getBaseHPBonus=2*end, getComebackGoldBonus=150*end, getStoneStandSlots=4*end,
                 getAwakeningUnlocked=bool(end), getPromotionTraitChoiceUnlocked=bool(end)))
        c.fields(suite, label+"/start", v["start"], dict(stopped=True, coins=v["startingGold"],
                 jungsu=v["getStartEssenceBonus"], spinsInWave=0, spinsLeft=6, spinCount=0,
                 paidSpinsInWave=0, freeSpinCredits=0, spinCost=100, spinCostStep=50,
                 coreFreeRerollsRemaining=v["getCoreFreeRerollBonus"], coreSelectionsMade=0))
        c.fields(suite, label+"/shop", v["start"]["shop"],
                 dict(jungsuBalance=v["start"]["jungsu"], _freeRerollPending=False))
    c.check(suite, "tier count", len(x["tiers"]), 4**4)
    for tiers in product(range(4), repeat=4):
        key = "/".join(map(str, tiers))
        _, rare, leg, prism = tiers
        r = x["tiers"][key]
        c.fields(suite, key, r["odds"], grade_odds(*tiers))
        c.check(suite, key+"/open", r["prism"], bool(prism and rare))
        c.fields(suite, key, r["research"], dict(full=True, rare=bool(rare), legendaryTier=leg if rare else 0))
        c.fields(suite, key, r["slot"], dict(forceWinProb=0, winSuppressProb=0))
    for group, table in x["gates"].items():
        known = data["upgrade_tree"]["unlocks"][group]
        for key, pair in table.items():
            c.fields(suite, group+"/"+key, pair,
                     dict(off=False, on=key in known, base=key not in known, full=True))
    modes = data["unlock_effects"]
    c.check(suite, "modes", sorted(modes), sorted(["off", "access", "rare", "prism", "both", "all", "sandbox"]))
    for name, row in modes.items():
        open_ = name in ("both", "all", "sandbox")
        full = name in ("all", "sandbox")
        c.fields(suite, name, row, dict(open=open_, shop=name != "off", locked="prism" if open_ else "legendary"))
        c.check(suite, name+"/traits", sorted(row["traits"]), sorted(catalog["traits"]))
        for key, definition in catalog["traits"].items():
            allowed = (name == "sandbox" or definition.get("initiallyUnlocked", True)
                       or full and bool(definition.get("unlock_node")))
            c.fields(suite, name+"/trait/"+key, row["traits"][key], dict(roll=allowed, unlocked=allowed))
        c.check(suite, name+"/stones", sorted(row["stones"]), sorted(catalog["stones"]))
        pools = defaultdict(list)
        for key, stone in catalog["stones"].items():
            ref = name+"/stone/"+key
            actual = row["stones"][key]
            wanted = dict(stone["probs"])
            eligible = (full or not stone.get("unlock")) and (open_ or not stone.get("needsPrism"))
            c.fields(suite, ref, actual, dict(id=key, locked=not open_, available=eligible))
            if eligible:
                pools[stone["grade"]].append(key)
            if not open_:
                wanted["legendary"] = wanted.get("legendary", 0) + wanted.get("prism", 0)
                wanted["prism"] = 0
            c.fields(suite, ref+"/odds", actual["result"], wanted)
            c.fields(suite, ref+"/pack", actual["pack"]["probs"], wanted)
            c.check(suite, ref+"/mass", sum(actual["result"].values()) + stone.get("special", 0), 1)
        c.check(suite, name+"/pools", row["pools"], dict(pools))


def route_summary(row):
    steps = row["steps"]
    counts = Counter(s["grade"] for s in steps)
    last, actor = row["last"], row["actor"]
    return dict(owner=last["owner"], mode=row["mode"], donors=len(steps), grades=dict(counts),
                milestones=[x["at"] for x in row["picks"]], five_level=row["five"]["absorbLV"],
                five_rank=row["five"]["rank"], last_level=last["absorbLV"],
                hp=actor["maxhp"], attack=actor["dmg"], period=actor["atkPeriod"],
                choices=[v["choice"] for v in row["picks"][2:]])


def normalize(data):
    data["promotion_costs"] = {name: route_summary(row) for name, row in data["prism_routes"].items()}
    data["door_availability"] = {}
    panels = defaultdict(dict)
    for r in data["door_fate"]:
        panels[r["d"]][r["case"]] = r
    for r in data["door_seeds"]:
        depth = r["d"]
        case = panels[depth]
        data["door_availability"][str(depth)] = dict(
            after_wave=30+10*depth, depth=depth, n=r["n"], shown=r["shown"], absent=r["absent"],
            hosts_same=r["same"].get("hosts", 0), empty=case["---"]["roles"], live=case["nnn"]["roles"],
            hosts=case["nnn"]["hosts"], completed=case["nnn"].get("after", {}).get("ready", 0),
            picks=data["depths"][depth]["picks"], gold=data["depths"][depth]["gold"],
            essence=data["depths"][depth]["essence"])


def validate_routes(c, data):
    suite = "prism_route"
    routes = data["prism_routes"]
    forms = data["forms"]
    expected = sorted(f"{s}{b}/{mode}" for s in "WASMDH" for b in (1, 2) for mode in MODES)
    c.check(suite, "coverage", sorted(routes), expected)
    for name, row in routes.items():
        sym, branch, mode = name[0], int(name[1]), name.split("/")[1]
        base = forms[f"{sym}/prism/2.{branch}"]
        target = forms[f"{sym}/prism/3.{branch}.1"]
        owner = target["owner"]
        c.fields(suite, name, row, dict(promoted=2, branch=branch, mode=mode, enter=True))
        c.fields(suite, name+"/start", row["initial"],
                 dict(grade="prism", sym=sym, rank=1, absorbLV=1, awake=0, maxImprintSlots=5, imprints={}))
        marks = []
        limit = 25
        lunch = int(mode[-1]) if mode.startswith("lunch") else 0
        level = 1
        for i, step in enumerate(row["steps"], 1):
            action = "upgradeLevel" if (i-1) % 5 else "insert"
            donor = "AWSMD"[(i-1)//5] if i <= limit else "A"
            grade = "normal"
            bonus = 0
            if i > limit:
                if mode in GRADES:
                    grade = mode
                    donor = "Joker" if grade == "special" else "H"
                    action = "replace"
                else:
                    action = "max"
                bonus = data["absorb_conversion"][grade]["r"]["convertBonus"]
            before = level
            level += 1 + bonus + lunch
            rank = 1 + (before >= 16) + (before >= 28)
            next_rank = rank+1 if (before < 16 <= level or before < 28 <= level) else None
            c.fields(suite, f"{name}/{i}", step, dict(i=i, action=action, recipient=rank,
                     donor=donor, grade=grade, lunch=lunch, preview=1+lunch, bonus=bonus, level=level,
                     request="convert" if i > limit and mode != "default" else None, pending=next_rank))
            for threshold in (16, 28, 30, 60, 100):
                if before < threshold <= level:
                    marks.append((i, level))
            if i == limit:
                c.fields(suite, name+"/full", row["five"], dict(absorbLV=level, rank=2+int(level >= 28)))
        c.check(suite, name+"/milestones", len(marks), 5)
        c.check(suite, name+"/changes", len(row["picks"]), 5)
        c.check(suite, name+"/stop", len(row["steps"]), max(limit, marks[-1][0]))
        imprints = [{"id": t["id"], "level": 5} for t in data["prism_five"][owner]["actor"]["imprints"]]
        c.check(suite, name+"/five", row["five"]["imprints"], imprints)
        chosen = []
        for idx, (switch, (n, lv)) in enumerate(zip(row["picks"], marks, strict=True)):
            where = f"{name}/pick/{idx}"
            c.check(suite, where+"/input", switch["at"], n)
            c.check(suite, where+"/offer", switch["choice"] in switch["offer"], True)
            c.fields(suite, where+"/prior", switch["before"], dict(absorbLV=lv, rank=min(3, idx+1)))
            c.fields(suite, where+"/post", switch["after"], dict(absorbLV=lv, rank=min(3, idx+2),
                     imprints=switch["before"]["imprints"], awake=max(0, idx-1)))
            if idx < 2:
                c.fields(suite, where, switch, dict(applied=True, choice=(base, target)[idx]["id"]))
                c.check(suite, where+"/pending", switch["before"]["pendingRank"], idx+2)
            else:
                c.check(suite, where+"/open", switch["before"]["eligible"], True)
                chosen.append(switch["choice"])
                c.check(suite, where+"/all", switch["levels"], dict.fromkeys(chosen, idx-1))
        one, two, three = chosen
        legal = data["awakening_orders"][owner]["byFirst"][one][two].split()
        c.check(suite, name+"/path", three in legal, True)
        c.fields(suite, name+"/actor", row["actor"], dict(awake=3, levels=dict.fromkeys(chosen, 3),
                 slots=5, imprints=imprints, owner=owner, absorbLV=level, grade="prism", sym=sym, rank=3,
                 hp=row["last"]["stats"]["hp"], dmg=row["last"]["stats"]["atk"]))
        c.fields(suite, name+"/last", row["last"], dict(owner=owner, awake=3, eligible=False,
                 rank=3, absorbLV=level, imprints=imprints))
        c.fields(suite, name+"/costs", data["promotion_costs"][name],
                 dict(owner=owner, donors=len(row["steps"]), milestones=[n for n, lv in marks]))
        if mode == "convert":
            control = routes[name.split("/")[0]+"/default"]
            for field in ("actor", "five", "picks", "last"):
                c.check(suite, name+"/default/"+field, row[field], control[field])


def validate_rewards(c, data):
    suite = "door_grant"
    c.check(suite, "rows", len(data["door_rewards"]), 72)
    for idx, rec in enumerate(data["door_rewards"]):
        cfg = rec["config"]
        steps = rec["steps"]
        reward = cfg["reward"]
        depth = cfg["depth"]
        delay = cfg["wait"]
        order = cfg["count"]
        ref = data["depths"][depth]
        ordinary = delay == 0
        extra = ref["picks"] if reward == "core" else 0
        total = extra + int(ordinary)
        c.fields(suite, idx, rec["choice"], dict(depth=depth, reward=reward))
        c.check(suite, f"{idx}/granted", rec["granted"], True)
        c.check(suite, f"{idx}/steps", len(steps), 2+total)
        c.check(suite, f"{idx}/hands", len(rec["requests"]), total)
        gold = ref["gold"] if reward == "gold" else 0
        essence = ref["essence"] if reward == "essence" else 0
        c.fields(suite, idx, rec, dict(gold=[gold] if gold else {}, gains=[essence] if essence else {},
                 received=cfg["cash"]+essence if essence else None))
        for i, step in enumerate(steps):
            key = f"{idx}/{i}"
            j = max(0, i-1)
            wait = delay
            if i and extra:
                if j < total:
                    wait = 0
                elif ordinary:
                    wait = data["core_windows"][str(order+total)][0]["next"]
            c.fields(suite, key, step, dict(n=order+j, held=j if cfg["action"] == "select" else 0,
                     left=cfg["free"], gold=500+gold*bool(i), essence=cfg["cash"]+essence*bool(i)))
            c.fields(suite, key, step["t"], dict(spinCountdown=wait, countdownModalPending=wait == 0))
            bonus = step["t"].get("coreBonus", {})
            c.check(suite, key+"/extra", bonus.get("extra", 0), max(0, total-j-1) if i else 0)
            c.check(suite, key+"/resume", bonus.get("resume", 0), delay if i and j < total else 0)
        for i, call in enumerate(rec["requests"], 1):
            c.fields(suite, f"{idx}/request/{i}", call,
                     dict(order=order+i, size=3, free=True, price=0, paid=1, bonus=0))


def validate_fate(c, data, catalog):
    suite = "door_fate"
    doors = {"gold", "core", "essence", "fate"}
    availability = data["door_availability"]
    c.check(suite, "depths", len(data["door_seeds"]), 97)
    c.check(suite, "panel cases", sorted((r["d"], r["case"]) for r in data["door_fate"]),
            sorted(product(range(1, 98), PANEL)))
    for depth, r in enumerate(data["door_seeds"], 1):
        n = r["n"]
        c.fields(suite, f"{depth}/seeds", r, dict(d=depth, n=128, same={"hosts": n}))
        for mode in ("empty", "live"):
            arms = r[mode]
            c.check(suite, f"{depth}/{mode}", sum(arms.values()), n)
            for arm in arms:
                ids = arm.split("/")
                c.check(suite, f"{depth}/{arm}", len(set(ids)) == len(ids) == 3 and set(ids) <= doors
                        and (mode == "live" or "fate" not in ids), True)
        for role in doors:
            count = sum(v for key, v in r["live"].items() if role in key.split("/"))
            c.check(suite, f"{depth}/shown/{role}", r["shown"].get(role, 0), count)
            c.check(suite, f"{depth}/missing/{role}", r["absent"].get(role, 0), n-count)
        c.check(suite, f"{depth}/pairs", sum(r["moved"].values()), 3*n)
    for x in data["door_fate"]:
        depth, case = x["d"], x["case"]
        label = f"{depth}/{case}"
        ready = x["before"]
        expected = [j for j in (3, 2) if case[j-1] == "n"]
        c.check(suite, label+"/hand", list(ready["hand"]), expected)
        base = availability[str(depth)]
        c.check(suite, label+"/hosts", x["hosts"], base["hosts"])
        c.check(suite, label+"/roles", x["roles"], base["live" if expected else "empty"])
        offered = "fate" in x["roles"]
        c.check(suite, label+"/action", "selected" in x, offered)
        if not offered:
            continue
        picks = expected[:base["picks"]]
        c.fields(suite, label, x, dict(ok=True, duplicate=False))
        c.fields(suite, label+"/chosen", x["selected"], dict(card=picks[0], reward="fate", depth=depth,
                 cards=picks if len(picks) > 1 else None))
        c.check(suite, label+"/left", list(x["after"]["hand"]), expected[len(picks):])
        c.check(suite, label+"/gain", x["after"]["ready"]-ready["ready"], len(picks))
        for j, key in enumerate(QUESTS, 1):
            after = x["after"]["quests"][key]
            if j in picks:
                c.fields(suite, label+"/"+key, after, dict(completed=True, current=after["target"], failed=False))
            else:
                c.check(suite, label+"/"+key, after, ready["quests"][key])
    c.check("score", "waves", len(data["wave_scores"]), 13)
    for row in data["wave_scores"]:
        wave = row["wave"]
        c.check("score", f"{wave}/query", row["calls"], [{"id": 1, "kind": "number"}])
        match = [m["id"] for m in catalog["endless"]["MEDALS"] if m["wave"] <= wave]
        c.check("score", f"{wave}/medal", row.get("medal"), match[-1] if match else None)
        for line in row["lines"]:
            c.check("score", f"{wave}/{line['pct']}", line["score"], wave*100+line["pct"])


def validate(c, data, catalog):
    validate_profiles(c, data, catalog)
    validate_routes(c, data)
    validate_rewards(c, data)
    validate_fate(c, data, catalog)
