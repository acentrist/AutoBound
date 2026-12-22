"""Reconstruct private Stage 1 draw preparations from pre-start inputs.

Each attempt starts with the current state of the detached experiment.
There is no assumption that a launch label determines an entire run.
"""
from __future__ import annotations

from collections import Counter
from itertools import permutations
from math import floor

from autobound.mechanics.slots import forecast

EFFECTS = ("14", "15", "19", "23")
ORDER_LABELS = 32


def shuffle(draws):
    result = list(range(1, 10))
    for k in range(9, 1, -1):
        i = floor(k * next(draws))
        result[k-1], result[i] = result[i], result[k-1]
    return result


def placement(active, numbers):
    """Ordered active effects only. Golden is independent of the fixed cells."""
    if not set(active) <= set(EFFECTS) or len(set(active)) != len(active):
        raise ValueError("Use a distinct subset of 14, 15, 19, 23")
    size = 8 + sum(8 if k == "15" else 2 for k in active)
    if len(numbers) < size or any(not 0 <= x < 1 for x in numbers[:size]):
        raise ValueError("Missing uniform inputs for preparation")
    seq = iter(numbers)
    jokers, seal, gold = [], [], None
    for key in active:
        if key == "15":
            seal = shuffle(seq)[:3]
        else:
            row, col = floor(3 * next(seq)), floor(3 * next(seq))
            index = row*3 + col + 1
            if key == "23":
                gold = index
            else:
                jokers.append(index)
    fixed = forecast.allocate(jokers, seal, shuffle(seq))
    return dict(cells=fixed, gold=gold, randomCalls=size,
                collisions=sum(i != j for i, j in zip(fixed, seal+jokers, strict=True)),
                proposed=seal+jokers)


def arrangements():
    return [("+".join(p) or "none", p) for m in range(5) for p in permutations(EFFECTS, m)]


def order_view(source):
    counts = Counter()
    for name, order in arrangements():
        rows = source["cases"][name]
        counts["orders"] += 1
        for expected, raw in zip(source["labels"], rows, strict=True):
            z = placement(order, expected["rolls"])
            counts["tested"] += 1
            counts["resolved"] += z["collisions"]
            counts["with_collision"] += int(z["collisions"] > 0)
            counts["overlap"] += int(raw.get("gold") in raw["cells"])
            counts["gold"] += int("gold" in raw)
            counts["matched"] += int(z["cells"] == list(raw["cells"]) and z["gold"] == raw.get("gold")
                                     and z["randomCalls"] == raw["randomCalls"])
    return dict(counts)


def validate_order(c, raw):
    test = "draw_order"
    labels = raw["labels"]
    c.check(test, "labels", len(labels), ORDER_LABELS)
    c.check(test, "orders", sorted(raw["cases"]), sorted(k for k, _ in arrangements()))
    for i, r in enumerate(labels, 1):
        c.check(test, f"{i}/label", r["seed"], 672162+i*113)
        c.check(test, f"{i}/length", len(r["rolls"]), 30)
        c.check(test, f"{i}/uniform", all(0 <= v < 1 for v in r["rolls"]), True)
    for name, order in arrangements():
        for i, (r, case) in enumerate(zip(labels, raw["cases"][name], strict=True), 1):
            pred = placement(order, r["rolls"])
            at = f"{name}/{i}"
            c.fields(test, at, case, dict(seed=r["seed"], randomCalls=pred["randomCalls"], gold=pred["gold"]))
            c.check(test, at+"/cells", list(case["cells"]), pred["cells"])
            c.check(test, at+"/distinct", len(set(case["cells"])), len(pred["cells"]))
            if order == ("14", "15", "19", "23"):
                c.check(test, at+"/subset", placement(order[:3], r["rolls"])["cells"],
                        forecast.placement(r["rolls"][:20]))
