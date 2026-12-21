"""Separate the forced recruitment wave from the single measured gatekeeper."""

import csv
import itertools
import math

from autobound.catalog.analyze import require
from autobound.strategy import balance

DERIVED = {"training", "setup", "waves", "timeline", "ceiling", "audit"}


def normalized(q, catalog):
    training = balance.cost(q, catalog)
    require(
        q["intervention"] == {"wave": 1199, "hp": 1, "position": True, "heldStatus": True}
        and q["first"] == 1199
        and q["last"] == 1200
        and q["map"] == 42
        and q["seed"] == 217
        and len(q["stages"]) == 2,
        "Incorrect intervention metadata",
    )
    before, native = q["stages"]
    require(
        before.get("intervention") is True
        and "intervention" not in native
        and before["t"] <= 3000
        and q["frame_limit"] == 75800,
        "Unexpected assisted wave",
    )
    artificial, measured = balance.route_rows(q)
    require(
        artificial["outcome"] == "won"
        and artificial["outgoing"] == measured["incoming"]
        and measured["incoming"]
        and not measured["jump"],
        "No recruited cohort",
    )
    line = balance.array(q["timeline"])
    require(
        line
        and all(
            0 < r["tick"] <= native["t"]
            and 0 < r["seconds"] <= measured["seconds"] + 0.1
            and r["maxhp"] > 0
            for r in line
        ),
        "Missing gatekeeper timeline",
    )
    require(
        all(a["seconds"] < b["seconds"] and a["tick"] < b["tick"] for a, b in itertools.pairwise(line)),
        "Non-monotone gatekeeper clock",
    )
    cap = q.get("cap")
    require(cap == next((r for r in line if r["multiplier"] >= 1e9), None), "Unmatched ceiling receipt")
    expected = 60 + math.log(1e9) / math.log1p(0.06)
    checks = {
        "Four retained": len(measured["incoming"]) == 4,
        "No Timeless": all(r["stop"] == 0 for r in line),
        "One boss": len(measured["boss"]) == 1,
        "Stable max HP": all(r["maxhp"] == line[0]["maxhp"] for r in line),
        "Overtime": all(
            math.isclose(r["multiplier"], min(1e9, 1.06 ** max(0, r["seconds"] - 60)), rel_tol=1e-10)
            for r in line
        ),
        "Crossover": (abs(cap["seconds"] - expected) < 0.02 if cap else measured["seconds"] < expected),
    }
    changes = [k for k, ok in checks.items() if not ok]
    setup = {
        "intervention": q["intervention"],
        "retained": measured["incoming"],
        "followers": before["post"]["followers"],
        "seed": q["seed"],
        "map": q["map"],
    }
    ceiling = {
        "expected_start": expected,
        "observed": cap,
        "initial_hp": line[0]["maxhp"],
        "last_sample": line[-1],
        "fraction_remaining": cap["hp"] / cap["maxhp"] if cap else None,
        "seconds_after": measured["seconds"] - cap["seconds"] if cap else None,
    }
    return {
        "training": training,
        "setup": setup,
        "waves": {"gatekeeper": [measured]},
        "timeline": line,
        "ceiling": ceiling,
        "audit": {"checks": len(checks), "changed": len(changes), "review": changes},
    }


def table(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def guide(meta, d):
    q = d["waves"]["gatekeeper"][0]
    c = d["ceiling"]
    evidence = "The ceiling was not observed."
    if c["observed"]:
        evidence = (
            f"The damage multiplier first reached 1 billion at {c['observed']['seconds']:.3f} s. "
            f"The boss still had {c['fraction_remaining']:.2%} of max HP. "
            f"The observation continued for {c['seconds_after']:.2f} s after the cap."
        )
    return "\n".join(
        [
            f"# W1200 gatekeeper · Steam build {meta['steam_build']}",
            "",
            (
                "Supplied the reduced roster and gear. At W1199 the collector set enemy HP to one, held statuses and "
                "forced contact so the recruiter could take final hits. The W1199 result is excluded. "
                "The next admission uses the retained followers. At W1200 the recorder samples the game clock, "
                "enemy and multiplier without altering their values."
            ),
            "",
            (
                f"Observed {q['outcome']} in {q['seconds']:.2f} battle seconds, base HP {q['entry']} → {q['hp']}. "
                f"Incoming followers {len(q['incoming'])}. Ally hurt events {q['hits']}. "
                "A censored result stops at the update limit and does not count as a win."
            ),
            "",
            evidence,
            "",
            (
                "See timeline.csv for periodic samples and the first ceiling frame. See setup.json for the assisted "
                "recruitment and waves.json for the single measured wave. The equipment, recipients and followers "
                "are starting conditions. No continuous approach to this boss is implied."
            ),
            "",
        ]
    )
