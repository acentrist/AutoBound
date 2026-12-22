"""Join one revision of each focused Stage 1 study. This script performs no game actions."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import tempfile
from collections import Counter
from pathlib import Path

from autobound.catalog import analyze
from autobound.catalog.analyze import require
from autobound.strategy import balance, tactics
from autobound.strategy import stage_strategy as studies
from autobound.strategy.provenance import original_digest, same_snapshot
from autobound.workspace import source_file


def package(folder):
    selected = {}
    for kind in studies.STUDIES:
        matches = list(folder.glob(f"{kind}-*/manifest.json"))
        require(len(matches) == 1, f"Expected one {kind} capture in {folder}, found {len(matches)}")
        selected[kind] = matches[0].parent
    return selected


def inputs(folder):
    jobs = package(folder)
    sources = {}
    evidence = {}
    anchor = None
    for kind, path in jobs.items():
        info = studies.read_snapshot(path)
        require(info["study"] == kind, "Wrong study folder")
        identity = [
            info[k] for k in ("game", "steam_build", "stage", "version", "hotfix", "love", "luajit")
        ]
        if anchor is None:
            anchor = identity
        require(anchor == identity, "Mixed game builds")
        raw, meta, rebuilt = studies.results(path / "raw/results.jsonl.gz", folder / info["catalog"])
        require(same_snapshot(info, dict(meta, outputs=info["outputs"])), "Study metadata changed")
        for name, value in rebuilt.items():
            require(analyze.read(path / (name + ".json")) == value, "Study data mismatch")
        sources[kind] = {
            "folder": path.name,
            "manifest": analyze.digest(path / "manifest.json"),
            "catalog": info["catalog"],
            "stream": hashlib.sha256(raw).hexdigest(),
        }
        evidence[kind] = rebuilt
    reference = folder / sources["strategy"]["catalog"]
    imprints = analyze.read(reference / "imprints.json")
    for item in sources.values():
        current = folder / item["catalog"]
        for name in (
            "imprints",
            "signature_queries",
            "items_stage1",
            "hosts",
            "endless",
            "cores",
            "stones",
        ):
            require(
                analyze.digest(current / f"{name}.json") == analyze.digest(reference / f"{name}.json"),
                f"Unmatched game definitions in {name}",
            )
    return (
        {
            "build": anchor[1],
            "version": anchor[3],
            "sources": sources,
            "analyzer": analyze.digest(source_file("outlook.py")),
        },
        evidence,
        imprints,
    )


def recipe(team):
    # Traits and values sampled by promotion can vary between launches.
    return dict(team, roster=[{k: v for k, v in r.items() if k != "traits"} for r in team["roster"]])


def compare_plans(d):
    primary = d["strategy"]["teams"]["route"]
    reduced = d["tactics"]["training"]
    pairs = [("openings", primary), ("gatekeeper", reduced), ("upgrades", reduced)]
    trait_changes = {}
    for name, source in pairs:
        compared = d[name]["training"]
        require(recipe(source) == recipe(compared), f"{name} uses a different plan")
        trait_changes[name] = [
            q["index"] for q, r in zip(source["roster"], compared["roster"]) if q["traits"] != r["traits"]
        ]
    return trait_changes


def conditional_spending(row):
    """Filter the same funded outcomes. Make no claim about future boards."""
    n = row["trials"]
    marked = row["marked"]
    goals = row["marked_success"]
    wins = row["successes"]
    require(
        row["machine"] == "blast"
        and row["gold"] == 450
        and 0 <= goals <= marked <= n
        and 0 <= wins - goals <= n - marked,
        "Not the measured two-spin setup",
    )
    spend = 100 * n + 350 * marked
    baseline = n * row["gold"]
    return {
        "symbol": row["symbol"],
        "trials": n,
        "qualified": marked,
        "observed_pairs": wins,
        "kept_pairs": goals,
        "omitted_pairs": wins - goals,
        "rate_if_marked": goals / marked if marked else None,
        "rate_without_mark": (wins - goals) / (n - marked) if n > marked else None,
        "saved_gold": baseline - spend,
        "saved_fraction": 1 - spend / baseline,
        "attempts_skipped": n - marked,
        "forced_per_1000_gold": 2000 * goals / spend,
        "original_per_1000_gold": 2000 * wins / baseline,
    }


def upgrade_table(imprints):
    out = []
    majesty = imprints["majesty"]["levels"]
    overlord = imprints["overlord"]["levels"]
    for lv in range(1, 6):
        power = overlord[lv - 1]["stats"]
        aura = majesty[lv - 1]["stats"]
        out.append(
            {
                "level": lv,
                "pool": power["maxFollowers"],
                "factor": power["pwrMul"],
                "enemy_hp": 1 - aura["hpDebuff"],
                "enemy_atk": 1 - aura["atkDebuff"],
            }
        )
    return out


def estimates(w, scale, upgrades):
    """Continuous effective work. Hold the reference encounter and activity pattern fixed."""
    if w["outcome"] != "won" or not w["incoming"]:
        return []
    require(w["wave"] == 1200, "Wrong timing anchor")
    c = scale["overtime"]
    params = (c["START"], c["RAMP"], c["MAX_MUL"])
    base = balance.ramp_area(w["seconds"], *params)
    pairs = (upgrades[1]["enemy_hp"] / upgrades[0]["enemy_hp"]) * (
        upgrades[2]["factor"] / upgrades[3]["factor"]
    )
    full = (upgrades[4]["enemy_hp"] / upgrades[0]["enemy_hp"]) * (
        upgrades[2]["factor"] / upgrades[4]["factor"]
    )
    rows = []
    for n in (0, 50, 100, 150, 200, 250, 300, 400, 500, 800):
        now = base * scale["ratio"] ** n
        rows.append(
            {
                "wave": 1200 + n,
                "work_factor": scale["ratio"] ** n,
                "renewed_seconds": balance.ramp_time(now, *params),
                "retained_seconds": balance.ramp_time(base * 1.036**n, *params),
                "renewed_pairs_seconds": balance.ramp_time(now * pairs, *params),
                "renewed_capped_levels_seconds": balance.ramp_time(now * full, *params),
            }
        )
    return rows


def lock_bounds(pulses):
    out = []
    for key in ("581/1", "581/5", "1000/1", "1000/5", "1005/1", "1005/5"):
        q = pulses[key]
        require(len(q["duration"]) == 1, "Inconsistent Earthquake duration")
        d = q["duration"][0]
        for n in (1, 4, 7):
            # Ignore proc latency, travel and targeting. Equality leaves no slack.
            flow = n * d / q["cooldown"]
            out.append(
                {
                    "wave": q["wave"],
                    "level": q["level"],
                    "sources": n,
                    "seconds_per_second": flow,
                    "minimum_freeze_fraction": max(0.0, 1 - flow),
                    "minimum_wait_free_sources": math.ceil(q["cooldown"] / d),
                }
            )
    return out


def window(rows):
    consecutive = []
    groups = []
    for r in rows:
        if r["jump"] or r["outcome"] != "won":
            if consecutive:
                groups.append(consecutive)
            consecutive = []
        if r["outcome"] == "won":
            if consecutive:
                require(consecutive[-1]["wave"] + 1 == r["wave"], "Missing wave in continuous segment")
            consecutive.append(r)
    longest = max(groups + [consecutive], key=len)
    if not longest:
        return {"wins": 0}
    hits = Counter()
    for r in longest:
        hits.update({k: v["count"] for k, v in r["hurt_by_role"].items()})
    return {
        "wins": len(longest),
        "first": longest[0]["wave"],
        "last": longest[-1]["wave"],
        "hp_in": longest[0]["entry"],
        "hp_out": longest[-1]["hp"],
        "seconds": math.fsum(r["seconds"] for r in longest),
        "deaths": sum(r["ally_deaths"] for r in longest),
        "replacements": sum(len(r["new"]) for r in longest[1:]),
        "hurts": dict(hits),
    }


def derive(d, imprints):
    changes = {k: v["audit"]["review"] for k, v in d.items() if v["audit"]["changed"]}
    reference = d["strategy"]
    result = {
        "review": changes,
        "checks": sum(v["audit"]["checks"] for v in d.values()),
        "longest": window(reference["waves"]["route"]),
    }
    if changes:
        return result
    team_1 = reference["teams"]["route"]
    team_2 = d["tactics"]["training"]
    full = upgrade_table(imprints)
    funding = d["tactics"]["funding"]
    observed = d["gatekeeper"]["waves"]["gatekeeper"][0]
    result.update(
        trait_differences=compare_plans(d),
        pairs={
            name: {
                "symbols": dict(team["pairs"]),
                "pairs": sum(team["pairs"].values()),
                "leftover": {k: 2 * n - team["prism"][k] for k, n in team["pairs"].items()},
                "requirements": tactics.requirements(team, funding),
            }
            for name, team in (("reference", team_1), ("distributed", team_2))
        },
        spending=[conditional_spending(r) for r in funding if r["machine"] == "blast"],
        upgrade_levels=full,
        coverage=lock_bounds(d["tactics"]["pulses"]),
        forecast=estimates(observed, reference["scaling"], full),
    )
    return result


def guide(info, d, r):
    lines = [
        f"# Stage 1 evidence · build {info['build']}",
        "",
        (
            f"Combined {len(info['sources'])} detached studies. Compared {r['checks']} reference values "
            f"and found {sum(len(v) for v in r['review'].values())} changes requiring review."
        ),
        "",
    ]
    if r["review"]:
        return "\n".join(
            lines + ["Projections withheld. Inspect the review field in decisions.json.", ""]
        )
    z = r["longest"]
    if z["wins"]:
        lines.extend(
            [
                (
                    f"The longest contiguous victory segment ran from W{z['first']} through W{z['last']} "
                    f"({z['wins']} victories, {z['seconds'] / 60:.2f} battle minutes). Base HP "
                    f"{z['hp_in']} → {z['hp_out']}. Deaths {z['deaths']}. Previous waves include jumps."
                ),
                "",
            ]
        )
    lines.extend(
        [
            (
                "Training and equipment are supplied in the combat studies. The isolated W1200 test also "
                "supplies a forced recruitment opportunity at W1199. Read the individual guides for the "
                "actual interventions. The funded-spin trials use separate fixtures."
            ),
            "",
            "## Guaranteed target pairs",
            "",
            (
                "Keep the measured W41 setup, favorite access, donor, X2, budget and the eight cores for each plan. "
                "Divide the pairs required for each symbol by its measured rate and sum. This conditional "
                "model ignores other grants and never predicts a completion wave."
            ),
            "",
            "| Plan | Required A / D / W pairs | Spare A / D / W units | Nudge attempts | Blast attempts |",
            "|---|---:|---:|---:|---:|",
        ]
    )

    def symbols(counts):
        return " / ".join(str(counts[k]) for k in "ADW")

    def attempts(v):
        return f"{v:.1f}" if v is not None else "unresolved"

    for key, plan in r["pairs"].items():
        req = plan["requirements"]
        lines.append(
            f"| {key} | {symbols(plan['symbols'])} | {symbols(plan['leftover'])} | "
            f"{attempts(req['nudge']['attempts'])} | {attempts(req['blast']['attempts'])} |"
        )
    lines.extend(
        [
            "",
            "## What if the second bet required Spore?",
            "",
            (
                "Charge 100 gold on every setup, then 350 only on marked targets. Omit the corresponding "
                "unmarked rewards without simulating subsequent boards, credits, or roster changes."
            ),
            "",
            "| Target | Marked setups | All pairs | Kept pairs | Saved W41 gold | Forced units per 1,000 before → after |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for v in r["spending"]:
        lines.append(
            f"| {v['symbol']} | {v['qualified']}/{v['trials']} | {v['observed_pairs']} | {v['kept_pairs']} | "
            f"{v['saved_fraction']:.1%} | {v['original_per_1000_gold']:.3f} → {v['forced_per_1000_gold']:.3f} |"
        )
    lines.extend(
        [
            "",
            "## Single gatekeeper timing sensitivity",
            "",
            (
                "Use W1200 as the measured anchor. Assume a stationary damage rate before overtime, identical "
                "enemy and host mix, constant survival and contact, and four non-boss followers. Integrate "
                "the overtime multiplier through its ceiling. Renewal follows the 1.018 attack curve. "
                "Retention freezes attack. Pair surplus assumes Overlord 4 and Majesty 2 on newly recruited "
                "followers. Max levels assume both at 5. Future times are hypothetical."
            ),
            "",
        ]
    )
    if r["forecast"]:
        lines.extend(
            [
                "| Wave | Renewed (s) | Retained (s) | Renewed with pair surplus (s) | Renewed with max levels (s) |",
                "|---:|---:|---:|---:|---:|",
            ]
        )
        for v in r["forecast"]:
            lines.append(
                f"| {v['wave']} | {v['renewed_seconds']:,.1f} | {v['retained_seconds']:,.1f} | "
                f"{v['renewed_pairs_seconds']:,.1f} | {v['renewed_capped_levels_seconds']:,.1f} |"
            )
    else:
        lines.append("No timing estimate. The measured boss did not produce a qualifying victory.")
    lines.extend(
        [
            "",
            "## Reading the evidence",
            "",
            (
                "The coverage array in decisions.json is an upper bound on stun seconds supplied per battle second. "
                "It ignores missed rolls, target changes and travel. A value below one requires additional control. "
                "A value at or above one does not guarantee control. Trait differences are roster positions where "
                "matched recipes generated different promotion traits across launches."
            ),
            "",
        ]
    )
    for name, s in info["sources"].items():
        lines.append(f"* [{name}](../{s['folder']}/guide.md)")
    return "\n".join(lines + [""])


def destination(folder, meta):
    key = hashlib.sha256(json.dumps(meta, sort_keys=True).encode("utf8")).hexdigest()[:12]
    return folder / f"outlook-{meta['build']}-{key}"


def run(folder, verify=False):
    meta, d, imprints = inputs(folder)
    result = derive(d, imprints)
    target = destination(folder, meta)
    if verify and not target.exists():
        meta["analyzer"] = original_digest("outlook.py", meta["analyzer"])
        target = destination(folder, meta)
    with tempfile.TemporaryDirectory(dir=folder, prefix=".building-") as temp:
        new = Path(temp) / "outlook"
        new.mkdir()
        analyze.write(new / "manifest.json", meta)
        analyze.write(new / "decisions.json", result)
        (new / "guide.md").write_text(guide(meta, d, result), encoding="utf8", newline="\n")
        if result.get("forecast"):
            data = result["forecast"]
            with (new / "forecast.csv").open("w", encoding="utf8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(data)
        if target.is_dir() or verify:
            require(
                target.is_dir()
                and {v.name for v in target.iterdir()} == {p.name for p in new.iterdir()}
                and all((target / p.name).read_bytes() == p.read_bytes() for p in new.iterdir()),
                "No matching outlook or contents differ",
            )
        else:
            new.rename(target)
    print(target)
    print("Reference checks", result["checks"], "Review", sum(len(v) for v in result["review"].values()))
    return target


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, help="One matching set of the five studies and their catalogs")
    cli.add_argument("--verify", action="store_true")
    options = cli.parse_args()
    run(options.folder, options.verify)
