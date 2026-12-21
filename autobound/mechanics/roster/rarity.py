"""Paired single-actor fights using native imprint transfers with a common level history.

A branch on Legendary and the branch with the same index on Prism have
different abilities. The four-slot Prism is the within-owner control for
changes to the fifth slot. Acquisition of the rank-three class is granted.
"""
from collections import Counter
from itertools import product
from statistics import mean, median

from autobound.mechanics import rules
from autobound.mechanics.combat import formations

BASE = ("poison", "lifesteal", "block", "relentless")
EXTRAS = ("volley", "pierce", "chill", "revival", "majesty", "ruin", "timeless", "undying_soul")
TREATMENTS = ("legend", "prism", *EXTRAS, "majesty1", "soul1")
CONDITIONS = ((31, 25), (31, 31), (31, 35), (31, 40), (100, 40), (100, 41), (100, 45), (100, 55))
SEEDS = (61, 83, 103, 127)
BRANCHES = tuple(f"{s}{i}" for s in rules.SYMBOLS for i in (1, 2))


def design(branch, arm, level):
    if branch not in BRANCHES or arm not in TREATMENTS or level not in (31, 100):
        raise ValueError("Unknown rarity comparison")
    sym, rank_path = branch[0], int(branch[1])
    owner = sym + f"{(6 if arm == 'legend' else 8)+rank_path:02}"
    grade = "legendary" if arm == "legend" else "prism"
    fifth = {"majesty1": "majesty", "soul1": "undying_soul"}.get(arm, arm if arm in EXTRAS else None)
    copies = 1 if arm.endswith("1") else 5 if fifth else 0
    imprints = [*BASE] + ([fifth] if fifth else [])
    levels = [5]*4 + ([copies] if copies else [])
    path = [dict(id=k, gain=1) for k in BASE for _ in range(5)]
    path += [dict(id=fifth, gain=2, prime=fifth) for _ in range(copies)]
    path += [dict(id="relentless", gain=2) for _ in range(5-copies)]
    if level == 100:
        path += [dict(id="relentless", gain=2) for _ in range(33)]
        path.append(dict(id="poison", gain=3))
    return dict(owner=owner, grade=grade, branch=branch, arm=arm, form=f"{sym}/{grade}/3.{rank_path}.1",
                level=level, imprints=imprints, levels=levels, path=path, fifth=fifth, copies=copies)


def train(plan, stats, sources):
    """Calculate the resource ledger and HP rounded at each receiver transfer."""
    level = 1
    current = dict(hp=stats["maxhp"], atk=stats["dmg"], aspd=1/stats["atkPeriod"])
    counts = Counter(step["id"] for step in plan["path"])
    counts["volley"] += plan["copies"]
    held, grades = Counter(), Counter()
    for name, n in counts.items():
        grades[sources[name]["grade"]] += n
    for step in plan["path"]:
        sig = step["id"]
        primed = bool(step.get("prime"))
        full = held[sig] == 5
        if not full:
            held[sig] += 1
        gain = rules.absorb_gain(2 if primed else 1, [1] if primed else [],
                                 converted_grade=sources[sig]["grade"] if full else None)
        if gain != step["gain"]:
            raise ValueError("Unexpected conversion or inheritance")
        current = rules.after_absorb(current, level, level+gain)
        level += gain
    if level != plan["level"] or held != dict(zip(plan["imprints"], plan["levels"])):
        raise ValueError("Training history does not reach declared target")
    return dict(**{k: v for k, v in plan.items() if k != "path"}, stats=current, contacts=len(plan["path"]),
                bodies=sum(counts.values()), donor_grades=dict(+grades), donors=dict(+counts))


def panel():
    for branch, arm, (level, wave) in product(BRANCHES, TREATMENTS, CONDITIONS):
        yield f"{branch}/{arm}/{level}/{wave}"


