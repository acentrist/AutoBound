"""Measure battle clock pauses in isolated skill and cooldown controls."""

import argparse
import math
from pathlib import Path

from autobound.campaign import battle_clock
from autobound.core.records import digest, require, write, write_csv
from autobound.studies import private_study as study
from autobound.workspace import source_file

SKILLS = dict(W09="flash_barrage", H01="crushing_slam", axe="blood_price",
              H02="blood_rampage", paladin="condemning_strike",
              D05="judgments_radiance", M09="prophetic_mirror",
              savage="assault_strike", H04="frenzied_assault")
ARMS = {f"{w}/{unit}/{mode}": (w, unit, mode == "muted")
        for w in (1, 1000) for unit in SKILLS for mode in ("active", "muted")}
OUTPUTS = ("pauses.json", "pauses.csv")


def config(files):
    require(files["study"] == "pauses" and files["build"] == "27477013"
            and not ({"spec", "clock"} & files.keys()), "Wrong clock study")
    for key in ("Strategy/00_setup.lua", "Pauses/90_contact.lua"):
        require(files[key] == digest(source_file(key)), "Changed timing arm at " + key)
    require(not any(key.startswith(("Expedition/", "Tempo/", "Sprint/")) for key in files),
            "Mixed experiments")
    return len(ARMS)


def validate(data):
    require(set(data) == set(ARMS), "Missing clock controls")
    rows = []
    for name, (wave, unit, muted) in ARMS.items():
        r = data[name]
        require("error" not in r, str(r.get("error")))
        require((r["wave"], r["actor"], r["muted"]) == (wave, unit, muted) and
                r["skill"] == SKILLS[unit] and r["ticks"] == 700, "Changed subject " + name)
        require(not r["other"], "Nonstandard time advance " + name)
        require(not muted or not r["starts"], "Unexpected cast in control " + name)
        spans = []
        last = 0
        for s in r["stalls"]:
            require(last < s["first"] <= s["last"] <= r["ticks"], "Pause order")
            length = s["last"] - s["first"] + 1
            require(length == len(s["frames"]), "Missing stopped frames")
            frames = [f.get("hitStopT", {}) for f in s["frames"]]
            require(all(set(f) >= {"before", "after"} for f in frames), "Missing hit stop timer")
            battle_clock.pause({"frames": frames}, length)
            expected = r["entry"] + (s["first"] - 1 - sum(spans)) * .95 / 60
            require(math.isclose(expected, s["clock"], abs_tol=1e-8), "Pause offset drift")
            spans.append(length)
            last = s["last"]
        duration = r["exit"] - r["entry"]
        require(math.isclose(duration, (r["ticks"]-sum(spans))*.95/60, abs_tol=1e-8),
                "Clock does not reconcile")
        rows.append(dict(condition=name, wave=wave, actor=unit, skill=r["skill"], muted=muted,
                         starts=len(r["starts"]), hits=len(r["hits"]), intervals=len(spans),
                         lengths=" ".join(map(str, spans)), paused=sum(spans),
                         steps=r["ticks"], seconds=round(duration, 8)))
    return rows


def analyze(folder):
    files, info, data = study.load_capture(folder, "pauses")
    config(files)
    rows = validate(data)
    info.update(eligible_for_clear=False, fixed_input=1/60, observations=rows, contacts=data)
    write(folder / OUTPUTS[0], info)
    write_csv(folder / OUTPUTS[1], rows)
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    report = analyze(args.path)
    print(len(report["observations"]), "contacts")
    if args.archive:
        print(study.archive(args.path, analyze, OUTPUTS))
