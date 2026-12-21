"""Check the W700 gate forecast on later victories from that exact start."""
from __future__ import annotations

import math
from statistics import median

from autobound.core.records import load, require
from autobound.reports.gate_forecast import predict
from autobound.strategy.balance import ramp_area, ramp_time
from autobound.workspace import source_file

PLAN = source_file("gate700.json")
ENTRY_REVIEW = 1200


def given_entry(history, clock, entry):
    """Estimate time conditional on the observed opponent and four admitted recruits."""
    if entry.get("entry") != 4 or not entry.get("max_hp") or not entry.get("follower_attack"):
        return None
    require(entry["max_hp"] > 0 and entry["follower_attack"] > 0, "Invalid observed gate power")
    factor = median(ramp_area(h["duration"], *clock) * h["follower_attack"] / h["max_hp"]
                    for h in history)
    return ramp_time(factor * entry["max_hp"] / entry["follower_attack"], *clock)


def compare(gates, plan, closed, partial=None):
    require(plan["revision"] == 1 and plan["model"] == "gate_forecast.predict", "Unknown gate model")
    observed = {x["wave"]: x for x in gates}
    require(len(observed) == len(gates) and max(observed, default=0) <= closed, "Invalid gate record")
    anchor = plan["through"]
    history = plan["gates"]
    require(len(history) == plan["window"] and history[-1]["wave"] == anchor, "Invalid calibration window")
    for expected in history:
        actual = observed.get(expected["wave"], {})
        require(all(actual.get(k) == v for k, v in expected.items()) and actual.get("win")
                and actual.get("entry") == 4, "Different W700 timing reference")
    start, rate, cap = plan["clock"]
    ceiling = start + math.log(cap) / math.log1p(rate)
    targets = plan["forecast"]
    require(targets == list(range(anchor+50, targets[-1]+1, 50)), "Discontinuous forecast")
    rows = []
    for wave in targets:
        p = predict(history, wave, plan)
        x = observed.get(wave, {})
        require(wave > closed or x, "Missing completed gate")
        duration = x.get("duration") if x.get("win") else None
        status = ("win" if duration else "defeat" if x else "partial" if wave == partial else "unreached")
        conditional = given_entry(history, plan["clock"], x)
        rows.append(dict(**p, state=status, observed=duration,
                         error=duration-p["renewed"] if duration else None,
                         entry_estimate=conditional,
                         entry_error=duration-conditional if duration and conditional else None,
                         entry_review="exploration" if wave <= ENTRY_REVIEW else "later",
                         observed_over_cap=duration > ceiling if duration else None,
                         above_limit=p["tick_budget"] > plan["battle_limit"], ticks=x.get("ticks"),
                         entry=x.get("entry"), oldest_age=x.get("stale"), newest_age=x.get("fresh"),
                         followers_to_hp=x.get("followers_to_hp"), paid_hits=x.get("paid_hits"),
                         control_gap=x.get("after_lock_gap")))
    scored = [x for x in rows if x["observed"]]
    matched = [x for x in scored if x["entry_error"] is not None and x["wave"] > ENTRY_REVIEW]
    return dict(anchor=anchor, ceiling=ceiling, limit=plan["battle_limit"], rows=rows, scored=len(scored),
                median_error=median(abs(x["error"]) for x in scored) if scored else None,
                matched_later=len(matched),
                original_later_median=median(abs(x["error"]) for x in matched) if matched else None,
                entry_later_median=median(abs(x["entry_error"]) for x in matched) if matched else None,
                expected_crossing=next((x["wave"] for x in rows if x["over_cap"]), None),
                observed_crossing=next((x["wave"] for x in scored if x["observed_over_cap"]), None),
                expected_limit=next((x["wave"] for x in rows if x["above_limit"]), None))


def for_panel(paths, build):
    plan = load(PLAN)
    hits = []
    for path in paths:
        if (path.cfg["policy"], path.cfg["label"], path.id.split("/")[1], str(build)) != (
                plan["policy"], plan["label"], str(plan["run"]), plan["build"]):
            continue
        if not any(g["wave"] == plan["through"] and g["duration"] == plan["gates"][-1]["duration"]
                   for g in path.gate_log):
            continue
        data = compare(path.gate_log, plan, len(path.rows), path.partial_wave)
        hits.append(dict(attempt=path.id, **data))
    require(len(hits) <= 1, "Duplicated W700 timing reference")
    return hits[0] if hits else None


def present(data, table):
    lines = ["## Endurance timing after W700", "",
             "The four won gatekeepers at W550, W600, W650 and W700 in " + data["attempt"]
             + " set the [forecast](../../../config/gate700.json) before W750. All later estimates use that same "
             "window. Four renewed followers are assumed. A loss, an incomplete battle and a gate never entered "
             "have no observed victory time.", ""]
    measured = [x for x in data["rows"] if x["observed"]]
    if measured:
        lines += table(["Gate", "W700 estimate (s)", "Given entry (s)", "Observed (s)", "W700 error (s)", "Followers", "Oldest age",
                        "Paid hits", "Control gap (updates)"],
                       [[x["wave"], round(x["renewed"], 2),
                         round(x["entry_estimate"], 2) if x["entry_estimate"] is not None else None,
                         round(x["observed"], 2), round(x["error"], 2),
                         x["entry"], x["oldest_age"], x["paid_hits"], x["control_gap"]] for x in measured])
        lines += ["", f"The median absolute error on {len(measured)} recorded wins was "
                  f"{data['median_error']:.2f} battle seconds. Error is observed time minus estimated time.", ""]
    crossing = data["observed_crossing"]
    result = (f"The first subsequent victory past that time was W{crossing}." if crossing else
              "No subsequent gate victory in this sample took that long.")
    lines += [f"The overtime curve reaches its ceiling after {data['ceiling']:.2f} battle seconds. "
              f"The first predicted crossing was W{data['expected_crossing']}. {result} "
              f"The model first exceeds {data['limit']:,} updates at W{data['expected_limit']}. "
              "It does not account for hit stops, changing hosts, contact or the mix of recruits. "
              "See [all scheduled gates](endurance_timing.csv) for the age of recruits, follower damage, "
              "time with attack control missing, actual update counts and unobserved targets.", ""]
    lines += ["The separate entry estimate uses the observed enemy maximum HP divided by the four "
              "followers' summed starting attack. It converts that ratio to seconds using the same four "
              "W550–700 battles and the integrated overtime curve. This calculation was chosen after W1200. "
              "Only later gates test it on new observations. Neither estimate uses the target battle's duration.", ""]
    if data["matched_later"]:
        lines += [f"Across {data['matched_later']} later wins with four followers, median absolute error was "
                  f"{data['original_later_median']:.2f} s using the original W700 forecast and "
                  f"{data['entry_later_median']:.2f} s using the observed field. "
                  "Only the original forecast can be made before the teams are known.", ""]
    return lines
