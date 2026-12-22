"""Evaluate admissible button presses on a visible Nudge board, without drawing RNG."""
from __future__ import annotations

from collections import Counter
from functools import cache
from pathlib import Path

from autobound.core.records import require
from autobound.mechanics.rules import evaluate, nudge, payout
from autobound.policy.menus import compile_menus, sources

FULL = 10_000
ORDINARY = "WASMDH"
SYMBOLS = set(ORDINARY + "J")


@cache
def nominal():
    return tuple(compile_menus(sources())[0]["weights"].items())


def moves(reverse=False, cycle=False):
    """All three columns for simple offline checks. A live caller supplies only the enabled buttons."""
    return [dict(col=col, direction=d, cycle=cycle)
            for col in range(1, 4) for d in ((1, -1) if reverse else (1,))]


def line_mask(grid):
    return sum(1 << (i - 1) for i in evaluate(grid)[0])


def reward_mask(col):
    """The integrated delivery path repays every win crossing the shifted reel."""
    require(col in (1, 2, 3), "Unknown reel")
    return 31 | (1 << (4 + col))


def incoming(view, action):
    """The Candle applies only to a downward draw on the marked reel."""
    x = action["col"]
    if action["cycle"]:
        return "wrap", (("J", FULL),)  # nudge() ignores this symbol on a cyclic move
    shown = view.get("preview")
    same = shown and x == shown["col"]
    if view.get("candle") == x and action["direction"] == 1:
        require(not same or shown["symbol"] == "J", "Conflicting Nudge observations")
        return "candle", (("J", FULL),)
    if same:
        return "preview", ((shown["symbol"], FULL),)
    return "nominal", nominal()


def key(action):
    return action["col"], -action["direction"], action["cycle"]


def validate(view):
    board = view["grid"]
    require(type(board) is str and len(board) == 9 and set(board) <= SYMBOLS, "Invalid board")
    require(view["target"] in set(ORDINARY), "Invalid target")
    for name in ("last", "battery", "crest", "pearl"):
        require(type(view.get(name, False)) is bool, "Expected a boolean for " + name)
    require("paid" not in view, "A prior paid mask is not the integrated Nudge payout")
    if view.get("candle") is not None:
        require(type(view["candle"]) is int and view["candle"] in (1, 2, 3), "Invalid Candle column")
    shown = view.get("preview")
    if shown is not None:
        require(type(shown["col"]) is int and shown["col"] in (1, 2, 3)
                and shown["symbol"] in SYMBOLS, "Invalid preview")
    seen = set()
    for a in view["actions"]:
        require(type(a["col"]) is int and a["col"] in (1, 2, 3)
                and type(a["direction"]) is int and a["direction"] in (1, -1)
                and type(a["cycle"]) is bool, "Invalid action")
        require(key(a) not in seen, "Repeated button")
        seen.add(key(a))
        incoming(view, a)


def score(view, move):
    """All expectations are integers in units of 1/10,000 per move."""
    board = view["grid"]
    mask = reward_mask(move["col"])
    target = view["target"]
    method, choices = incoming(view, move)
    direction = move["direction"]
    target_prism = prism = lines = matching = hit = 0
    for symbol, weight in choices:
        after = nudge(board, move["col"], direction, move["cycle"], symbol)
        wins, jackpot = evaluate(after)
        eligible = [s for i, s in wins.items() if mask & (1 << (i-1))]
        lines += weight * len(eligible)
        matching += weight * eligible.count(target)
        if eligible:
            hit += weight
        if jackpot:
            step = payout(after, mask)["prism"]
            if step:
                prism += weight
                if eligible[step-1] == target:
                    target_prism += weight
    out = board[move["col"] - 1 + (6 if direction == 1 else 0)]
    coins = 50 if view.get("pearl") and not move["cycle"] and out != "J" else 0
    # Target lines get a 50% bonus. Prefer the safer move on equal yield.
    rank = [target_prism, prism, 2 * lines + matching, hit, matching, coins]
    return dict(col=move["col"], direction=direction, cycle=move["cycle"],
                source=method, lines=lines, rank=rank)


def decide(view):
    validate(view)
    if evaluate(view["grid"])[1]:
        return dict(kind="skip", reason="jackpot")
    actions = sorted(view["actions"], key=key)
    if not actions:
        return dict(kind="skip", reason="unavailable")
    best = max((score(view, a) for a in actions), key=lambda a: a["rank"])
    _, prism, _, hit, matching, coins = best["rank"]
    if not hit and not coins:
        return dict(kind="skip", reason="empty")
    save = not (view.get("last") or prism or best["lines"] >= FULL or matching >= FULL // 2
                or view.get("battery") or view.get("crest") and hit == FULL)
    if save:
        return dict(kind="skip", reason="reserve")
    return dict(kind="nudge", **best)


def compare(path: Path):
    """Compare a single decision on identical boards. Never reconstruct a future game stream."""
    from autobound.policy.policy_replay import observations
    counts = Counter()
    example = None
    for event in observations(path):
        if event["kind"] != "wave":
            continue
        row = event["value"]
        for spin in row["spins"]:
            if not spin.get("reel"):
                continue
            counts["recorded"] += 1
            stages = spin["stages"]
            at = next(i for i, stage in enumerate(stages) if stage["phase"] == "nudge")
            require(at > 0, "Missing pre-Nudge board")
            grid = stages[at - 1]["code"]
            paid = {step["lineId"] for prior in stages[:at] for step in prior.get("steps") or []}
            received = stages[at]
            actual = [step["lineId"] for step in received.get("steps") or []]
            after = received["code"]
            mask = reward_mask(spin["reel"])
            expected = [i for i in evaluate(after)[0] if mask & (1 << (i - 1))]
            require(sorted(actual) == expected, "Integrated Nudge payout changed")
            require(received["award"] == payout(after, mask)["award"], "Integrated jackpot changed")
            require(sorted(x["line"] for x in received.get("calls") or []) == expected,
                    "Nudge line and delivery receipts differ")
            repeated = sum(i in paid for i in actual)
            counts["repaid_positions"] += int(repeated > 0)
            counts["repaid_lines"] += repeated
            counts["confirmed_lines"] += len(actual)
            if spin["direction"] != 1:
                counts["reverse_excluded"] += 1
                continue
            view = dict(grid=grid, target=row["target"], last=True, actions=moves())
            before = score(view, view["actions"][spin["reel"]-1])
            chosen = decide(view)
            counts["compared"] += 1
            if chosen["kind"] == "skip":
                counts["no_yield"] += 1
                continue
            counts["same_button" if chosen["col"] == before["col"] else "different_button"] += 1
            if chosen["rank"] > before["rank"]:
                counts["strict_gain"] += 1
                if example is None:
                    example = dict(run=event["run"], wave=row["wave"], grid=grid, target=view["target"],
                                   original=before, selected=chosen)
            for name, action in (("recorded", before), ("chosen", chosen)):
                counts[name + "_lines"] += action["lines"]
                counts[name + "_target"] += action["rank"][4]
                counts[name + "_prism"] += action["rank"][1]
    require(counts["compared"] > 0, "No recorded downward Nudges")
    return dict(scope="Downward positions only. Assume three enabled reels, nominal fills, final opportunity. "
                      "Yield sums in 1/10000 units exclude skips. No projection of wins.",
                counts=dict(counts), example=example)
