"""Estimate free-cell effects of replacing an A ban on W-directed X2 openings."""

from __future__ import annotations

import math
from collections import Counter

from autobound.catalog.analyze import require
from autobound.mechanics import rules


def direct(weights, ban, joker, forced):
    """Independent draws with W favored. Condition on the known placement of W and Joker cells."""
    fixed = {i - 1: s for i, s in forced}
    require(
        len(fixed) == len(forced)
        and all(0 <= i < 9 and s in ("W", "J") for i, s in fixed.items())
        and sum(s == "W" for s in fixed.values()) == 3
        and 0 <= joker < 1,
        "Unexpected fixed placement",
    )
    p = rules.prepared_weights(weights, favorite="W", banned=ban, joker=joker)
    q = joker + (1 - joker) * p["W"]
    a = (1 - joker) * p["A"]
    possible = [
        sum(i not in fixed for i in line)
        for line in rules.LINES
        if all(fixed.get(i) != "W" for i in line)
    ]
    # Each line must include at least one literal A. Overlapping lines add in expectation.
    expected = math.fsum((a + joker) ** k - joker**k for k in possible)
    return {"p_match": q, "p_direct": q ** (9 - len(fixed)), "expected_A_lines": expected}


def audit(run, windows, weights):
    out = []
    for row, t in zip(run["rows"], windows, strict=True):
        if not (t["attributed"] and t["doubled"] and t["target"] == "W" and t["position"] == 1):
            continue
        spin = row["spins"][0]
        old = t["named_ban"]
        equal = lighter = None
        if old == "A" and "12" in t["held"] and not spin.get("spore"):
            equal = next(
                (k for k in ("S", "H", "M") if k in spin["grid"] and weights[k] == weights[old]), None
            )
            if not equal:
                lighter = next(
                    (k for k in ("H", "M") if k in spin["grid"] and weights[k] < weights[old]), None
                )
        r = {
            "wave": t["wave"],
            "grid": spin["grid"],
            "actual_ban": old,
            "alternative": equal,
            "lighter_ban": lighter,
            "actual_first_board": spin["stages"][0]["code"],
            "actual_total_A": sum(u["symbol"] == "A" for u in spin["joined"]),
            "fixed": " ".join(str(i) + s for i, s in spin["forced"]),
            "joker_chance": t["joker_chance"],
            "W_crown_selected_this_spin": bool(spin.get("crown")),
            "p_direct_actual_ban": None,
            "p_direct_alternative": None,
            "alternative_A_lines": None,
            "p_direct_lighter": None,
            "lighter_A_lines": None,
        }
        if equal:
            cur, alt = [direct(weights, ban, t["joker_chance"], spin["forced"]) for ban in (old, equal)]
            require(
                math.isclose(cur["p_direct"], alt["p_direct"], rel_tol=1e-14)
                and cur["expected_A_lines"] == 0,
                "Ban weights no longer symmetric",
            )
            r.update(
                p_direct_actual_ban=cur["p_direct"],
                p_direct_alternative=alt["p_direct"],
                alternative_A_lines=alt["expected_A_lines"],
            )
        elif lighter:
            cur, alt = [direct(weights, ban, t["joker_chance"], spin["forced"]) for ban in (old, lighter)]
            require(alt["p_direct"] < cur["p_direct"], "Check lighter ban cost")
            r.update(
                p_direct_actual_ban=cur["p_direct"],
                p_direct_lighter=alt["p_direct"],
                lighter_A_lines=alt["expected_A_lines"],
            )
        out.append(r)
    observed = [p for p in out if p["actual_ban"] == "A"]
    candidates = [p for p in observed if p["alternative"]]
    partial = [p for p in observed if p["lighter_ban"]]
    summary = {
        "x2_from_reserve": len(out),
        "banned_A": len(observed),
        "same_weight_alternative": len(candidates),
        "lighter_only": len(partial),
        "no_S_H_M": sum(not set(p["grid"]).intersection("SHM") for p in observed),
        "expected_W_direct_lost_if_lighter": math.fsum(
            p["p_direct_actual_ban"] - p["p_direct_lighter"] for p in partial
        ),
        "expected_A_lines_if_lighter": math.fsum(p["lighter_A_lines"] for p in partial),
        "A_on_initial_board": sum("A" in p["actual_first_board"] for p in observed),
        "A_receipts_including_followups": sum(p["actual_total_A"] for p in observed),
        "choices": dict(sorted(Counter(p["alternative"] for p in candidates).items())),
        "expected_A_lines_on_alternatives": math.fsum(p["alternative_A_lines"] for p in candidates),
    }
    return summary, out
