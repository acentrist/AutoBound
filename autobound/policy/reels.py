"""Audit Hammer of Fate stops and compare alternative plans on the same strips."""
from __future__ import annotations

import argparse
import itertools
import json
from collections import Counter
from pathlib import Path

from autobound.core.records import require
from autobound.mechanics.rules import evaluate
from autobound.policy import nudge
from autobound.policy.menus import MENU_FILES, check_menus
from autobound.policy.policy_replay import LIBRARY, Lua, observations
from autobound.policy.stage1 import FIRST_STABLE_STOP, STRIP_LENGTH
from autobound.workspace import source_file

DIRECT = dict(D=3, A=2, W=2, S=1, M=1, H=1)


def render(strips, stops):
    """Read the three circular windows in screen order, without a random generator."""
    require(len(strips) == len(stops) == 3 and all(len(s) == STRIP_LENGTH for s in strips), "Unexpected strip shape")
    require(all(type(i) is int and 1 <= i <= STRIP_LENGTH for i in stops), "Unexpected reel stop")
    return "".join(s[(i - 1 + row) % STRIP_LENGTH] for row in range(3) for s, i in zip(strips, stops))


def rank(view, stops):
    """Independent score using actual lines and every available one-step Nudge."""
    grid = render(view["strips"], stops)
    wins, whole = evaluate(grid)
    target = view["target"]
    owner = next(iter(set(grid) - {"J"}), None) if whole else None
    direct = (4 if owner == target else DIRECT[owner]) if owner else 0
    assist = 0
    if not whole and view.get("actions"):
        # A single shift changes only one perimeter mismatch in a potential jackpot.
        if sum(x not in (target, "J") for x in grid) == 1:
            selected = nudge.decide(dict(view, grid=grid, last=True))
            if selected["kind"] == "nudge":
                assist = selected["rank"][0]
    lines = list(wins.values()).count(owner or target)
    value = [direct, assist, lines, min(stops), sum(stops), *stops]
    return dict(stops=list(stops), intent=grid, direct=direct, assist=assist,
                symbol=owner or target, lines=lines, rank=value)


def enumerate_stops(view):
    """Full product, used as an independent reference on bounded windows in the tests."""
    fixed = view.get("fixed", [None] * 3)
    latest = view.get("latest", [STRIP_LENGTH] * 3)
    domains = [[x] if x else range(FIRST_STABLE_STOP, top + 1) for x, top in zip(fixed, latest)]
    choices = (rank(view, stops) for stops in itertools.product(*domains))
    return max(choices, key=lambda plan: plan["rank"])


def prepare(lua):
    check_menus()
    lua.execute("Expedition={}\nmath.random=function() error('Random choice') end")
    for name in MENU_FILES:
        lua.execute(source_file(name).read_text(encoding="utf8"), b"@" + name.encode("ascii"))
    # The production policy returns a table. Keep the result bridge outside the policy.
    lua.execute("""
    function stripResult(v)
       local p=Expedition.pilot.hammer(v)
       return string.format('["%s","%s",[%s]]',p.symbol,p.intent,table.concat(p.rank,","))
    end
    """)


def decide(lua, view):
    symbol, grid, order = lua.read_json("stripResult", view)
    positions = order[-3:]
    out = rank(view, positions)
    require(symbol == out["symbol"] and grid == out["intent"] and order == out["rank"],
            "Reel planner and independent outcome disagree")
    return out


def audit(rows, lua):
    """Counterfactuals cover the opening strip snapshot only, before the game applies any refresh."""
    c = Counter()
    for x in rows:
        h = x["hammer"]
        actual = x["reveal"]
        old = h["stops"]
        require(render(h["strips"], old) == h["intent"], "Invalid historical intent")
        require([z["stop"] for z in h["actual"]] == old, "Actual stops differ from the requests")
        for col, index in enumerate(old):
            region = "late" if index < FIRST_STABLE_STOP else "stable"
            c[region + "_columns"] += 1
            c[region + "_changes"] += int(actual[col::3] != h["intent"][col::3])
        view = dict(target=x["target"], strips=h["strips"], actions=nudge.moves() if x["down"] else [])
        proposed = decide(lua, view)
        require(min(proposed["stops"]) >= FIRST_STABLE_STOP, "Proposed a late stop")
        c["spins"] += 1
        c["different_reveal"] += int(h["intent"] != actual)
        c["different_plan"] += int(old != proposed["stops"])
        c["observed_direct"] += int(evaluate(actual)[1] and actual != "J"*9)
        c["observed_target"] += int(set(actual) - {"J"} == {x["target"]})
        baseline = rank(view, old)
        safe = decide(lua, dict(view, actions=[]))
        for key, p in (("original", baseline), ("stable", rank(view, safe["stops"])), ("new", proposed)):
            c[key + "_direct"] += int(p["direct"] > 0)
            c[key + "_target"] += int(p["direct"] == 4)
            c[key + "_assist_basis_points"] += p["assist"]
            c[key + "_lines"] += p["lines"]
            c[key + "_last_shift"] += STRIP_LENGTH - min(p["stops"])
    require(c["spins"] > 0, "No Hammer records")
    return dict(scope="Same initial strips. Downward Nudge on compatible machines only, with nominal fills. "
                      "No preview, Candle, reverse, charge, refreshed symbols, timing or survival forecast.",
                counts=dict(c))


def records(folder):
    machines = {}
    for event in observations(folder):
        if event["kind"] == "begin":
            machine = event["value"]["machine"]
            require(machine in ("blast", "nudge"), "Unknown machine")
            machines[event["run"]] = machine
        if event["kind"] != "wave":
            continue
        row = event["value"]
        for s in row["spins"]:
            if "hammer" in s:
                yield dict(hammer=s["hammer"], reveal=s["stages"][0]["code"], target=row["target"],
                           down=machines[event["run"]] == "nudge")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="An expedition archive or captured prefix")
    parser.add_argument("--lua", type=Path, default=LIBRARY)
    args = parser.parse_args()
    with Lua(args.lua) as lua:
        prepare(lua)
        print(json.dumps(audit(records(args.folder), lua), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
