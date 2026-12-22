"""Read only the private slot committed by a matching Watch journal."""
from __future__ import annotations

import hashlib
import re

from autobound.core.records import load, parse_line, require
from autobound.policy.roster_index import lua_value


def check_reference(ref, closed, hp):
    require(type(ref) is dict and set(ref) == {"after", "hp", "bytes", "sha256"}
            and type(ref.get("after")) is int and ref["after"] == closed > 0
            and type(ref.get("hp")) is int and ref["hp"] == hp > 0
            and type(ref.get("bytes")) is int and 0 < ref["bytes"] <= 32 * 1024 * 1024
            and isinstance(ref.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", ref["sha256"]),
            "Invalid private checkpoint receipt")


def slot_literal(value):
    """Emit data literals. The captured slot can never supply executable Lua."""
    if not isinstance(value, dict):
        require(isinstance(value, (int, float, str)), "Unexpected private slot value")
        return lua_value(value)
    fields = []
    for k, v in sorted(value.items()):
        if k.startswith("##"):
            key = k[1:]
        elif k.startswith("#"):
            require(re.fullmatch(r"#(?:0|-?[1-9][0-9]{0,15})", k) and abs(int(k[1:])) < 2**53,
                    "Invalid private slot index")
            key = int(k[1:])
        else:
            key = k
        fields.append(f"[{lua_value(key)}]={slot_literal(v)}")
    return "{" + ",".join(fields) + "}"


def check_native(record):
    """Cross-check the game's Stage 1 schema against the post-battle observation."""
    try:
        save, state = record["slot"], record["state"]
        data, field = save["state"], state["field"]
        board, money = data["battlefield"], data["economy"]
        require(save["version"] == 1 and save["difficulty"] == 3 and save["stage"] == 1
                and save["wave"] == record["after"] + 1 and field["wave"] == record["after"]
                and data["machine"] == "nudge" and data["endless"]["seed"] == state["seed"]
                and board["baseHP"] == record["hp"] and type(field["pressure"]) is bool,
                "Private slot does not match the stage, map, machine or wave")
        for native, observed in (("coins", "gold"), ("jungsu", "essence"), ("freeSpinCredits", "credits"),
                                 ("spinsLeft", "spins")):
            require(type(money[native]) is int and money[native] == state[observed] >= 0,
                    "Private slot has different resources")
        grid = "".join(data["slot"]["grid"][f"#{i}"][f"#{j}"] for i in range(1, 4) for j in range(1, 4))
        require(grid.replace("Joker", "J") == state["grid"] and re.fullmatch("[WASMDHJ]{9}", state["grid"]),
                "Private slot has a different grid")
        units, detail = field["units"], state["detail"]
        require(type(units) is list and type(detail) is list and type(state["last"]) is int
                and len(units) == len(board["rosterUnits"]) == len(detail) > 0, "Invalid private roster")
        seen, locked = set(), set()
        for i, (unit, extra) in enumerate(zip(units, detail), 1):
            native = board["rosterUnits"][f"#{i}"]
            uid = unit["id"]
            require(type(uid) is int and uid not in seen and 0 < uid <= state["last"] < 2**53
                    and extra["locked"] is (native.get("absorbLocked") is True)
                    and bool(unit.get("follower")) == bool(native.get("isShadowMinion")), "Invalid private identity")
            seen.add(uid)
            if unit.get("follower"):
                require(native["kind"] == unit["kind"], "Wrong private follower")
            else:
                require((native["sym"], native["grade"], native["rank"], native["absorbLV"]) ==
                        (unit["symbol"], unit["grade"], unit["rank"], unit["level"]), "Wrong private character")
                if extra["locked"]:
                    locked.add(uid)
        owned = state["owned"]
        require((isinstance(owned, list) or owned == {}) and all(type(k) is int for k in owned)
                and len(owned) == len(set(owned)) and set(owned) <= locked, "Missing private lock ownership")
    except (AttributeError, KeyError, TypeError, IndexError) as exc:
        raise ValueError("Incomplete native Stage 1 checkpoint") from exc


def read_checkpoint(folder, ref, build):
    """Use the journal's exact filename and digest, ignoring uncommitted temporary files."""
    check_reference(ref, ref["after"], ref["hp"])
    path = folder.resolve(strict=True) / "mods" / f"checkpoint-{ref['after']}.json"
    require(path.is_file() and path.resolve() == path and path.stat().st_size == ref["bytes"],
            "Missing or truncated private checkpoint")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == ref["sha256"], "Private checkpoint digest mismatch")
    record = parse_line(data.decode("utf-8"))
    require(type(record) is dict and record.get("schema") == 1 and record["build"] == build and record["stage"] == 1
            and record["endless"] is True and record["machine"] == "nudge" and record["after"] == ref["after"]
            and record["hp"] == ref["hp"] and isinstance(record["state"], dict)
            and isinstance(record["slot"], dict) and record["slot"], "Wrong private checkpoint")
    check_native(record)
    return record


def latest(runs):
    """Default launches own runs/watch-*. Never look in the player's save folder."""
    candidates = []
    for path in runs.glob("watch-*/mods/checkpoint-*.json"):
        folder = path.parents[1]
        if (re.fullmatch(r"checkpoint-[1-9][0-9]*\.json", path.name)
                and path.is_file() and path.resolve() == path and (folder / "manifest.json").is_file()):
            candidates.append((path.stat().st_mtime_ns, folder))
    require(candidates, "No private checkpoint found. Start a fresh game with AutoBound.cmd.")
    return max(candidates)[1]


def continuation(folder, report, build, waves):
    """The last audit receipt selects a single private slot. Never resume a defeat."""
    require(report["reason"] in {"horizon", "blocked", "operator", "unsealed"}
            and not report.get("terminal") and not report.get("observed_losses"),
            "Cannot continue a finished or defeated run")
    ref = report.get("checkpoint")
    require(ref, "This session has no private checkpoint. Its journal cannot resume the game.")
    require(not waves or waves > ref["after"], "Choose a final wave later than the private checkpoint")
    manifest = load(folder / "manifest.json")
    require(manifest["mode"] == "watch" and manifest["options"]["build"] == build, "Wrong source session")
    saved = read_checkpoint(folder, ref, build)
    require(sorted(saved["state"]["owned"]) == report["checkpoint_owned"], "Private lock journal mismatch")
    return dict(ref=ref, game=manifest["game"], data=saved)
