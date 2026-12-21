"""Stage 1 single-wave tests. Preserve actor loss, base damage and callback outcomes separately."""
from __future__ import annotations

from collections import Counter
from statistics import mean, median

from autobound.mechanics.slots.study import interval

# This is the computed game-space rectangle for the captured configuration.
# Edges are inclusive for unit centers. UI tests use independent private panels.
RECT = dict(x=218, y=32, w=380, h=260)
BOUNDS = [234, 394, 174, 244]
FIELD = dict(rect=RECT, bounds=BOUNDS)


def clamp(pair, limits=BOUNDS):
    x, y = pair
    left, right, top, bottom = limits
    return [max(left, min(x, right)), max(top, min(y, bottom))]


def place(layout, position, spots=None):
    """Return the tested center of a roster unit by zero-based position."""
    if layout == "zones":
        if not 0 <= position < 3:
            raise ValueError("The zone layout has three actors")
        zone = ("11",None,"40")[position]
        if spots and zone in spots:
            point = spots[zone]["before"]
            return clamp([point["x"],point["y"]-32])
        return [[386,197],[335,225],[279,197]][position]
    if not 0 <= position < 8 or layout not in ("protect", "line"):
        raise ValueError("Expected line or protect and a position in 0..7")
    if layout == "protect":
        if not position:
            return [386, 209]
        position -= 1
        x = 315-36*(position//3)
    else:
        x = 351-48*(position//3)
    return [x, 176+33*(position % 3)]


def first_enemy(wave):
    """The native placement fixture uses the game's one-second normal and zero Judgement delays."""
    return 151 if wave % 10 == 5 else 64


def validate_map(c, entry):
    c.fields("map", "inputs", entry, dict(layout=True, dispatch=True, entry=True, rect=RECT))
    c.fields("map", "virtual", entry["config"], dict(virtual=dict(W=640, H=360), scale=.8, margin=12))
    c.fields("map", "battle", entry["battle"], dict(allySize32=64, unitScale=2, enemyScale=2,
             enemySpawnDelay=1, judgementEnemySpawnDelay=0, rangeEllipseYScale=.4, rosterScale=1.8,
             enemyDetectXFrac=.8, suddenDeathWipeoutDelay=2.5))
    plan = dict(field=FIELD, defaults=dict(rect=RECT, bounds=[234, 394, 158, 260]),
                wide=dict(rect=dict(x=0, y=0, w=1000, h=400), bounds=[29, 461, 205, 348]),
                unscaled=dict(rect=dict(RECT, x=212, y=38), bounds=[231, 388, 184, 248]),
                large=dict(rect=dict(RECT, x=436, y=38), bounds=[455, 612, 184, 248]))
    c.check("map", "variants", sorted(entry["variants"]), sorted(plan))
    for name, case in entry["variants"].items():
        c.fields("map", name, case, plan[name])
        positions = [[0, 0], [2000, 2000], [300, 220], [500, 220], [330, 110], [330, 290]]
        c.check("map", name+"/clamp", case["points"], [p+clamp(p, case["bounds"]) for p in positions])


def cost(team, paths, items):
    """Copies for direct transfers. Level, promotion and choice costs stay separate."""
    by_imprint = Counter()
    for j, actor in enumerate(team["sets"]):
        for k in actor:
            by_imprint[k] += team["shares"][j] if "shares" in team and k=="majesty" else 5
    by_grade = Counter()
    for k, count in by_imprint.items():
        by_grade[paths[k]["grade"]] += count
    gear = {k: sum(x["price"] for x in items[k]["levels"] if x["input"] <= items[k]["cap"])
            for k in team["gear"]}
    return dict(size=len(team["owners"]), owners=team["owners"], loadouts=team["sets"],
                layout=team["layout"], gear=gear, essence=sum(gear.values()),
                donor_count=sum(by_grade.values()), grades=dict(by_grade),
                donors={k: dict(sym=paths[k]["sym"], grade=paths[k]["grade"], copies=v)
                        for k, v in sorted(by_imprint.items())})


def result(row):
    if row["final"] <= 0:
        return "base_lost"
    if "ended" in row:
        return "victory" if row["ended"]["victory"] else "defeat"
    return "limit" if row["ticks"] == 12000 else "interrupted"


def signature(row):
    """Same observed spawn stream including types, host modifiers, elites and timing.

    Omit effective stats because Majesty can alter them without changing the encounter.
    """
    return (row["source"], tuple(row["hosts"]), tuple(
        (v["id"], v["clock"], tuple(v["elite"]), tuple(v["hosts"]), v.get("baseHp"), v.get("baseDmg"))
        for v in row["events"]))


def verify_base(test, row):
    """HP can be negative before all breaching enemies have left the field."""
    test("hp", row["final"] <= row["initial"], True)
    lost = row["final"] <= 0
    test("over", row["over"], lost)
    test("depleted_frame", "depleted" in row, lost)
    test("depleted_value", "firstHP" in row, lost)
    if lost:
        test("depleted", 0 < row.get("depleted", 0) <= row["ticks"], True)
        test("after_depletion", row["final"] <= row.get("firstHP", 1) <= 0, True)
        test("breach", row["leaked"], True)
        test("base_loss", row.get("ended", {}).get("victory"), False)


def overview(cases):
    out = {}
    for k, rows in cases.items():
        team, wave, level = k.split("/")
        events = Counter(result(r) for r in rows)
        won = events["victory"]
        duration = [r.get("ended", {}).get("duration", r["elapsed"]) for r in rows]
        out[k] = dict(team=team, wave=int(wave), level=int(level), poison_scale=rows[0]["poison"],
                      seeds=[r["seed"] for r in rows], wins=interval(won, len(rows)), outcomes=dict(events),
                      leaked=sum(int(r["leaked"]) for r in rows), overtime=sum(t > 60 for t in duration),
                      duration=median(duration), final_hp=mean(r["final"] for r in rows),
                      enemies=mean(r["total"] for r in rows), entered=median(r["entered"] for r in rows),
                      deaths=mean(r["deaths"] for r in rows), kills=mean(r["kills"] for r in rows),
                      with_poison=sum(any("poisonTick" in v for v in r["events"]) for r in rows),
                      lineups=len({signature(r) for r in rows}), peak=max(r["peak"] for r in rows))
    return out


def matched(cases):
    """Prespecified 2x2 contrasts on equal seeds at the same wave and absorption level."""
    arms = ("base", "majesty", "poison", "joint")
    comparisons = {}
    for key in sorted(cases):
        team, w, level = key.split("/")
        if team != "base":
            continue
        by_arm = {name: {r["seed"]: r for r in cases[f"{name}/{w}/{level}"]} for name in arms}
        seeds = sorted(by_arm["base"])
        outcomes = []
        for seed in seeds:
            rows = [d[seed] for d in by_arm.values()]
            same = len({signature(r) for r in rows}) == 1
            wins = [int(result(r) == "victory") for r in rows]
            b, m, p, j = wins
            outcomes.append(dict(seed=seed, same=same, wins=wins, poison=j-m, majesty=j-p, interaction=j-p-m+b))

        def describe(subset):
            if not subset:
                return None
            return dict(n=len(subset), **{name: mean(x[name] for x in subset)
                                         for name in ("poison", "majesty", "interaction")})

        comparisons[f"{w}/{level}"] = dict(wave=int(w), level=int(level), order=list(arms),
                                           trials=outcomes, all=describe(outcomes),
                                           equal_spawns=describe([x for x in outcomes if x["same"]]))
    return comparisons


def schedule():
    """Preregistered groups and seeds, independent of which fights happen to finish."""
    result = {}
    seeds = [61, 83, 103, 127, 151, 181, 199, 227, 257, 283, 317, 349]

    def add(names, waves, level, n):
        for w in waves:
            for name in names.split():
                case = f"{name}/{w}/{level}"
                if case in result:
                    raise ValueError("Overlapping case "+case)
                result[case] = seeds[:n]

    trios = "base majesty poison joint oneAura lowGrade oneAnchor support"
    add(trios, [41, 65, 80, 175, 200], 100, 6)
    add(trios, [100, 150], 100, 12)
    add("guard damage single branches front five six", [80, 100, 150, 175, 200], 100, 6)
    add("eight full", [150, 175, 200], 100, 3)
    for level in (250, 500):
        add("joint guard six", [175, 200], level, 4)
    late = "eight full soulTeam soulBare soulSmall soulLight"
    add(late, [180], 200, 4)
    add(late, [200], 500, 6)
    add("eight full soulTeam soulLight", [200], 1000, 3)
    return result


def normalize(data):
    trials = data["formations"]
    for team in trials["teams"].values():
        if team["gear"] == {}:
            team["gear"] = []
    for rows in trials["cases"].values():
        for r in rows:
            for e in r["events"]:
                for k in ("hosts", "elite"):
                    if e[k] == {}:
                        e[k] = []
    data["formation_costs"] = {k: cost(v, data["imprint_paths"], data["item_levels"])
                               for k, v in trials["teams"].items()}
    data["formation_rates"] = overview(trials["cases"])
    data["formation_pairs"] = matched(trials["cases"])


def validate(c, data, catalog, expected=None):
    trials, rates = data["formations"], data["formation_rates"]
    teams, cases = trials["teams"], trials["cases"]
    if expected is None:
        expected = schedule()
    c.check("formation", "schedule", sorted(cases), sorted(expected))
    c.check("formation", "list", sorted(teams), sorted({k.split("/")[0] for k in cases}))
    for name, team in teams.items():
        cost_row = data["formation_costs"][name]
        n = len(team["owners"])
        c.check("formation", name+"/owners", len(team["sets"]), n)
        size = [4+int(x>0) for x in team["shares"]] if "shares" in team else [5]*n
        c.check("formation", name+"/slots", all(len(x)==len(set(x))==q
                for x,q in zip(team["sets"],size,strict=True)), True)
        transfers = 20*n+sum(team["shares"]) if "shares" in team else 25*n
        c.check("formation", name+"/copies", cost_row["donor_count"], transfers)
        c.check("formation", name+"/gear", len(cost_row["gear"]), len(team["gear"]))
        c.check("formation", name+"/cap", n <= 8 and len(team["gear"]) <= 8, True)
        for k, d in cost_row["donors"].items():
            c.check("formation", name+"/"+k, catalog["signature_queries"][d["sym"]][d["grade"]], k)
        for item, price in cost_row["gear"].items():
            c.check("formation", name+"/gear/"+item, price, sum(catalog["items_stage1"][item]["prices"]))
    for key, rows in cases.items():
        r = rates[key]
        team = teams[r["team"]]
        size = len(team["owners"])
        w = r["wave"]
        c.check("formation", key+"/draws", r["seeds"], expected.get(key))
        c.check("formation", key+"/unique", len(set(r["seeds"])), len(rows))
        c.check("formation", key+"/counts", sum(r["outcomes"].values()), len(rows))
        c.check("formation", key+"/outcome", r["outcomes"].get("victory", 0), r["wins"]["count"])
        for row in rows:
            name = key+"/"+str(row["seed"])
            def test(k, a, b):
                c.check("field", name+"/"+k, a, b)
            c.fields("field", name, row, dict(initial=5, level=r["level"], wave=w, seedE=row["seed"],
                                             slotCost=size, bodies=size, capacity=8, inventory=8,
                                             poison=data["waves"][w-1]["poison"], nextWave=w))
            test("geometry", row["geometry"], FIELD)
            test("clock", 0 < row["ticks"] <= 12000 and row["elapsed"] >= 0, True)
            verify_base(test, row)
            test("terminal", result(row) != "interrupted", True)
            test("stock", set(row["itemReads"]) <= set(team["gear"]), True)
            test("actors", len(row["allies"]), size)
            test("peak", row["peak"] >= size, True)
            test("entry", row["entered"], first_enemy(w))
            test("spawn-count", row["total"], len(row["events"]))
            test("enemies", row["total"] >= 1, True)
            test("random", row["randomCalls"] > 0, True)
            if "ended" in row:
                c.fields("field", name+"/event", row["ended"], dict(waveId=w, victory=result(row)=="victory"))
            for j, a in enumerate(row["allies"]):
                who = team["owners"][j]
                test(f"position/{j}", [a["x"], a["y"]], place(team["layout"], j, row.get("spots")))
                path = name+"/"+str(j)
                c.fields("field_actor", path, a, dict(id=who, grade="prism", rank=3, stage=3,
                         absorbLV=r["level"], imprints=team["sets"][j]))
                if "shares" in team:
                    n = team["shares"][j]
                    c.fields("field_actor", path, a, dict(levels=[5]*4+([n] if n else []), traits=0))
                pool = catalog["awakening_owners"][who]["candidates"]
                c.check("field_actor", path+"/choices", len(set(a["chosen"])) == 3 and
                        all(k in pool for k in a["chosen"]), True)
            for k, m in (("damage", "DamageDealt"), ("deaths", "Deaths"), ("taken", "Taken"),
                         ("kills", "Kills")):
                test(k, row[k], sum(a["final"].get("_battle"+m, 0) for a in row["allies"]))
            for i, enemy in enumerate(row["events"]):
                at = f"{name}/enemy/{i}"
                c.check("field_enemy", at+"/clock", 1 <= enemy["clock"] <= row["ticks"], True)
                c.check("field_enemy", at+"/health", enemy["hp"] > 0 and enemy.get("low", 0) <= 1, True)
                c.check("field_enemy", at+"/kinds", all(k in catalog["elites"] for k in enemy["elite"]), True)
                if "poisonTick" in enemy:
                    c.check("field_enemy", at+"/poison", enemy["clock"] <= enemy["poisonTick"] <= row["ticks"], True)
    for k, pairs in data["formation_pairs"].items():
        base, major, poison, joint = [rates[name+"/"+k]["wins"]["rate"] for name in pairs["order"]]
        c.fields("field_pair", k, pairs["all"], dict(poison=joint-major, majesty=joint-poison,
                 interaction=joint-poison-major+base))
        for arm in pairs["order"]:
            c.check("field_pair", k+"/"+arm, rates[arm+"/"+k]["seeds"], rates["base/"+k]["seeds"])
