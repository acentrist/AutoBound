"""Compare two accepted Stage 1 snapshots. Separate rule drift, sample drift and tool changes."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from itertools import zip_longest
import json
from math import hypot
from pathlib import Path
from statistics import NormalDist

import analyze
import formations
import query
import study


def distinct(a, b):
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


def short(value):
    if isinstance(value, (list, dict)):
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        if len(raw) > 300:
            return {"entries": len(value), "sha256": sha256(raw).hexdigest()}
    return value


def delta_summary(before, after):
    def indexed(obj):
        return {str(i): value for i, value in enumerate(obj)} if isinstance(obj, list) else obj
    changes = analyze.changes(indexed(before), indexed(after))
    return describe(changes)


def describe(changes):
    examples, totals = [], Counter()
    for row in changes:
        totals[row["op"]] += 1
        if len(examples) < 12:
            examples.append({k: short(v) for k, v in row.items()})
    return dict(count=sum(totals.values()), operations=dict(totals), examples=examples)


def group_drift(old, new):
    """Count changes among non-deterministic top-level rows. No claim about the reason."""
    if isinstance(old, list) and isinstance(new, list):
        keys = [str(i) for i, (a, b) in enumerate(zip_longest(old, new, fillvalue=object())) if a != b]
    elif isinstance(old, dict) and isinstance(new, dict):
        keys = distinct(old, new)
    else:
        keys = [""] if old != new else []
    return dict(changed_rows=len(keys), example_keys=keys[:12])


def contrast(a, b, tests=1):
    """Newcombe score interval for independent proportions (new minus old)."""
    if tests < 1:
        raise ValueError("At least one contrast is required")
    z = NormalDist().inv_cdf(1-0.025/tests)
    one = study.interval(a["count"], a["trials"], z)
    two = study.interval(b["count"], b["trials"], z)
    d = two["rate"]-one["rate"]
    lo = d - hypot(two["rate"]-two["low"], one["high"]-one["rate"])
    hi = d + hypot(two["high"]-two["rate"], one["rate"]-one["low"])
    return dict(old=one, new=two, difference=d, low=max(-1., lo), high=min(1., hi),
                outside_interval=lo > 0 or hi < 0)


def contrast_openers(old, new, same_lab, source="setup_trials"):
    left = old.load("lab", source)
    right = new.load("lab", source)
    common = sorted(left.keys() & right.keys())
    changed = [k for k in common if left[k]["config"] != right[k]["config"]]
    valid = [k for k in common if k not in changed]
    comparisons = {}
    if same_lab and old.meta["raw_sha256"] != new.meta["raw_sha256"]:
        def count(row):
            if source in ("session_trials", "funded_trials"):
                return dict(count=row["active"]["total"]+row["other"]["total"], trials=row["config"]["trials"])
            return dict(count=row["active"]["total"]+row["fallback"]["total"], trials=row["trials"])
        comparisons = {k: contrast(count(left[k]), count(right[k]), len(valid)) for k in valid}
    return dict(method="Independent binomial Newcombe score, 95% family level via Bonferroni. "
                       "A flag merits review. Runs are not guaranteed IID.",
                added=sorted(right.keys()-left.keys()), removed=sorted(left.keys()-right.keys()),
                changed_config=changed, tests=len(comparisons), results=comparisons,
                flags=[k for k, row in comparisons.items() if row["outside_interval"]])


def compare_fields(first, second, plans=False):
    """Descriptive paired outcomes only. A seed is an input, not an IID sample."""
    a, b = first["cases"], second["cases"]
    label = "plans" if plans else "teams"
    changed_teams = distinct(first[label], second[label])
    groups, totals, changed = {}, Counter(), []
    for key in sorted(a.keys() & b.keys()):
        if (key.rsplit("/", 1)[0] if plans else key.split("/")[0]) in changed_teams:
            continue
        left, right = ({row["seed"]:row for row in cases[key]} for cases in (a, b))
        common = sorted(left.keys() & right.keys())
        if left.keys() != right.keys():
            changed.append(key)
        tally, pairs = Counter(), []
        for seed in common:
            x, y = left[seed], right[seed]
            def actors(row):
                return [{k:v for k,v in unit.items() if k != "final"} for unit in row["allies"]]
            matched = formations.signature(x)==formations.signature(y)
            setup = actors(x)==actors(y)
            before, after = formations.result(x), formations.result(y)
            tally.update(paired=1, identical=int(x==y), same_allies=int(setup), same_spawns=int(matched),
                         same_inputs=int(matched and setup), same_rng_calls=int(x["randomCalls"]==y["randomCalls"]),
                         win_first=int(before=="victory"), win_second=int(after=="victory"),
                         outcome_changed=int(before!=after), outcome_changed_matched=int(
                             matched and setup and before!=after))
            if before != after:
                pairs.append(dict(seed=seed, before=before, after=after, allies=setup, spawns=matched))
        groups[key] = dict(counts=dict(tally), changed=pairs)
        totals.update(tally)
    return dict(method="Paired by group and seed. Matching requires equal actor setup, enemy base "
                       "stats, identities, hosts, elites and spawn clocks. Equal seeds may diverge.",
                teams_changed=changed_teams, added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()),
                changed_seeds=changed, totals=dict(totals), results=groups)


def compare_journeys(old, new):
    """Same nominal seeds identify repeated inputs, with no independence assumption."""
    a, b = [lib.load("lab", "road_samples") for lib in (old, new)]
    ca, cb = [lib.load("lab", "road_config") for lib in (old, new)]
    totals, scenarios = Counter(), {}
    for key in sorted(set(a) & set(b)):
        x, y = a[key], b[key]
        name = x["policy"]
        if ca.get(name) != cb.get(name) or any(x[k] != y[k] for k in (
                "first", "horizon", "profile", "map", "policy", "fixture", "seed")):
            totals["different_config"] += 1
            continue
        counts = dict(matched=1, identical_summary=int(x==y), terminal_changed=int(x["terminal"]!=y["terminal"]),
                      duration_changed=int(x["survived"]!=y["survived"]),
                      unobserved_end_first=int(not x["terminal"]), unobserved_end_second=int(not y["terminal"]),
                      through_40_first=int(x["first"]==1 and x["survived"]>=40),
                      through_40_second=int(y["first"]==1 and y["survived"]>=40),
                      prism_first=int(bool(x["new_prism"])), prism_second=int(bool(y["new_prism"])),
                      prism_changed=int(x["new_prism"]!=y["new_prism"]))
        if x["fixture"]=="from_start":
            totals.update(counts)
        g = scenarios.setdefault(name, dict(fixture=x["fixture"], totals=Counter(), seeds={}))
        g["totals"].update(counts)
        g["seeds"][str(x["seed"])] = {k:[x[k], y[k]] for k in (
            "survived", "terminal", "new_prism", "guaranteed", "paid_gold", "doors")}
    return dict(method="Nominal seeds, identical declared settings. Durations count waves survived up to the horizon. "
                       "Totals exclude the two artificial controls. Matched labels can still yield different draws.",
                totals=dict(totals), added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()),
                policies=scenarios)


def audit_contract(report):
    return {k: v for k, v in report.items() if k not in ("checks", "totals")} | {
        "groups": sorted(report["totals"])}


def compare(old, new):
    for lib in (old, new):
        lib.verify()
    scripts = distinct(old.meta["lab"], new.meta["lab"])
    parsers = distinct(old.meta["analyzer"], new.meta["analyzer"])
    loaders = ["observe.lua", "lovely.toml"]
    files = old.companion["files"], new.companion["files"]
    payload = ["Slotbound.exe", "Slotbound.dat", "love.dll", "lua51.dll"]

    def changed(names):
        return [k for k in names if files[0].get(k) != files[1].get(k)]

    definitions, rules, samples, variances, byte_only = {}, {}, {}, [], []
    observed = set(old.meta["observations"]) | set(new.meta["observations"])
    for source, field in [("catalog", "catalog_outputs"), ("lab", "files")]:
        before, after = old.meta[field], new.meta[field]
        for key in distinct(before, after):
            a = old.load(source, key) if key in before else None
            b = new.load(source, key) if key in after else None
            if source == "lab" and key == "audit" and a and b:
                # Iteration over actual sampled events can change the check counts.
                samples["checks_by_group"] = group_drift(a["totals"], b["totals"])
                a, b = (audit_contract(v) for v in (a, b))
                if a == b:
                    continue
            if source == "lab" and key in observed:
                result = group_drift(a, b)
                samples[key] = result
                continue
            if source == "catalog" and key == "module_tables":
                changes, variances = analyze.split_variations(old.load(source, "awakenings"),
                                                              new.load(source, "awakenings"),
                                                              list(analyze.changes(a, b)))
                result = describe(changes)
            else:
                result = delta_summary(a, b)
            if result["count"]:
                (definitions if source == "catalog" else rules)[key] = result
            elif key != "module_tables" or not variances:
                byte_only.append(source+"/"+key)

    def identity(lib):
        return {k: lib.meta[k] for k in ("steam_build", "version", "hotfix", "love", "luajit",
                                         "catalog", "catalog_sha256", "raw_sha256")} | {
            "snapshot": lib.folder.name, "checks": lib.load("lab", "audit")["checks"],
            "suites": len(lib.meta["files"])}
    eligible = not scripts and not changed(loaders) and "setup_trials" in old.meta["files"] and "setup_trials" in new.meta["files"]
    return dict(previous=identity(old), current=identity(new), lab_changed=scripts, analyzer_changed=parsers,
                game_changed=changed(payload), collector_changed=changed(loaders),
                inputs_same=old.meta["raw_sha256"] == new.meta["raw_sha256"],
                definitions=definitions, rule_outputs=rules,
                runtime_lookup_variations=variances, sampled_outputs=samples, byte_only=byte_only,
                journeys=compare_journeys(old, new)
                if eligible and all("road_samples" in lib.meta["files"] for lib in (old, new)) else None,
                rarity=compare_fields(old.load("lab", "grade_trials"), new.load("lab", "grade_trials"), plans=True)
                if eligible and all("grade_trials" in lib.meta["files"] for lib in (old, new)) else None,
                formations=compare_fields(old.load("lab","formations"), new.load("lab","formations"))
                if eligible and all("formations" in lib.meta["files"] for lib in (old, new)) else None,
                funded=contrast_openers(old, new, eligible, "funded_trials")
                if eligible and all("funded_trials" in lib.meta["files"] for lib in (old, new)) else None,
                sessions=contrast_openers(old, new, eligible, "session_trials")
                if eligible and all("session_trials" in lib.meta["files"] for lib in (old, new)) else None,
                openers=contrast_openers(old, new, eligible) if eligible else None)


def publish(old, new, destination):
    result = compare(query.Library(old), query.Library(new))
    data = (json.dumps(result, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2)+"\n").encode()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        with destination.open("xb") as f:
            f.write(data)
    elif destination.read_bytes() != data:
        raise FileExistsError(f"Choose a new path to preserve {destination}")
    print(destination)
    for field in ["definitions", "rule_outputs", "sampled_outputs", "runtime_lookup_variations",
                  "analyzer_changed", "lab_changed", "game_changed"]:
        print(field, len(result[field]))
    if result["openers"]:
        print("Component flags", result["openers"]["flags"])
    if result["funded"]:
        print("Funded flags", result["funded"]["flags"])
    if result["sessions"]:
        print("Session flags", result["sessions"]["flags"])
    if result["journeys"]:
        print("Journey outcomes", result["journeys"]["totals"])
    if result["rarity"]:
        print("Rarity outcomes", result["rarity"]["totals"])
    if result["formations"]:
        print("Field outcomes", result["formations"]["totals"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--require-stable", action="store_true", help="Fail on changed code, data or repeated inputs")
    args = parser.parse_args()
    report = publish(args.old, args.new, args.out)
    if args.require_stable and any(report[k] for k in (
            "inputs_same", "game_changed", "collector_changed", "analyzer_changed", "lab_changed",
            "definitions", "rule_outputs")):
        raise SystemExit(2)
