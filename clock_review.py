"""Keep all starts in a clock-rejected panel outside the certified expedition tree."""

import argparse
from itertools import combinations
from pathlib import Path

import expedition as game
import evaluation
import handoff
import private_study
import recruitment
from expedition_store import write, load

OUTPUTS = ("diagnostics.json",)


def analyze(folder):
    files, info, _ = private_study.load_capture(folder, "expedition")
    stage = folder / "capture"
    stream = stage / "mods/waves.jsonl"
    problems = []

    def observe(index, r):
        try:
            game.fixed_clock(r)
        except ValueError as exc:
            if not str(exc).startswith("Battle clock drift on W"):
                raise
            t = r["event"]["duration"]
            problems.append(
                {
                    "run": index,
                    "wave": r["wave"],
                    "ticks": r["ticks"],
                    "duration": t,
                    "difference_in_updates": round(t * 60 / 0.95 - r["ticks"], 8),
                }
            )

    report, _, _ = game.review_stream(folder, observe)
    game.require(problems, "A valid clock belongs in a regular archive")
    game.require(
        not any(x["audit"]["failed"] for x in report["runs"]),
        "Additional audit failure",
    )
    defs = game.catalog_for(files)["signature_queries"]
    grades = {tag: grade for series in defs.values() for grade, tag in series.items()}
    info.update(
        study="clock_review",
        stream=game.digest(stream),
        eligible_for_clear=False,
        rejected_panel=files["spec"],
        violations=problems,
    )
    attempts = []
    for x in game.read_lines(stream):
        if x["kind"] == "begin":
            attempts.append(
                handoff.PathAudit(
                    private_study.identifier(info), report, x["run"], x["value"], grades
                )
            )
        elif x["kind"] == "wave":
            attempts[-1].append(x["value"])
    info["outcomes"] = [
        dict(
            recruitment.row(a),
            status=a.run["outcome"],
            waves=len(a.rows),
            hp=a.run["hp"],
            decision=a.fork,
            checks=a.run["audit"]["checks"],
        )
        for a in attempts
    ]
    info["pairs"] = [
        handoff.contrast(a, b)
        for a, b in combinations(attempts, 2)
        if a.arm and b.arm and a.cfg["label"] == b.cfg["label"]
    ]
    for name in ("pivot", "vanguard"):
        plan = load(game.HERE / (name + ".json"))
        if files["spec"] == plan["opening"]:
            declared = evaluation.verify_panel(plan, "opening", files, attempts)
            info["diagnostic_panel"] = evaluation.score(attempts, plan, declared)
    write(folder / OUTPUTS[0], info)
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    report = analyze(args.path)
    print(len(report["outcomes"]), "excluded starts,", len(report["violations"]), "clock discrepancies")
    if args.archive:
        print(private_study.archive(args.path, analyze, OUTPUTS))
