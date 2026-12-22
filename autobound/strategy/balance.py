"""Stage 1 comparisons. Preserve costs, interventions, censoring and denominators."""

import math
from collections import Counter

from autobound.catalog.analyze import require
from autobound.mechanics import rules


def array(v):
    if v == {}:
        return []
    require(isinstance(v, list), "Expected a Lua array")
    return v


def ramp_area(t, start, rate, cap):
    """Integral of the continuous overtime multiplier, including its ceiling."""
    require(
        all(map(math.isfinite, (t, start, rate, cap)))
        and t >= 0
        and start >= 0
        and rate > 0
        and cap >= 1,
        "Bad overtime parameters",
    )
    k = math.log1p(rate)
    n = max(0, t - start)
    e = min(n, math.log(cap) / k)
    return min(t, start) + math.expm1(e * k) / k + cap * (n - e)


def ramp_time(area, start, rate, cap):
    """Inverse of ramp_area. For a stationary DPS sensitivity check only."""
    require(
        all(map(math.isfinite, (area, start, rate, cap)))
        and area >= 0
        and start >= 0
        and rate > 0
        and cap >= 1,
        "Bad overtime parameters",
    )
    if area <= start:
        return area
    k = math.log1p(rate)
    x = area - start
    before = (cap - 1) / k
    return start + math.log1p(min(before, x) * k) / k + max(0, x - before) / cap


