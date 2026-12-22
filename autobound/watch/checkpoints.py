"""Read only the private slot committed by a matching Watch journal."""
from __future__ import annotations

import hashlib
import re

from autobound.core.records import parse_line, require
from autobound.policy.roster_index import lua_value


def check_reference(ref, closed, hp):
    require(type(ref) is dict and type(ref.get("after")) is int and ref["after"] == closed > 0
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


def read_checkpoint(folder, ref, build):
    """Use the journal's exact filename and digest, ignoring uncommitted temporary files."""
    check_reference(ref, ref["after"], ref["hp"])
    path = folder.resolve(strict=True) / "mods" / f"checkpoint-{ref['after']}.json"
    require(path.is_file() and path.resolve() == path and path.stat().st_size == ref["bytes"],
            "Missing or truncated private checkpoint")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == ref["sha256"], "Private checkpoint digest mismatch")
    record = parse_line(data.decode("utf-8"))
    require(record["schema"] == 1 and record["build"] == build and record["stage"] == 1
            and record["endless"] is True and record["machine"] == "nudge" and record["after"] == ref["after"]
            and record["hp"] == ref["hp"] and isinstance(record["state"], dict)
            and isinstance(record["slot"], dict) and record["slot"], "Wrong private checkpoint")
    return record
