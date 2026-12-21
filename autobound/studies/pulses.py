"""Reconcile periodic damage with representable W1000 HP at three battle times."""

from __future__ import annotations

import argparse
import math
from collections import defaultdict
from pathlib import Path
from statistics import median

from autobound.core.records import digest, require, write, write_csv
from autobound.studies import effects, private_study
from autobound.workspace import source_file

TIMES = (0, 300, 416)
CASES = {f"{tag}/{time}": (tag, time) for tag in effects.VARIED for time in TIMES}
OUTPUTS = ("measurement.json", "ticks.csv", "summary.csv")
SOURCES = ("Strategy/00_setup.lua", "Effects/10_contact.lua", "Pulses/90_clock.lua")


def config(files):
    require(files["study"] == "pulses" and files["build"] == "27477013", "Unexpected build or study")
    require(not ({"spec", "clock"} & files.keys()) and
            not any(k.startswith(("Expedition/", "Tempo/", "Sprint/", "Clock/")) for k in files),
            "Supplied time is only for isolated contacts")
    for key in SOURCES:
        require(files.get(key) == digest(source_file(key)), "Changed contact source " + key)
    return len(CASES)


def indexed(events, ticks):
    groups = defaultdict(list)
    for e in events:
        require(1 <= e["tick"] <= ticks and math.isfinite(e["n"]) and e["n"] > 0, "Bad damage event")
        groups[e["tick"]].append(e)
    return groups


def classify(r, tag):
    """Use the same identification as the ATK/HP contrasts. Ignore overlapping hits."""
    amount, count = effects.pulse(r, tag)
    inputs, defended, hits = (indexed(r[k], r["ticks"]) for k in ("inputs", "defended", "hits"))
    remaining = r["boss"]["hp"]
    rows = []
    last = seen = 0
    for x in r["transactions"]:
        i = x["tick"]
        require(last < i <= r["ticks"] and remaining == x["before"] and x["after"] > 0,
                "Missing HP transaction")
        last = i
        remaining = x["after"]
        require(x["loss"] == float(x["before"]) - float(remaining), "Inconsistent HP delta")
        a, b, c = inputs.pop(i, []), defended.pop(i, []), hits.pop(i, [])
        require(len(a) == x["ni"] and len(c) == x["nh"], "Missing hit record")
        seen += sum(event["n"] == amount for event in a)
        if len(a) != 1 or a[0]["n"] != amount:
            continue
        require(len(b) <= 1 and len(c) <= 1, "Unpaired defense or hit")
        event = a[0]
        t = event["time"]
        mult = min(1e9, 1.06 ** max(0, t - 60))
        require(r["entry"] <= t <= r["exit"] and math.isclose(event["mult"], mult, rel_tol=1e-8),
                "Unexpected overtime")
        rows.append(dict(tag=tag, entry=r["entry"], tick=i, seconds=t, mult=event["mult"],
                         raw=amount, defended=b[0]["n"] if b else None, hit=c[0]["n"] if c else None,
                         before=x["before"], after=remaining, lost=x["loss"],
                         ulp=math.ulp(x["before"]), share=x["loss"]/r["boss"]["maxhp"],
                         loss_per_scaled_input=x["loss"]/amount/event["mult"]))
    require(remaining == r["final"] and not inputs and not defended and not hits, "Unreconciled damage")
    require(seen == count and len(rows) >= 2, "Ambiguous or missing pulse")
    return rows, count


def validate(raw):
    require(set(raw) == set(CASES), "Incomplete time series")
    output, details = [], []
    base = raw["W06/0"]["boss"]
    require(base["isBoss"] and base["hp"] == base["maxhp"] > 1e19, "Missing natural gate HP")
    for key, (tag, t) in CASES.items():
        r = raw[key]
        actor = tag if tag.startswith(("W", "S")) else "W09"
        require((r["owner"], r["tag"], r["wave"], r["entry"], r["ticks"], r["atk"])
                == (actor, tag, 1000, t, 520, 1000), "Changed contact " + key)
        require(r["boss"] == base, "Unmatched gatekeeper " + key)
        require(math.isclose(r["scale"], 1.036**-850, rel_tol=1e-10), "Changed poison factor")
        rows, total = classify(r, tag)
        details.extend(rows)
        output.append(dict(tag=tag, entry=t, max_hp=base["hp"], total=total, isolated=len(rows),
                           raw=rows[0]["raw"], first_mult=rows[0]["mult"], last_mult=rows[-1]["mult"],
                           first_defended=rows[0]["defended"], first_hit=rows[0]["hit"],
                           first_loss=rows[0]["lost"], median_loss=median(x["lost"] for x in rows),
                           median_ratio=median(x["loss_per_scaled_input"] for x in rows),
                           zero=sum(x["lost"] == 0 for x in rows),
                           median_fraction=median(x["share"] for x in rows)))
    return output, details


def analyze(folder):
    files, info, data = private_study.load_capture(folder, "pulses")
    config(files)
    summary, events = validate(data)
    info.update(eligible_for_clear=False, summary=summary, target=data["W06/0"]["boss"])
    write(folder / OUTPUTS[0], info)
    write_csv(folder / OUTPUTS[1], events)
    write_csv(folder / OUTPUTS[2], summary)
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    print(len(analyze(args.path)["summary"]), "periodic damage contacts")
    if args.archive:
        print(private_study.archive(args.path, analyze, OUTPUTS))
