"""Cross-owner effects and death transitions, with no inferred damage outside the tested encounters."""
from __future__ import annotations

from math import floor


def stats(ledger, name, level):
    if not 1 <= level <= 5:
        raise ValueError("Level outside the measured imprint range")
    return ledger[name]["levels"][level-1]["stats"]


def majesty(ledger, base, levels):
    """Enemy caps in the W1 and W100 scenes. Only eligible actors should be passed."""
    level = max(levels, default=0)
    if not level:
        return dict(base)
    v = stats(ledger, "majesty", level)
    return dict(cap=floor(base["cap"]*(1-v["hpDebuff"])+.5),
                attack=floor(base["attack"]*(1-v["atkDebuff"])+.5))


def ruin(ledger, attack, level, wave):
    """First round each Ruin pulse, then apply the measured target reduction."""
    if wave not in (1, 100) or attack < 0:
        raise ValueError("Expected the measured W1 Goblin or W100 gatekeeper")
    if level == 0:
        return 0
    power = floor(attack*stats(ledger, "ruin", level)["dotRatio"]+.5)
    return floor(power*(1 if wave == 1 else .6)+.5)


def recovery(ledger, attack, cap, revival, soul):
    if soul:
        frac = stats(ledger, "undying_soul", soul)["atkFrac"]
        return dict(hp=cap, atk=floor(attack*frac), undying=True, revived=False)
    if revival:
        v = stats(ledger, "revival", revival)
        return dict(hp=floor(cap*v["hpFrac"]), atk=attack+floor(attack*v["atkBoost"]),
                    undying=False, revived=True)
    return dict(hp=0, undying=False, revived=False)


def validate_pairs(c, ledger, pairs):
    c.check("aura_grid", "count", len(pairs), 288)
    cases = set()
    for i, v in enumerate(pairs):
        cases.add((v["wave"], v["id"], tuple(v["owners"]), tuple(v["levels"])))
        effect = v["id"]
        enemy = majesty(ledger, v["base"], v["levels"] if effect == "majesty" else [])
        damage = [ruin(ledger, atk, level if effect == "ruin" else 0, v["wave"])
                  for atk, level in zip(v["attack"], v["levels"])]
        c.fields("aura_start", i, v["before"], dict(**enemy, hp=enemy["cap"]))
        c.fields("aura_end", i, v["after"], dict(**enemy, hp=enemy["cap"]-sum(damage)))
        c.check("aura_credits", i, v["damage"], damage)
    c.check("aura_grid", "unique", len(cases), len(pairs))


def validate_falls(c, ledger, rows):
    c.check("aura_death", "cases", len(rows), 312)
    for i, row in enumerate(rows):
        early = row["before"]
        old = majesty(ledger, row["base"], [row["major"], row["backup"]])
        backup = majesty(ledger, row["base"], [row["backup"]])
        c.fields("aura_death", f"{i}/before", early["enemy"], old)
        c.fields("aura_death", f"{i}/at", row["death"], dict(deaths=1, hp=0))
        c.fields("aura_death", f"{i}/after", row["away"]["enemy"], backup)
        a, b = (row[k]["enemy"] for k in ("death", "away"))
        c.check("aura_fraction", i, a["hp"]/a["cap"], b["hp"]/b["cap"])
        expected = recovery(ledger, early["atk"], early["cap"], row["revival"], row["soul"])
        c.check("return", str(i), "returned" in row, expected["hp"] > 0)
        c.fields("return", f"{i}/end", row["final"], expected)
        c.fields("majesty_return", i, row["final"]["enemy"], old if expected["revived"] else backup)
        if "returned" in row:
            delay = row["returned"]["tick"]-row["death"]["tick"]
            c.check("return_delay", i, delay, {"W09": 168, "W10": 120}[row["owner"]])
        late = [a for t, a, _ in row["damage"] if t > 335 and a > 0]
        c.check("ruin_return", f"{i}/pulse", bool(late), expected["hp"] > 0)
        if late:
            pulse = ruin(ledger, expected["atk"], 5, 100)
            c.check("ruin_return", f"{i}/amount", sorted(set(late)), [pulse])
        gap = [a for t, a, _ in row["damage"] if 170 <= t <= 245 and a]
        c.check("ruin_return", f"{i}/gap", gap, [])


