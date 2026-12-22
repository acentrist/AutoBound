"""Inspect a single experimental W1 start with an explicitly selected battle clock."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from autobound.campaign.expedition import Review
from autobound.campaign.expedition_store import throughput
from autobound.catalog.build import catalog_for
from autobound.core.records import digest, read_lines, require, write
from autobound.studies import private_study as study
from autobound.studies.tempo import compiler_check, parse_speed

OUTPUTS = ("sprint.csv", "sprint.json")


def settings(files):
    require(
        files["study"] == "sprint" and "Sprint/clock.lua" in files,
        "Missing exploratory driver",
    )
    match = re.fullmatch(
        r"(hammer|seek):([1-9][0-9]{0,8}|0):([1-9][0-9]{0,3})", files["spec"]
    )
    require(
        match and int(match[3]) <= 1000,
        "Select one W1 start with Hammer or Seek and a 1–1000 horizon",
    )
    mode, rate = parse_speed(files["clock"])
    require(mode != "profile", "Use the tempo study for profiling")
    return {"policy": match[1], "label": int(match[2]), "waves": int(match[3])}, (
        mode,
        rate,
    )


def clock_row(r, speed):
    timed = r["timing"]
    probe = timed["probe"]
    compiler_check(probe)
    counter = probe["speed"]
    mode, rate = speed
    require(
        (probe["mode"], probe["rate"]) == speed and probe["ticks"] == r["ticks"],
        "Clock changed mid-run",
    )
    require(
        timed["combat"] > 0 and probe["wall"] >= timed["combat"], "Invalid combat timer"
    )
    require(counter["outer"] == r["ticks"], "Missing outer tick")
    duration = r["event"]["duration"]
    return {
        "wave": r["wave"],
        "won": r["event"]["victory"],
        "hp": r["final"]["hp"],
        "mode": mode,
        "rate": rate,
        "native_level": counter["selected"],
        "level_matched": counter["selected"] == (rate if mode == "native" else 1),
        "reads": probe["reads"] + probe["privateReads"],
        "steps_calls": counter["steps"],
        "ticks": r["ticks"],
        "inner_updates": counter["inner"],
        "battle_s": duration,
        "combat_wall_s": timed["combat"],
        "clock_x": duration / timed["combat"],
        "effective_dt": duration / r["ticks"],
        "spins_wall_s": timed["spin"],
        "draws_in_battle": r["calls"]["battle"] - r["calls"]["ready"],
        "deaths": r["event"]["allyDeaths"],
        "gap_enemy_ticks": sum(x["exposed"] for x in r["combat"]["foes"]),
    }


def analyze(folder):
    files, info, data = study.load_capture(folder, "sprint")
    cfg, speed = settings(files)
    require(
        data["clock"] == files["clock"] and data["experimental"] is True,
        "Unmarked timing experiment",
    )
    path = folder / "capture/mods/waves.jsonl"
    review = None
    rows = []
    done = False
    at = 0
    for event in read_lines(path):
        kind, v = event["kind"], event["value"]
        require(
            not done and event["run"] == 1 and event["at"] >= at,
            "Wrong sequence in sprint",
        )
        at = event["at"]
        if kind == "begin":
            require(
                not review
                and v["config"] == cfg
                and v["options"]["battleLimit"] == files["battle_limit"],
                "Wrong sprint conditions",
            )
            review = Review(1, v, catalog_for(files))
            continue
        require(review is not None, "No W1 initialization")
        if kind == "wave":
            review.wave(v)
            rows.append(clock_row(v, speed))
        elif kind == "first_hit":
            require(not review.signal, "Repeated first hit")
            review.signal = v
        elif kind == "end":
            require(v == data["result"] and "error" not in v, "Incomplete sprint")
            result = review.result(v, None)
            require(not result["audit"]["failed"], str(result["audit"]["examples"][:2]))
            done = True
        else:
            raise ValueError("Unresolved timing experiment at " + kind)
    require(done and rows, "Missing sprint completion")
    t = dict(
        review.time, duration=review.totals["simulated"], ticks=review.totals["ticks"]
    )
    info.update(
        experimental=True,
        eligible_for_clear=False,
        cfg=cfg,
        clock=files["clock"],
        stream=digest(path),
        waves=len(rows),
        wins=review.totals["wins"],
        hp=result["hp"],
        first_hit=review.first_hit,
        terminal=result["terminal"],
        checks=result["audit"]["checks"],
        native_levels_match=all(x["level_matched"] for x in rows),
        getter_reads=sum(x["reads"] for x in rows),
        inner_updates=sum(x["inner_updates"] for x in rows),
        throughput=throughput(t, result["elapsed"]),
    )
    with (folder / "sprint.csv").open("w", encoding="utf-8", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    write(folder / "sprint.json", info)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--archive", action="store_true")
    action.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.archive:
        print(study.archive(args.folder, analyze, OUTPUTS))
        return
    info = (
        study.replay(args.folder, analyze, OUTPUTS)
        if args.replay
        else analyze(args.folder)
    )
    print(
        f"Experimental {info['clock']}. {info['wins']}/{info['waves']} wins. "
        f"{info['throughput']['total_x']}x overall. HP {info['hp']}. Excluded from campaigns."
    )


if __name__ == "__main__":
    main()