def cost(route, catalog):
    supply = Counter()
    roster = []
    signs = catalog["signature_queries"]
    for i, row in enumerate(route["units"], 1):
        initial, final = row["initial"], row["final"]
        key = row["target"]
        owner = catalog["awakening_owners"][key]
        require(
            initial["rank"] == 1
            and not initial["imprints"]
            and final["rank"] == 3
            and final["owner"] == key
            and initial["id"] == final["id"],
            f"Owner mismatch at {i}",
        )
        require(
            owner["grade"] == final["grade"] == initial["grade"]
            and owner["sym"] == final["symbol"] == initial["symbol"],
            "Recipient changed",
        )
        require(
            [p.get("rank") for p in row["promotions"] if p["kind"] == "promotion"] == [2, 3],
            "Missing promotion",
        )
        supply[initial["symbol"] + "/" + initial["grade"]] += 1
        levels = Counter()
        lv = initial["level"]
        for step in row["steps"]:
            sym, grade = step["symbol"], step["grade"]
            supply[sym + "/" + grade] += 1
            require(signs[sym][grade] == step["tag"], "Unexpected signature")
            if step.get("request") != "convert":
                levels[step["tag"]] += 1
            require(step["level"] > lv, "No absorption gain")
            lv = step["level"]
        actual = {a["id"]: a["level"] for a in final["imprints"]}
        require(
            actual == levels and len(levels) == len(final["imprints"]) and lv == final["level"],
            f"Lost signature at {i}",
        )
        roster.append(
            {
                "index": i,
                "owner": key,
                "name": owner["english"],
                "level": lv,
                "imprints": actual,
                "traits": final["traits"],
                "absorbed": len(row["steps"]),
            }
        )
    require(
        route["supply"] == supply and len(roster) == route["paid"] <= route["limit"] and route["ready"],
        "Training or admission mismatch",
    )
    gear = []
    for item in route["gear"]:
        d = catalog["items_stage1"][item["id"]]
        require(1 <= item["level"] <= d["maxLevel"], "Invalid equipment level")
        gear.append(dict(item, name=d["name_en"], price=sum(d["prices"][: item["level"]])))
    require(len({g["id"] for g in gear}) == len(gear) <= route["inventory"], "Inventory mismatch")
    prism = {k.split("/")[0]: n for k, n in supply.items() if k.endswith("/prism")}
    return {
        "supply": dict(supply),
        "grants": supply.total(),
        "donors": supply.total() - len(roster),
        "paid": route["paid"],
        "peak": route["peak"],
        "limit": route["limit"],
        "roster": roster,
        "prisms": sum(prism.values()),
        "prism": prism,
        "pairs": {k: (n + 1) // 2 for k, n in prism.items()},
        "gear": gear,
        "list_price": sum(g["price"] for g in gear),
        "initial_cores": route["held"],
    }


def route_rows(run):
    order = array(run["jumps"]) + list(range(run["first"], run["last"] + 1))
    require(order and order == sorted(set(order)), "Invalid route schedule")
    # Historical late.train writes the slot limit into run.limit. The
    # route passes its 36,500-update ceiling directly to late.drive.
    ceiling = run.get("frame_limit", 36500)
    rows, prev, carried = [], None, set()
    for w in run["stages"]:
        n = w["w"]
        require(len(rows) < len(order) and order[len(rows)] == n, "Unexpected wave order")
        require(w["prior"] == (prev["w"] if prev else 0), "Wrong predecessor")
        require(w["skipped"] == (w["prior"] + 1 != n), "Unmarked wave jump")
        require(
            w["can"] and w["manual"] and w["preparation"]["finished"] == n - 1, "No private admission"
        )
        require(
            w["gear"] == run["gear"] and w["owned"] == run["paid"] <= w["capacity"],
            "Equipment or roster changed",
        )
        require(sum(x["count"] for x in w["onset"].values()) == w["hits"], "Inconsistent hurt counts")
        require(w["pre"]["bodies"] == w["actual"] == len(run["units"]), "Unexpected body count")
        if prev:
            require(
                w["start"] == prev["final"]
                and prev["after"]["coins"] == w["preparation"]["coins"]
                and prev["after"]["jungsu"] == w["preparation"]["jungsu"],
                "Resource carry changed",
            )
        current = {k for k, v in w["assign"].items() if v["initial"]}
        require(current == carried, "Unexplained follower change at entry")
        carried = {k for k, v in w["assign"].items() if v["last"] == w["t"]}
        require(
            len(current) == len(w["pre"]["followers"]) and len(carried) == len(w["post"]["followers"]),
            "Missing follower receipt",
        )
        ev = w.get("result", {})
        require(not ev or (ev["waveId"] == n and isinstance(ev["victory"], bool)), "Wrong wave result")
        if w["over"] or w["final"] <= 0:
            outcome = "lost"
        elif ev:
            outcome = "won" if ev["victory"] else "lost"
        else:
            outcome = "censored"
        require(
            0 < w["t"] <= ceiling
            and (outcome != "censored" or (w["t"] == ceiling and w["mode"] == "battle")),
            "Unexpected early stop",
        )
        require(outcome == "won" or w is run["stages"][-1], "Continued past a non-win")
        actors = w["damageKind"]
        raw = sum(g["raw"] for g in actors.values())
        clip = sum(g["clipped"] for g in actors.values())
        f = actors.get("shadow", {})
        foes = w["foes"]
        require(
            foes
            and w["checks"] == sum(t["actions"] for t in foes)
            and w["miss"] == sum(t["miss"] for t in foes) <= w["checks"],
            "Check totals",
        )
        door = w.get("door")
        if door:
            require(
                1 <= door["pos"] <= len(door["cards"])
                and door["cards"][door["pos"] - 1]["reward"] == door["grant"]
                and not w["after"].get("door"),
                "Door choice mismatch",
            )
        rows.append(
            {
                "wave": n,
                "prior": w["prior"],
                "jump": w["skipped"],
                "outcome": outcome,
                "seconds": ev.get("duration", w["elapsed"]),
                "ticks": w["t"],
                "source": w["source"],
                "enemies": len(foes),
                "hosts": w.get("hosts", []),
                "entry": w["start"],
                "hp": w["final"],
                "exposed_ticks": sum(x["exposed"] for x in foes),
                "never_controlled": sum("firstAny" not in x for x in foes),
                "unblinded": sum("firstBlind" not in x for x in foes),
                "peak_stun_seconds": max(x["highStun"] for x in foes),
                "shadow_attack_in": sum(w["assign"][k]["atk"] for k in sorted(current)),
                "shadow_attack_out": sum(w["assign"][k]["atk"] for k in sorted(carried)),
                "first_roster_gain": next(
                    (e["t"] for e in array(w["new"]) if e["now"] > w["rosterStart"]), None
                ),
                "ally_deaths": ev.get("allyDeaths"),
                "active_slots": w["owned"],
                "incoming": sorted(current),
                "outgoing": sorted(carried),
                "new": sorted(carried - current),
                "checks": w["checks"],
                "misses": w["miss"],
                "hits": w["hits"],
                "hurt_by_role": w.get("onset", {}),
                "time_stop": w.get("stop", 0) / w["t"],
                "execute": len(w.get("execute", [])),
                "total_raw": raw,
                "shadow_raw": f.get("raw", 0),
                "shadow_share": f.get("raw", 0) / raw if raw else None,
                "clipped_share": f.get("clipped", 0) / clip if clip else None,
                "clipped_per_observed_hp": clip / w["actualHP"] if w["actualHP"] else None,
                "door": door and door["grant"],
                "boss": [x for x in foes if x.get("isBoss")],
            }
        )
        prev = w
    require(rows and (len(order) == len(rows) or rows[-1]["outcome"] != "won"), "Truncated route")
    return rows


def control(data):
    contact = {
        k: {
            key: v[key]
            for key in (
                "first",
                "peak",
                "gap",
                "on",
                "ticks",
                "casts",
                "checks",
                "miss",
                "hits",
                "during",
                "refresh",
            )
        }
        for k, v in data["contacts"].items()
    }
    bosses = {
        k: dict(
            kind=v["enemy"]["kind"],
            **{a: v[a] for a in ("checks", "miss", "casts", "hits", "basic", "area", "summons")},
        )
        for k, v in data["bypass"].items()
    }
    couriers = {}
    for k, v in data["courier"].items():
        deliveries = array(v["deliver"])
        couriers[k] = {
            "protected": v["protected"],
            "ticks": v["t"],
            "coverage": v["protected"] / v["t"],
            "all_deliveries": len(deliveries),
            "to_knight": sum(e["i"] == 1 for e in deliveries),
        }
    u = data["clocks"]["on"]
    ends = array(u["ends"])
    stops = [
        {
            "owner": a["i"],
            "duration": e["clock"] - a["clock"],
            "global_delay": e["global"] - e["clock"],
            "personal_delay": e["personal"] - e["clock"],
        }
        for a, e in zip(u["starts"], ends)
    ]
    return {
        "contact": contact,
        "bosses": bosses,
        "courier": couriers,
        "stops": stops,
        "rejected": u["blocked"],
        "bypassed": u["granted"],
        "samples": u["samples"],
    }


def recruit(data):
    result = {}
    for key, d in data["followers"].items():
        f = d["receipt"]["followers"][0]
        enemy = d["origin"]
        predicted = enemy["_baseMaxHP"] * (1.018 / 1.036) ** max(0, d["source"] - 30)
        target = d.get("target", {})
        result[key] = {
            "kind": f["kind"],
            "source": d["source"],
            "test": d["wave"],
            "from_attack": enemy["_baseDmg"],
            "from_hp": enemy["_baseMaxHP"],
            "after_aura": enemy["dmg"],
            "shadow_base_attack": f["base"]["atk"],
            "shadow_base_hp": f["base"]["hp"],
            "predicted_hp": predicted,
            "attack": f["stats"]["atk"],
            "hp": f["stats"]["hp"],
            "trait": f.get("trait"),
            "leave": f.get("followerLeavesAtWave"),
            "slots": d["receipt"]["slots"],
            "bodies": d["receipt"]["bodies"],
            "enters": bool(d.get("enter", {}).get("followers")),
            "drop": d.get("drop"),
            "target_hp": target.get("hp"),
            "target_end": d.get("hp"),
            "recruited_after": d.get("post", {}).get("roster"),
            "totem": d.get("totem"),
        }
    caps = {
        k: {
            "deaths": t["deaths"],
            "followers": t["post"]["n"],
            "paid": t["post"]["paid"],
            "bodies": t["post"]["bodies"],
        }
        for k, t in data["limits"].items()
    }
    return {"cases": result, "limits": caps}


def rebounds(data):
    pairs = {}
    for k, v in data["transfer"].items():
        first = v["events"][0]["t"]
        hits = [a for a in v["events"] if a["t"] == first and a["k"] in ("input", "hit")]
        trace = {a["args"][1] + "_" + a["k"]: a["args"][2] for a in hits}
        pairs[k] = {
            "tick": first,
            "multiplier": hits[0]["m"],
            "trace": trace,
            "final_anchor": v["a"],
            "final_neighbor": v["b"],
            "initial_neighbor": v["h2"],
            "received": len(v["gains"]),
            "ricochets": sum(a["k"] == "aim" for a in v["events"]),
        }
    singles = {
        k: {
            "peak": v["peak"],
            "initial": v["enemy"]["hp"],
            "final": v["final"],
            "fraction": (v["enemy"]["hp"] - v["final"]) / v["enemy"]["hp"],
        }
        for k, v in data["single"].items()
    }
    return {"pairs": pairs, "single": singles}


def rates(panel, catalog, overtime, rows):
    cases = []
    for q in panel["probes"]:
        w = q["w"]
        p = rules.wave(w, q.get("hosts") or [], catalog["endless"])
        cases.append(
            dict(q, hp_model=p["enemyHp"], attack_model=p["enemyAttack"], poison_model=p["poison"])
        )
    host = {}
    for key, q in panel["hosts"].items():
        require(list(dict.fromkeys(key.split("|"))) == q["active"], "Host order inconsistency")
        p = rules.wave(1001, q["active"], catalog["endless"])
        host[key] = dict(
            q,
            hp_model=p["enemyHp"],
            attack_model=p["enemyAttack"],
            fresh=q["hp"] / q["atk"],
            held=q["hp"],
        )
    for key in ("fresh", "held"):
        base = min(x[key] for x in host.values())
        for q in host.values():
            q[key + "_relative_to_min"] = q[key] / base
    doors = []
    for event in panel["door"]:
        choices = []
        for i, card in enumerate(event["choices"], 1):
            key = card["body"] + "|" + card["gear"]
            require(host[key]["active"] == card["hosts"], "Door changed host assignment")
            choices.append(dict(card, pos=i, pressure=card["hp"] / card["atk"]))
        doors.append(
            {
                "wave": event["w"],
                "choices": choices,
                "fixed_min": min(choices, key=lambda r: r["hp"])["pos"],
                "fresh_min": min(choices, key=lambda r: r["pressure"])["pos"],
            }
        )
    ratio = 1.036 / 1.018
    constants = overtime["START"], overtime["RAMP"], overtime["MAX_MUL"]
    slope = math.log1p(constants[1])
    cap_at = constants[0] + math.log(constants[2]) / slope
    future = []
    boss = next((x for x in rows if x["wave"] == 1000 and x["outcome"] == "won"), None)
    if boss:
        area = ramp_area(boss["seconds"], *constants)
        for gap in (0, 50, 100, 150, 200, 250, 300, 400, 500):
            future.append(
                {
                    "wave": 1000 + gap,
                    "pressure": ratio**gap,
                    "fresh_seconds": ramp_time(area * ratio**gap, *constants),
                    "held_seconds": ramp_time(area * 1.036**gap, *constants),
                }
            )
    return {
        "probes": cases,
        "hosts": host,
        "doors": doors,
        "forecast": future,
        "overtime": overtime,
        "cap_seconds": cap_at,
        "ratio": ratio,
        "doubling": math.log(2) / math.log(ratio),
    }


def hunting(cost, weights):
    """Only guaranteed X2 pairs, conditional on the prepared first spin each time."""
    pairs = cost["pairs"]
    menu = []
    for favorite in sorted(pairs):
        for banned in sorted(set(weights) - set(pairs)):
            p = rules.prepared_weights(weights, favorite, banned)
            match = {s: 0.035 + 0.965 * p[s] for s in pairs}
            for wild in (1, 2):
                direct = {s: q ** (6 - wild) for s, q in match.items()}
                attempts = {s: count / direct[s] for s, count in pairs.items()}
                menu.append(
                    {
                        "favorite": favorite,
                        "ban": banned,
                        "fixed_jokers": wild,
                        "match": match,
                        "direct": direct,
                        "attempts_for_pairs": attempts,
                        "total": math.fsum(attempts.values()),
                    }
                )
    return sorted(menu, key=lambda a: (a["fixed_jokers"], a["total"]))


def normalized(data, catalog):
    expected = {
        "contacts": 24,
        "bypass": 16,
        "followers": 34,
        "limits": 7,
        "transfer": 10,
        "single": 10,
        "courier": 5,
        "rates": 4,
    }
    for k, n in expected.items():
        require(len(data[k]) == n, f"Bad strategy panel {k}")
    require(len(data["rates"]["hosts"]) == len(catalog["hosts"]) ** 2, "Incomplete host panel")
    out = {"control": control(data), "recruitment": recruit(data), "damage": rebounds(data)}
    out["teams"] = {name: cost(data[name], catalog) for name in ("route", "lean")}
    out["waves"] = {name: route_rows(data[name]) for name in out["teams"]}
    out["supply"] = {
        name: hunting(c, catalog["constants"]["slot"]["symbolWeights"])
        for name, c in out["teams"].items()
    }
    out["scaling"] = rates(data["rates"], catalog, data["clocks"]["overtime"], out["waves"]["route"])
    return out


def audit(out):
    """Version-sensitive comparisons. A change is a review item, never an assumed win."""
    checks, changes = 0, []

    def check(k, ok):
        nonlocal checks
        checks += 1
        if not ok:
            changes.append(k)

    def close(x, y):
        return math.isclose(x, y, rel_tol=1e-10, abs_tol=0)

    rate = out["scaling"]
    for q in rate["probes"]:
        for key, model in (("hp", "hp_model"), ("atk", "attack_model"), ("poison", "poison_model")):
            check(f"W{q['w']} {key}", close(q[key], q[model]))
    for k, v in rate["hosts"].items():
        check(k + " HP", close(v["hp"], v["hp_model"]))
        check(k + " attack", close(v["atk"], v["attack_model"]))
    for k, v in out["recruitment"]["cases"].items():
        check(k + " original attack", v["from_attack"] == v["shadow_base_attack"])
        check(k + " adjusted HP", close(v["predicted_hp"], v["shadow_base_hp"]))
        check(k + " no slot", v["slots"] == v["bodies"] == 1)
    lim = out["recruitment"]["limits"]
    for k, n in (("low", 2), ("one", 4), ("pair", 4), ("alternating", 4)):
        check("Pool " + k, lim[k]["followers"] == n)
    rec = out["recruitment"]["cases"]
    for n in (1001, 1005):
        for key, dead in (("edge", True), ("above", False)):
            check(f"Execute W{n} " + key, (rec[f"999/{n}/{key}"]["target_end"] <= 0) == dead)
    check("Execute boss threshold", rec["999/1000/edge"]["target_end"] > 0)
    check("Boss expiry", not rec["1000/1010/attack"]["enters"] and rec["1000/1001/attack"]["enters"])
    for delay in out["control"]["stops"]:
        check("Global delay", close(delay["global_delay"], 2))
        check("Personal delay", close(delay["personal_delay"], 8))
        check("Duration", abs(delay["duration"] - 6) < 0.03)
    check("No overlapping stops", out["control"]["bypassed"] == 0 and len(out["control"]["stops"]) >= 2)
    p = out["damage"]["pairs"]
    for t in (0, 100, 416):
        sample = p[f"full/{t}/24/2"]
        signals = sample["trace"]
        check(
            f"Transfer at {t}",
            signals.get("neighbor_input") == math.floor(signals["anchor_hit"] * 0.30 + 0.5),
        )
    for dist in (24, 36, 37):
        check(f"Radius {dist}", ("neighbor_hit" in p[f"low/416/{dist}/2"]["trace"]) == (dist <= 36))
    check(
        "Overtime cap",
        rate["overtime"] == {"FROM_WAVE": 31, "START": 60, "RAMP": 0.06, "MAX_MUL": 1e9, "HEAL": 0.5},
    )
    return {"checks": checks, "changed": len(changes), "review": changes}
