"""Separate the W1000 milestone from later outcomes of the same Stage 1 start."""
from autobound.core.records import require


def ending(run):
    """Classify only the sealed end record. Do not publish traceback paths."""
    if run["outcome"] == "unresolved":
        reason = run.get("error", "").split("\n", 1)[0].casefold()
        if "cancelled by operator" in reason:
            return "operator stop"
        if any(key in reason for key in ("tick limit", "timed out", "timeout", "battle limit")):
            return "time limit"
        return "unresolved"
    if run["outcome"] == "defeat":
        return "defeat"
    require(run["outcome"] in {"clear", "horizon"}, "Unreviewed attempt status")
    return "scheduled horizon"


def summary(path):
    """Count a loss even if a later heal restores all seven HP."""
    run, rows = path.run, path.rows
    require(run["waves"] == len(rows) == len(path.times), "Unmatched completed wave count")
    require(not run["audit"]["failed"], "Invalid expedition")
    require(all(r["wave"] == i for i, r in enumerate(rows, 1)), "Non-contiguous prefix")
    require(all(b >= a for a, b in zip([0, *path.times], [*path.times, run["elapsed"]])),
            "Inconsistent wave timing")
    last = next((r["wave"] for r in reversed(rows) if r["win"]), 0)
    streak = next((r["wave"] - 1 for r in rows if not r["win"]), len(rows))
    pristine = next((r["wave"] - 1 for r in rows if r["lost"] or not r["win"]), len(rows))
    clear = run["continuous_clear"]
    perfect = clear and run["all_waves_won"] and run["clean_clear"]
    require(not clear or len(rows) >= 1000 and rows[999]["win"] and rows[999]["hp"] > 0,
            "Missing W1000 victory")
    require(not perfect or pristine >= 1000, "Perfect mark disagrees with the HP or victory log")
    return dict(attempt=path.id, policy=path.cfg["policy"], label=path.cfg["label"],
                horizon=path.cfg["waves"], closed=len(rows), last_victory=last,
                consecutive_wins=streak, consecutive_undamaged=pristine,
                first_1000="perfect" if perfect else "clear" if clear else "unverified",
                shield_1000=sum(r["shield"] for r in rows[:1000]) if clear else None,
                combat_1000=sum(r["combat"] for r in rows[:1000]) if clear else None,
                clock_1000=sum(r["duration"] for r in rows[:1000]) if clear else None,
                mark_1000=path.times[999] if clear else None,
                mark_final=path.times[-1] if rows else None, elapsed=run["elapsed"],
                last_hp=rows[-1]["hp"] if rows else None,
                partial=path.partial_wave, final=ending(run), outcome=run["outcome"])


def present(items, table, elapsed):
    lines = ["## W1000 and later outcomes", "",
             "The first 1,000 completed battles and the final stop are evaluated separately. "
             "An unresolved battle never advances the closed wave count. Consecutive victories start at W1. "
             "The undamaged streak also ends on any base HP loss, including a loss followed by healing.", ""]
    lines.extend(table(["Policy and draw", "Goal", "W1000", "Closed", "Last win", "Win streak", "Undamaged",
                        "HP", "Partial wave", "End"],
                       [[f"{x['policy']} {x['label']}", x["horizon"], x["first_1000"], x["closed"], x["last_victory"],
                         x["consecutive_wins"], x["consecutive_undamaged"], x["last_hp"], x["partial"], x["final"]]
                        for x in items]))
    reached = [x for x in items if x["mark_1000"]]
    if reached:
        lines.extend(["", "### Same interval from W1 through W1000", ""])
        lines.extend(table(["Policy and draw", "Battle clock", "Combat wall", "Elapsed", "Speed", "Shields"],
                           [[f"{x['policy']} {x['label']}", elapsed(x["clock_1000"]), elapsed(x["combat_1000"]),
                             elapsed(x["mark_1000"]), f"{x['clock_1000']/x['mark_1000']:.2f}×", x["shield_1000"]]
                            for x in reached]))
    lines.extend(["", "Elapsed time uses the timestamp immediately before writing the W1000 record. "
                  "The [distance table](distance.csv) also gives the last complete record and the full attempt time. "
                  "Each row is a distinct start. Different draws, teams and computer load can all affect speed.", ""])
    return lines