def pairs(cases, key):
    """Score only resolved outcomes. Keep same-spawn counts separate.

    Spawn signatures describe observed events up to the end of each fight,
    so conditioning on equality can select for similar fight duration.
    """
    branch, arm, level, wave = key.split("/")
    control = f"{branch}/prism/{level}/{wave}"
    by_seed = {r["seed"]: r for r in cases[control]}
    rows = []
    for r in cases[key]:
        ref = by_seed[r["seed"]]
        lhs, rhs = formations.result(r), formations.result(ref)
        finished = all(t in ("victory", "defeat", "base_lost") for t in (lhs, rhs))
        rows.append(dict(seed=r["seed"], same_spawns=formations.signature(r)==formations.signature(ref),
                         same_choices=r["allies"][0]["chosen"]==ref["allies"][0]["chosen"],
                         observed=finished, outcome=lhs, control=rhs,
                         delta=int(lhs=="victory")-int(rhs=="victory") if finished else None))
    def summarize(rows):
        differences = [v["delta"] for v in rows if v["observed"]]
        return dict(n=len(rows), resolved=len(differences), better=differences.count(1),
                    equal=differences.count(0), worse=differences.count(-1),
                    mean=mean(differences) if differences else None)
    return dict(control=control, trials=rows, all=summarize(rows),
                same_spawns=summarize([v for v in rows if v["same_spawns"]]))


def normalize(data):
    trials = data["grade_trials"]
    for rec in trials["plans"].values():
        if rec["spec"]["gear"] == {}:
            rec["spec"]["gear"] = []
    inputs, rates, paired = {}, {}, {}
    for k, rec in trials["plans"].items():
        branch, arm, level = k.split("/")
        plan = design(branch, arm, int(level))
        inputs[k] = train(plan, data["forms"][plan["form"]], data["imprint_paths"])
    for k, rows in trials["cases"].items():
        plan, w = k.rsplit("/", 1)
        for r in rows:
            r.setdefault("hosts", [])
            for e in r["events"]:
                for f in ("elite", "hosts"):
                    if e[f] == {}:
                        e[f] = []
        counts = Counter(formations.result(r) for r in rows)
        timed = counts["limit"] + counts["interrupted"]
        rates[k] = dict(plan=plan, wave=int(w), n=len(rows), resolved=len(rows)-timed,
                        wins=counts["victory"], outcomes=dict(counts), leaks=sum(int(x["leaked"]) for x in rows),
                        median_duration=median(x.get("ended", {}).get("duration", x["elapsed"]) for x in rows),
                        median_kills=median(x["kills"] for x in rows), median_damage=median(x["damage"] for x in rows),
                        alive=sum(bool(x["allies"][0]["final"].get("alive")) for x in rows),
                        mean_base=mean(x["final"] for x in rows))
    for key in sorted(rates):
        paired[key] = pairs(trials["cases"], key)
    data.update(grade_inputs=inputs, grade_rates=rates, grade_pairs=paired)