def return_trace(row):
    """Arrival frames are per actor and relative to that actor's last fall."""
    result = []
    fallen = {}
    for step in row.get("events", row.get("trace")):
        actor = step.get("actor", 1)
        tick = step.get("tick", step.get("t"))
        if step["hp"] == 0:
            fallen.setdefault(actor, tick)
        elif actor in fallen:
            result.append(dict(actor=actor, hp=step["hp"], delay=tick-fallen.pop(actor),
                               attack=step.get("dmg")))
    return result


def summarize(data):
    """Exclude time of initial enemy contact from deterministic comparisons."""
    out = {"pairs": {}, "revival": {}, "distinct": []}
    for row in data["aura_pairs"]:
        if row["owners"][0] != "W09":
            continue
        level = "/".join(str(k) for k in row["levels"])
        out["pairs"].setdefault(row["id"], {}).setdefault(str(row["wave"]), {})[level] = {
            **row["after"], "credited": row["damage"]}
    for x in data["revival_chains"]:
        name = "both" if x.get("soul") and x.get("revive") else (
            "undying_soul" if x.get("soul") else "revival" if x.get("revive") else "bare")
        group = out["revival"].setdefault(x["owner"], {}).setdefault(name, {})
        group[str(x["extra"])] = return_trace(x)
    for x in data["seraph_teams"]:
        out["distinct"].append(dict(first=x["id"] or None, extra=x["extra"], returns=return_trace(x)))
    return out


def validate_chains(c, data, ledger):
    summary = data["aura_rules"]
    c.check("returns", "distinct", len(summary["distinct"]), 12)
    c.check("returns", "owners", sorted(summary["revival"]),
            sorted(f["owner"] for f in data["forms"].values() if f["grade"] == "prism" and f["rank"] == 3))
    observed = {}
    for i, row in enumerate(data["revival_chains"]):
        first = row["trace"][0]
        soul, revive = row.get("soul", 0), row.get("revive", 0)
        cap, attack = first["maxhp"], first["dmg"]
        expected = []
        if soul or revive:
            own = recovery(ledger, attack, cap, revive, soul)
            attack = own["atk"]
            expected.append((own["hp"], attack))
        if row["extra"] > 0 and not soul:
            expected.append((floor(.60*cap), attack))
        events = return_trace(row)
        c.check("returns", f"{i}/hp_atk", [(v["hp"], v["attack"]) for v in events], expected)
        for j, step in enumerate(events):
            if j == 0 and (soul or revive):
                observed.setdefault(row["owner"], set()).add(step["delay"])
            else:
                c.check("returns", f"{i}/{j}/seraph", step["delay"], 101)
        c.check("returns", f"{i}/deaths", row["final"]["_battleDeaths"], 1 if soul else 1+len(expected))
    for actor, delays in observed.items():
        c.check("returns", actor+"/own", len(delays), 1)
    for i, row in enumerate(summary["distinct"]):
        expected = []
        if row["first"]:
            expected.append((1, 416 if row["first"] == "revival" else 520, 168))
        start = 2 if row["first"] else 1
        for actor in range(start, min(start+row["extra"], 4)):
            expected.append((actor, (312, 468, 228)[actor-1], 101))
        c.check("returns", f"{i}/allies", [(x["actor"], x["hp"], x["delay"]) for x in row["returns"]], expected)


def validate(c, data, catalog):
    ledger = catalog["imprints"]
    validate_pairs(c, ledger, data["aura_pairs"])
    validate_falls(c, ledger, data["aura_falls"])
    validate_chains(c, data, ledger)
