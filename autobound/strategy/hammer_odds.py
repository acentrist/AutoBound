"""Controlled offer calculations for the first few Hammer of Fate opportunities."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from autobound.core.records import parse_line, require
from autobound.mechanics.economy import offers


def pool_for(cores):
    """Reference Blast deal, outside the Merc and Echo Shell options."""
    return {k: v["rarity"] for k, v in cores.items()
            if k not in ("10", "32") and v.get("machine", "blast") == "blast"}


def probability(pool, order, boosted=True, guarantee=2):
    weights = offers.band(order)
    first = offers.band(order, guaranteed=order <= guarantee)
    return 1 - offers.distribution(pool, ["26"], weights, boosted=("26", "15") if boosted else (),
                                    first=first)[0]


def reach(draw_probability, hands):
    if not 0 <= draw_probability <= 1 or not isinstance(hands, int) or hands < 0:
        raise ValueError("Invalid opportunity count")
    return 1 - (1 - draw_probability) ** hands


def redraw_comparison(p, q, retries=2):
    """The initial hand already missed. Compare using all free retries now vs saving them.

    Let s be the chance of reaching the following hand if no Hammer was found.
    Assume this is the same in both arms. Solving
        a + (1-a)*s*q = s*b
    yields the minimum s at which postponing can increase the acquisition rate.
    """
    a = reach(p, retries)
    b = reach(q, retries + 1)
    denominator = b - (1 - a) * q
    return dict(now=a + (1-a)*q, wait=b, break_even=a / denominator if denominator > 0 else None)


def opportunities(initial, free, ceiling=12):
    if min(initial, free, ceiling) < 0:
        raise ValueError("Negative budget")
    remaining, spent = initial, 0
    for turn in range(1, 12):
        price = 0 if turn <= free else turn
        if price > remaining or spent + price > ceiling:
            return turn, spent
        remaining -= price
        spent += price
    return 12, spent


def reference(cores):
    pool = pool_for(cores)
    require(cores["26"]["key"] == "HammerOfFate" and cores["26"]["rarity"] == "R",
            "Recheck the Hammer definition")
    result = []
    for i in range(1, 9):
        p = probability(pool, i)
        row = dict(choice=i, ordinary=probability(pool, i, False), boosted=p,
                   three_hands=reach(p, 3), four_hands=reach(p, 4))
        for free in (0,2):
            for funds in (0,3,6):
                k = f"free{free}_essence{funds}"
                attempts, spent = opportunities(funds, free)
                row[k+"_hands"] = attempts
                row[k+"_spent"] = spent
                row[k+"_chance"] = reach(p, attempts)
        result.append(row)
    return result, redraw_comparison(result[0]["boosted"], result[1]["boosted"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--catalog", type=Path, required=True)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    result, comparison = reference(parse_line((args.catalog / "cores.json").read_text(encoding="utf-8")))
    for row in result:
        print(row["choice"], " ".join(f"{row[k]:.2%}" for k in ("ordinary","boosted","three_hands","four_hands")))
    print("Two free redraws after missing the first hand", comparison)
    if args.output:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        with args.output.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(result[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(result)


if __name__ == "__main__":
    main()