def validate(c, data, catalog):
    trials, inputs, rates = data["grade_trials"], data["grade_inputs"], data["grade_rates"]
    schedule = sorted(panel())
    c.check("grade_design", "inputs", sorted(inputs), sorted({k.rsplit("/", 1)[0] for k in schedule}))
    for block in (trials["cases"], rates, data["grade_pairs"]):
        c.check("grade_design", "schedule", sorted(block), schedule)
    for k, v in inputs.items():
        r = trials["plans"][k]
        expected = design(v["branch"], v["arm"], v["level"])
        grade, owner = v["grade"], v["owner"]
        form = data["forms"][v["form"]]
        c.fields("grade_plan", k, form, dict(owner=owner, grade=grade, rank=3,
                 maxImprintSlots=4 if grade=="legendary" else 5))
        c.check("grade_plan", k+"/spec", r["spec"], dict(owners=[owner], sets=[expected["imprints"]],
                                                        levels=expected["levels"], gear=[], layout="line"))
        c.check("grade_plan", k+"/steps", r["path"], expected["path"])
        contacts = 25 if v["level"] == 31 else 59
        c.fields("grade_plan", k, v, dict(contacts=contacts, bodies=contacts+v["copies"]))
        c.check("grade_plan", k+"/donors", sum(v["donor_grades"].values()), v["bodies"])
        c.check("grade_plan", k+"/unique", len(set(v["imprints"])), len(v["levels"]))
        for name in v["donors"]:
            source = data["imprint_paths"][name]
            c.check("grade_plan", k+"/"+name, catalog["signature_queries"][source["sym"]][source["grade"]], name)
    for k, rows in trials["cases"].items():
        rate = rates[k]
        v = inputs[rate["plan"]]
        w, lv = rate["wave"], v["level"]
        pair = data["grade_pairs"][k]
        c.check("grade_design", k+"/seeds", [r["seed"] for r in rows], list(SEEDS))
        c.check("grade_design", k+"/resolved", rate["resolved"]+rate["outcomes"].get("limit", 0), len(rows))
        c.check("grade_design", k+"/wins", rate["wins"], sum(t["outcome"]=="victory" for t in pair["trials"]))
        left = rate["wins"]
        right = rates[pair["control"]]["wins"]
        for name in ("all", "same_spawns"):
            t = pair[name]
            c.check("grade_pairs", k+"/"+name, t["better"]+t["equal"]+t["worse"], t["resolved"])
            c.check("grade_pairs", k+"/"+name+"/count", 0 <= t["resolved"] <= t["n"] <= len(rows), True)
        if pair["all"]["resolved"] == len(rows):
            c.check("grade_pairs", k+"/delta", pair["all"]["better"]-pair["all"]["worse"], left-right)
        for row, comparison in zip(rows, pair["trials"], strict=True):
            seed = row["seed"]
            where = f"{k}/{seed}"
            def check(field, actual, expected):
                c.check("grade_fight", where+"/"+field, actual, expected)
            c.fields("grade_fight", where, row, dict(
                initial=5, wave=w, level=lv, seedE=seed, nextWave=w, bodies=1, slotCost=1,
                capacity=8, inventory=8, itemReads={}, entered=formations.first_enemy(w),
                poison=data["waves"][w-1]["poison"]))
            check("geometry", row["geometry"], formations.FIELD)
            check("count", len(row["allies"]), 1)
            a = row["allies"][0]
            actor = v["owner"]
            stage = 1 if lv == 31 else 3
            c.fields("grade_actor", where, a, dict(id=actor, grade=v["grade"], sym=v["branch"][0], rank=3,
                     x=351, y=176, traits=0, stage=stage, absorbLV=lv, imprints=v["imprints"],
                     levels=v["levels"], maxhp=v["stats"]["hp"], hp=v["stats"]["hp"], dmg=v["stats"]["atk"]))
            pool = catalog["awakening_owners"][actor]["candidates"]
            check("choices", len(a["chosen"])==len(set(a["chosen"]))==stage and set(a["chosen"])<=set(pool), True)
            if v["arm"] != "legend":
                check("matching_choices", comparison["same_choices"], True)
            check("duration", 0 < row["ticks"] <= 12000 and row["elapsed"] >= 0, True)
            formations.verify_base(check, row)
            check("terminal", formations.result(row)!="interrupted", True)
            check("peak", row["peak"]>=1, True)
            check("spawn", row["total"]==len(row["events"])>0, True)
            check("rng", row["randomCalls"]>0, True)
            if "ended" in row:
                c.fields("grade_fight", where+"/event", row["ended"],
                         dict(waveId=w, victory=formations.result(row)=="victory"))
            for field, prop in (("damage", "DamageDealt"), ("deaths", "Deaths"), ("taken", "Taken"), ("kills", "Kills")):
                check(field, row[field], a["final"].get("_battle"+prop, 0))
            for i, enemy in enumerate(row["events"]):
                check(f"arrival/{i}", 1 <= enemy["clock"] <= row["ticks"] and enemy["hp"]>0, True)
                check(f"elite/{i}", set(enemy["elite"]) <= set(catalog["elites"]), True)
