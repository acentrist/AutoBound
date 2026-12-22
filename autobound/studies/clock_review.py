"""Keep all starts in a clock-rejected panel outside the certified expedition tree."""

import argparse
from itertools import combinations
from pathlib import Path

from autobound.campaign import expedition as game
from autobound.catalog.build import catalog_for
from autobound.core.records import digest, load, read_lines, require, write
from autobound.reports import evaluation, handoff, recruitment
from autobound.studies import private_study
from autobound.workspace import source_file

OUTPUTS = ("diagnostics.json",)


def legacy_outcome(path):
    """Keep the original exclusion report schema when campaign metrics grow."""
    columns = ("attempt", "policy", "label", "goal", "through", "perfect_151", "first_problem",
               "seraph", "first_D_order", "overlord", "first_recruit", "four_archers_with_earthquake",
               "four_archers_with_both", "end_dual_archers", "end_followers", "wait_for_earthquake",
               "longest_wait", "switches_before_recruit", "stun_spent", "stun_to_archer", "stun_new_archer",
               "stun_to_seraph", "stun_capped")
    row = recruitment.row(path)
    return {k: row[k] for k in columns}


def admission_mismatch(index, row):
    """Explain a stale index in the old observer without repairing or accepting it."""
    field = row["field"]
    w = row["wave"]
    leaving = [u for u in field if u.get("boss") and u.get("follower") and u.get("leaves") == w]
    if not leaving:
        return None
    current = [u for u in field if u not in leaving]
    ids = [u["id"] for u in current]
    require(len(leaving) == 1 and "entryIds" not in row and
                 game.admitted_field(row | dict(entryIds=ids)) == current,
                 "Different expiration pattern")
    actual = list(row["fighters"])
    require(len(actual) == row["start"]["count"] == len(ids) == row["pre"]["count"] - 1,
                 "Missing bodies beyond expired follower")
    require([u["id"] for u in actual] == [u["id"] for u in field[:-1]], "Unexpected identity mismatch")
    for u, a in zip(current, actual, strict=True):
        expected = "ENEMY_" + u["kind"] if u.get("follower") else u["symbol"]
        require(a["sym"] == expected and a.get("follower") == u.get("follower"),
                     "Cannot explain actor after expiration")
    return dict(run=index, wave=w, expired=leaving[0]["id"], kind=leaving[0]["kind"],
                recorded=[u["id"] for u in actual], expected=ids)


def analyze(folder):
    files, info, _ = private_study.load_capture(folder, "expedition")
    stage = folder / "capture"
    stream = stage / "mods/waves.jsonl"
    problems = []
    departures = []

    def observe(index, r):
        if r["pre"]["count"] != r["start"]["count"]:
            issue = admission_mismatch(index, r)
            require(issue is not None, "Unexplained entry count")
            departures.append(issue)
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
    require(problems, "A valid clock belongs in a regular archive")
    failures = []
    for i, run in enumerate(report["runs"], 1):
        audit = run["audit"]
        expired = [d for d in departures if d["run"] == i]
        require(audit["failed"] == len(audit["examples"]) == 3 * len(expired),
                     "Additional audit failure")
        for d in expired:
            prefix = f"{i}/W{d['wave']}/"
            issues = [x for x in audit["examples"] if x["at"].startswith(prefix)]
            paths = [x["at"].removeprefix(prefix) for x in issues]
            require(len(issues) == 3 and paths[0] == "bodies" and paths[2] == "entry/count"
                         and paths[1].startswith("actor") and paths[1].endswith("/follower")
                         and [x["suite"] for x in issues] == ["roster", "roster", "payments"],
                         "Unexpected expiration audit")
            failures.extend(issues)
    if failures:
        info.update(admission_discrepancies=departures, rejected_checks=failures)
    defs = catalog_for(files)["signature_queries"]
    grades = {tag: grade for series in defs.values() for grade, tag in series.items()}
    info.update(
        study="clock_review",
        stream=digest(stream),
        eligible_for_clear=False,
        rejected_panel=files["spec"],
        violations=problems,
    )
    attempts = []
    for x in read_lines(stream):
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
            legacy_outcome(a),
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
        plan = load(source_file(name + ".json"))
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
