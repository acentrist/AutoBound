"""Compute Stage 1 decision thresholds from a verified set of five studies, entirely offline."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from itertools import combinations, pairwise
from pathlib import Path

from autobound.catalog import analyze
from autobound.catalog.analyze import require
from autobound.strategy import outlook, stage_strategy
from autobound.strategy.provenance import original_digest


def crossover(levels, power, aura):
    """Compare one more Overlord against one more Majesty at fixed survival and actions."""
    p, q = levels[power - 1 : power + 1]
    a, b = levels[aura - 1 : aura + 1]
    require(p["pool"] == q["pool"], "Additional follower slots need a separate model")
    gain = q["factor"] / p["factor"] - 1
    equivalent = a["enemy_hp"] / b["enemy_hp"] - 1
    require(gain > 0 and equivalent > 0, "Expected increasing power and decreasing enemy HP")
    return {
        "overlord_from": power,
        "majesty_from": aura,
        "new_minion_gain": gain,
        "global_equivalent_gain": equivalent,
        "incoming_attack_ratio_with_majesty": b["enemy_atk"] / a["enemy_atk"],
        "required_new_damage_share": equivalent / gain,
    }


def cohorts(rows, battle):
    """Link stable follower IDs to entry slots on a single boss with no roster movement."""
    wave = battle["w"]
    at = next(i for i, row in enumerate(rows) if row["wave"] == wave)
    boss = rows[at]
    require(
        boss["outcome"] == "won"
        and len(boss["boss"]) == boss["enemies"] == 1
        and boss["incoming"] == boss["outgoing"]
        and boss["execute"] == 0,
        "Expected a solo boss with a stable cohort",
    )
    first = at
    while first and not rows[first]["jump"]:
        require(rows[first - 1]["wave"] + 1 == rows[first]["wave"], "Discontinuous cohort")
        first -= 1
    prior = rows[first:at]
    born = {}
    for row in prior:
        for identifier in row["new"]:
            require(identifier not in born, "Follower ID reused")
            born[identifier] = row["wave"]
    slots = {x["index"]: x for x in battle["pre"]["followers"]}
    links = battle["assign"]
    require(set(links) == set(boss["incoming"]) and len(slots) == len(links) > 0, "Cohort mismatch")
    damage = {}
    used = set()
    for identifier, link in links.items():
        pos = link["slot"]
        require(
            pos not in used and pos in slots and link["initial"] and link["last"] == battle["t"],
            "Ambiguous follower slot",
        )
        used.add(pos)
        f = battle["friends"][str(pos)]
        require(
            slots[pos]["shadowTier"] == "minion"
            and f["isShadowMinion"]
            and slots[pos]["kind"] == f["kind"] == link["kind"]
            and f["rosterIndex"] == pos,
            "Wrong follower type or slot",
        )
        damage[identifier] = battle["damage"].get(str(pos), {}).get("sum", 0)
    require(
        math.isclose(math.fsum(damage.values()), boss["shadow_raw"]), "Damage by ID does not reconcile"
    )
    total = boss["total_raw"]
    clipped = math.fsum(k["clipped"] for k in battle["damageKind"].values())
    require(
        total >= clipped > 0 and math.isclose(clipped, boss["boss"][0]["maxhp"]), "Unexpected clipping"
    )
    # Per-attacker clipping is unavailable. Assign all overkill first to the cohort, then outside it.
    history = []
    for row in rows[first : at + 1]:
        ids = sorted(k for k in links if born.get(k, 0) >= row["wave"])
        raw = math.fsum(damage[k] for k in ids)
        history.append(
            {
                "before_wave": row["wave"],
                "later_minion_ids": ids,
                "raw_share": raw / total,
                "clipped_share_bounds": [
                    max(0, (raw - (total - clipped)) / clipped),
                    min(1, raw / clipped),
                ],
            }
        )
    return {
        "wave": wave,
        "minions": [
            {"id": k, "kind": links[k]["kind"], "first_retained": born.get(k), "raw_share": v / total}
            for k, v in sorted(damage.items())
        ],
        "timing": history,
    }


def door_ranges(menu):
    """Minimize HP per modeled DPS for each share of output from post-door recruits.

    Normalize recruitment ATK by the weakest attack in this menu. At that baseline, f of team
    output responds to that door's ATK. Inverse work is then affine in f for each option.
    """
    cards = menu["choices"]
    hp = min(c["hp"] for c in cards)
    atk = min(c["atk"] for c in cards)
    require(hp > 0 and atk > 0 and len({c["pos"] for c in cards}) == len(cards), "Bad door offer")
    lines = {c["pos"]: (hp / c["hp"], hp / c["hp"] * (c["atk"] / atk - 1)) for c in cards}
    cuts = {0.0, 1.0}
    for (a, b), (c, d) in combinations(lines.values(), 2):
        if b != d:
            f = (c - a) / (b - d)
            if 0 < f < 1:
                cuts.add(f)
    bounds = sorted(cuts)
    intervals = []
    for lo, hi in pairwise(bounds):
        score = {k: a + b * (lo + hi) / 2 for k, (a, b) in lines.items()}
        best = max(score.values())
        picks = sorted(k for k in score if math.isclose(score[k], best, rel_tol=1e-12))
        if intervals and intervals[-1]["positions"] == picks:
            intervals[-1]["to"] = hi
        else:
            intervals.append({"from": lo, "to": hi, "positions": picks})
    return {"wave": menu["wave"], "ranges": intervals}


def attempts(probabilities):
    """Quantiles for the sum of independent waiting times for specific guaranteed pairs."""
    require(probabilities and all(0 < v <= 1 for v in probabilities), "A target has no usable rate")
    mean = math.fsum(1 / p for p in probabilities)
    # A mass at k is the probability that k of the required pairs have arrived. The final state absorbs.
    mass = [1.0] + [0.0] * len(probabilities)
    result = {"mean": mean}
    for n in range(1, min(1_000_000, math.ceil(11 * mean)) + 1):
        for i in reversed(range(len(probabilities))):
            moved = mass[i] * probabilities[i]
            mass[i] -= moved
            mass[i + 1] += moved
        if mass[-1] >= 0.5 and "median" not in result:
            result["median"] = n
        if mass[-1] >= 0.9:
            require(math.isclose(math.fsum(mass), 1.0), "Lost probability mass")
            return dict(result, p90=n)
    raise ValueError("Waiting time exceeds analysis horizon")


def supply(funding, needs):
    require(needs == {"A": 1, "D": 2, "W": 1}, "Revisit the spare Duelist comparison")
    result = {}
    for machine in ("blast", "nudge"):
        rates = {r["symbol"]: r["rate"] for r in funding if r["machine"] == machine}
        options = {"four_pairs": needs, "one_D_in_hand": dict(needs, D=needs["D"] - 1)}
        result[machine] = {
            key: attempts([rates[k] for k, count in plan.items() for _ in range(count)])
            for key, plan in options.items()
        }
    return result


def decoy(label, wave, item):
    """Check HP at admission only. A despawn at cleanup cannot measure incoming damage."""
    actors = list(wave["friends"].values())
    paid = [x["maxhp"] for x in actors if x.get("rosterIndex") and not x.get("isShadowMinion")]
    followers = [x["maxhp"] for x in actors if x.get("isShadowMinion")]
    dummies = [x["maxhp"] for x in actors if x.get("kind") == item["key"]]
    ranks = [x["level"] for x in wave["gear"] if x["id"] == item["id"]]
    require(paid and len(dummies) == 1 and ranks == [2], "Missing L2 decoy or roster")
    ratio = item["hpRatio"][ranks[0] - 1]
    expected = math.floor(max(paid + followers) * ratio + 0.5)
    require(dummies[0] == expected, "Recheck the maximum HP used by Decoy Dummy")
    return {
        "source": label,
        "wave": wave["w"],
        "paid_max": max(paid),
        "follower_max": max(followers, default=0),
        "dummy_max": dummies[0],
        "hp_ratio": ratio,
    }


def linked_items(paths, item, cases):
    def read(name):
        return stage_strategy.stream(paths[name] / "raw/results.jsonl.gz")[2]

    strategy = read("strategy")
    samples = [(key, w) for key in ("route", "lean") for w in strategy[key]["stages"]]
    samples.extend((key, v["battle"]) for key, v in sorted(read("openings")["openings"].items()))
    samples.extend(("spread", w) for w in read("tactics")["spread"]["stages"])
    samples.extend(
        ("gatekeeper", w)
        for w in read("gatekeeper")["gatekeeper"]["stages"]
        if w["w"] == 1200 and not w.get("intervention")
    )
    rows = [decoy(key, w, item) for key, w in samples]
    require(any(row["source"] == "gatekeeper" for row in rows), "Missing untreated gatekeeper")
    with_shadow = cases["999/1001/items"]
    alone = cases["999/1001/noShadow"]
    require(
        with_shadow["totem"] == with_shadow["attack"] > alone["totem"], "Guardian Totem source changed"
    )
    return {
        "decoy": rows,
        "guardian_totem_attack_query": {
            "with_minion": with_shadow["totem"],
            "without_minion": alone["totem"],
        },
    }


def estimate(folder):
    joined = outlook.run(folder, verify=True)
    d = analyze.read(joined / "decisions.json")
    require(not d["review"], "Check changed references before applying any thresholds")
    paths = outlook.package(folder)
    raw = paths["strategy"] / "raw/results.jsonl.gz"
    waves = analyze.read(paths["strategy"] / "waves.json")["route"]
    require(
        analyze.read(paths["tactics"] / "training.json")["prism"] == {"A": 1, "D": 3, "W": 1},
        "Revisit the one-Duelist shortcut",
    )
    route = stage_strategy.stream(raw)[2]["route"]
    boss = next(row for row in route["stages"] if row["w"] == 1000)
    doors = analyze.read(paths["strategy"] / "scaling.json")["doors"]
    funding = analyze.read(paths["tactics"] / "funding.json")
    catalog = analyze.read(paths["strategy"] / "manifest.json")["catalog"]
    dummy = analyze.read(folder / catalog / "items_stage1.json")["51"]
    cases = analyze.read(paths["strategy"] / "recruitment.json")["cases"]
    return {
        "source": joined.name,
        "source_manifest": analyze.digest(joined / "manifest.json"),
        "analyzer": analyze.digest(Path(__file__)),
        "scope": {
            "cohorts": "Observed W1000 callbacks with the expensive roster. Per-ID overkill is bounded.",
            "items": "Starting Decoy Dummy HP and the separate Guardian Totem attack query only. Repeated openings share setups. Neither quantity measures damage absorbed or dealt.",
            "upgrades": "Compare single upgrades at fixed survival, contact and composition. New non-boss output scales with ATK.",
            "doors": "Use constant attack frequency and survival. Omit rewards and other host traits. Normalize by the lowest attack on this menu. Both adjacent choices tie at a crossing.",
            "supply": "Independent repeated funded W41 attempts, fixed measured rates and one target at a time. Only guaranteed pairs count. These are conditional attempts, never waves.",
        },
        "cohorts": cohorts(waves, boss),
        "items": linked_items(paths, dummy, cases),
        "upgrades": [crossover(d["upgrade_levels"], p, a) for p in (3, 4) for a in range(1, 5)],
        "doors": [door_ranges(row) for row in doors],
        "supply": supply(funding, d["pairs"]["distributed"]["symbols"]),
    }


def encode(folder, result):
    blob = (
        json.dumps(result, sort_keys=True, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
    ).encode("utf8")
    tag = hashlib.sha256(blob).hexdigest()[:12]
    return folder / f"priorities-{tag}.json", blob


def run(folder, verify=False):
    result = estimate(folder)
    path, blob = encode(folder, result)
    if verify and not path.exists():
        result["analyzer"] = original_digest("priorities.py", result["analyzer"])
        path, blob = encode(folder, result)
    if verify or path.exists():
        require(path.is_file() and path.read_bytes() == blob, "Missing or changed priority report")
    else:
        with path.open("xb") as f:
            f.write(blob)
    print(path)
    return path


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, help="One verified outlook and its five source studies")
    cli.add_argument("--verify", action="store_true")
    options = cli.parse_args()
    run(options.folder, options.verify)
