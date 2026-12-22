"""Run only checked-in Lua decisions against earlier observations, offline."""
from __future__ import annotations

import argparse
import ctypes as ct
import gzip
import json
from collections import Counter
from pathlib import Path

from autobound.campaign import expedition_store as store
from autobound.catalog.build import catalog_for
from autobound.core.records import digest, load, packed, parse_line, read_lines, require
from autobound.workspace import PROJECT, source_file

LIBRARY = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Slotbound\lua51.dll")
POLICY = ("Expedition/20_policy.lua", "Expedition/22_choices.lua", "Expedition/24_hammer.lua")
AUDITOR = "Replay/verify.lua"
PRIORITIES = "Pivot/25_priorities.lua"
ENDURANCE = "Endurance/10_policy.lua"
LONG_POLICY = ("Endurance/05_orders.lua", ENDURANCE, "Endurance/15_prompts.lua")
VANGUARD = ("Roster/10_transfer.lua", "Roster/20_field.lua", "Roster/30_plan.lua", "Roster/35_choices.lua")
POLICIES = {"hammer", "seek", "keep", "absorb", "seekkeep", "seekabsorb", "vanguard", "pivot", "vanguardpivot", "endurance"}


class Lua:
    """A separate LuaJIT state. Data is pushed as values and never parsed as Lua."""

    def __init__(self, library=LIBRARY):
        path = Path(library).resolve(strict=True)
        known = {load(x)["files"]["lua51.dll"] for x in (PROJECT / "output").glob("build-*/manifest.json")}
        require(digest(path) in known, "LuaJIT version unknown to this checkout")
        d = self.dll = ct.CDLL(str(path))
        p, i, s, size = ct.c_void_p, ct.c_int, ct.c_char_p, ct.c_size_t
        for name, restype, argtypes in (
            ("luaL_newstate", p, ()), ("luaL_openlibs", None, (p,)), ("lua_close", None, (p,)),
            ("lua_settop", None, (p, i)), ("lua_tolstring", s, (p, i, ct.POINTER(size))),
            ("lua_pushnil", None, (p,)), ("lua_pushboolean", None, (p, i)),
            ("lua_pushnumber", None, (p, ct.c_double)), ("lua_pushlstring", None, (p, s, size)),
            ("lua_createtable", None, (p, i, i)), ("lua_settable", None, (p, i)),
            ("lua_rawseti", None, (p, i, i)), ("lua_checkstack", i, (p, i)),
            ("lua_getfield", None, (p, i, s)), ("lua_pcall", i, (p, i, i, i)),
            ("luaL_loadbuffer", i, (p, s, size, s)),
        ):
            f = getattr(d, name)
            f.argtypes = argtypes
            f.restype = restype
        self.state = d.luaL_newstate()
        if not self.state:
            raise MemoryError("Cannot initialize LuaJIT")
        d.luaL_openlibs(self.state)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.state:
            self.dll.lua_close(self.state)
            self.state = None

    def value(self, data):
        d, l = self.dll, self.state
        if data is None:
            d.lua_pushnil(l)
        elif isinstance(data, bool):
            d.lua_pushboolean(l, data)
        elif isinstance(data, (float, int)):
            d.lua_pushnumber(l, data)
        elif isinstance(data, str):
            raw = data.encode("utf-8")
            d.lua_pushlstring(l, raw, len(raw))
        elif isinstance(data, list):
            if not d.lua_checkstack(l, 4):
                raise MemoryError("Lua stack")
            d.lua_createtable(l, len(data), 0)
            for i, child in enumerate(data, 1):
                self.value(child)
                d.lua_rawseti(l, -2, i)
        elif isinstance(data, dict):
            if not d.lua_checkstack(l, 4):
                raise MemoryError("Lua stack")
            d.lua_createtable(l, 0, len(data))
            for k, v in data.items():
                self.value(k)
                self.value(v)
                d.lua_settable(l, -3)
        else:
            raise TypeError(type(data))

    def status(self, n):
        if n:
            msg = self.dll.lua_tolstring(self.state, -1, None) or b"Lua returned no detail"
            self.dll.lua_settop(self.state, 0)
            raise ValueError(msg.decode("utf8", errors="replace"))

    def execute(self, text, name=b"@policy.lua"):
        raw = text.encode("utf8")
        self.status(self.dll.luaL_loadbuffer(self.state, raw, len(raw), name))
        self.status(self.dll.lua_pcall(self.state, 0, 0, 0))

    def call(self, name, data):
        self.dll.lua_getfield(self.state, -10002, name.encode("ascii"))  # Lua 5.1 globals index
        self.value(data)
        self.status(self.dll.lua_pcall(self.state, 1, 0, 0))

    def read_json(self, name, data):
        """Collect a single JSON result without giving the policy filesystem access to the input."""
        self.dll.lua_getfield(self.state, -10002, name.encode("ascii"))
        self.value(data)
        self.status(self.dll.lua_pcall(self.state, 1, 1, 0))
        try:
            raw = self.dll.lua_tolstring(self.state, -1, None)
            require(raw is not None, "Missing Lua result")
            return json.loads(raw)
        finally:
            self.dll.lua_settop(self.state, 0)

    def prepare(self):
        self.execute("Expedition = {}\nmath.random = function() error('RNG in policy') end")
        for name in (*POLICY, AUDITOR):
            self.execute(source_file(name).read_text(encoding="utf-8"), b"@" + name.encode("ascii"))

    def vanguard(self):
        from autobound.policy.roster_index import load_book
        from autobound.policy.roster_replay import attach
        attach(self, load_book(), VANGUARD)

    def pivot(self):
        path = "Pivot/10_route.lua"
        self.execute(source_file(path).read_text(encoding="utf-8"), b"@" + path.encode("ascii"))

    def priorities(self):
        self.execute(source_file(PRIORITIES).read_text(encoding="utf-8"), b"@" + PRIORITIES.encode("ascii"))

    def endurance(self):
        for path in LONG_POLICY:
            self.execute(source_file(path).read_text(encoding="utf-8"), b"@" + path.encode("ascii"))


def core_path(row, held):
    """Core offers may resolve on a stone and between any two spins."""
    for draw in row["spins"]:
        order = draw["before"]["coreSelectionsMade"]
        for hand in row["hands"]:
            if hand["order"] == order:
                held = hand["after"]
        yield held


def compact(row, previous_cores, vanguard=False):
    """Separate inputs seen at call time from later observations used as assertions."""
    def unit(u):
        if u.get("follower"):
            return dict(id=u["id"], follower=True)
        return {k: u.get(k) for k in ("symbol", "grade", "id", "level", "rank", "owner", "traits", "imprints")}

    roster = list(row["openRoster"])
    for stone in row["stones"]:
        if stone["used"]:
            roster.extend(stone["joined"])
    if "member" in row.get("contract", {}):
        roster.append(row["contract"]["member"])
    steps = [dict(kind=x["kind"], phase=x.get("phase"), victim=x.get("victim", {}).get("id"),
                  receiver=x["before"]["id"], reason=x.get("reason"), after=unit(x["after"]),
                  choice=x.get("pos"), choices=x.get("choices"), rank=x.get("rank"), tag=x.get("tag"),
                  request=x.get("request"), slot=x.get("slot")) for x in row["steps"]]
    draws = [dict(joined=[unit(y) for y in x.get("joined", [])], hammer=x.get("hammer"), before=x["before"],
                  crown=x.get("crown"), double=x.get("double"), ban=x.get("ban"),
                  price=x["price"], grid=x["grid"]) for x in row["spins"]]
    hire = row.get("contract", {})
    held = hire.get("post", {}).get("cores", previous_cores)
    gold = hire.get("post", {}).get("cash", row["open"]["coins"])
    omens = [dict(cards=x["omenCards"], choice=x["omen"]) for x in row["stones"] if x.get("omenCards")]
    data = dict(held=held, gold=gold, units=[unit(u) for u in roster], steps=steps, draws=draws, omens=omens,
                contract=hire, shop=row.get("shop"), hands=row["hands"], door=row.get("door"),
                order=row["open"]["coreSelectionsMade"] + 1, transition=row.get("transition"),
                decision=row["decision"], roles=row["roles"], reserves=row["reserves"])
    if vanguard:
        # Resolve choices in admission order. An early class prompt can occur
        # before the second stone or the mercenary hand exists.
        data.update(units=[unit(u) for u in row["openRoster"]],
                    stones=[[unit(u) for u in stone["joined"]] for stone in row["stones"] if stone["used"]],
                    member=unit(hire["member"]) if "member" in hire else None,
                    wave=row["wave"], gear=row["equipment"], pressure=row["pressure"],
                    finalRoster=row["finalRoster"] if "door" in row else None,
                    settlement=dict(event=row["event"], fighters=row["fighters"], hpChanges=row["hpChanges"]))
        for receipt, step in zip(row["steps"], steps):
            step["before"] = unit(receipt["before"])
            step["forecast"] = receipt.get("forecast")
        for raw, draw in zip(row["spins"], draws):
            draw.update(pending=raw.get("sealBefore", {}).get("symbol"),
                        bloodline=raw["bloodline"], armed=raw.get("armedHammer", False))
        if draws:
            for draw, cores in zip(draws, core_path(row, held)):
                draw["held"] = cores
            data["held"] = draws[0]["held"]
            data["order"] = draws[0]["before"]["coreSelectionsMade"] + 1
    return data


def observations(path):
    """Read complete records from a live capture or a verified compressed archive."""
    if (path / "manifest.json").is_file():
        store.verify_inputs(path, load(path / "manifest.json"))
        with gzip.open(path / packed("mods/waves.jsonl"), "rt", encoding="utf-8") as f:
            for line in f:
                require(line.endswith("\n"), "Truncated archive")
                yield parse_line(line)
    else:
        yield from read_lines(path / "capture/mods/waves.jsonl", tail=True)


def verify(path, library=LIBRARY, run=None):
    counts = Counter()
    with Lua(library) as lua:
        lua.prepare()
        loaded = False
        eligible = False
        defs = {}
        if (path / "manifest.json").is_file():
            with gzip.open(path / packed("files.json"), "rt", encoding="utf-8") as f:
                defs = parse_line(f.read())
        else:
            defs = load(path / "capture/files.json")
        catalog = catalog_for(defs)
        pivot = "Pivot/10_route.lua" in defs
        if pivot:
            require(defs["Pivot/10_route.lua"] == digest(source_file("Pivot/10_route.lua")),
                       "Pivot source differs from this capture")
            lua.pivot()
        if PRIORITIES in defs:
            require(pivot and "roster.lua" in defs and defs[PRIORITIES] == digest(source_file(PRIORITIES)),
                       "Unexpected late imprint priorities")
            lua.priorities()
        lua.call("setSignatures", dict(keys=catalog["signature_queries"], limits=catalog["constants"]["imprint"]["slots"],
                                       prices={k: v["prices"] for k, v in catalog["items_stage1"].items()}))
        for record in observations(path):
            if run and record["run"] != run:
                continue
            r = record["value"]
            if record["kind"] == "begin":
                policy = r["config"]["policy"]
                require((policy in {"pivot","vanguardpivot","endurance"}) == pivot, "Mismatched Pivot overlay")
                require((policy=="endurance") == (ENDURANCE in defs), "Mismatched Endurance overlay")
                eligible = policy in POLICIES
                if eligible:
                    vanguard = policy in {"vanguard","vanguardpivot","endurance"}
                    require(vanguard == ("roster.lua" in defs), "Mismatched Vanguard roster")
                    if vanguard and not loaded:
                        lua.vanguard()
                        if policy == "endurance":
                            require(PRIORITIES in defs and all(defs.get(k) == digest(source_file(k)) for k in LONG_POLICY),
                                       "Changed Endurance policy")
                            lua.endurance()
                        loaded = True
                    held = r["cores"]
                    lua.call("setOptions", dict(r["options"], vanguard=vanguard, arm=(policy.removeprefix("seek")
                                                  if policy.endswith(("keep", "absorb")) else None)))
                    counts["starts"] += 1
            if not eligible or record["kind"] != "wave":
                continue
            packet = compact(r, held, vanguard)
            try:
                lua.call("verifyWave", packet)
            except ValueError as exc:
                raise ValueError(f"Run {record['run']} W{r['wave']}: {exc}") from exc
            counts.update(waves=1, intakes=sum(x["kind"] == "intake" for x in r["steps"]), omens=len(packet["omens"]),
                          promotions=sum(x["kind"] == "promotion" for x in r["steps"]),
                          hands=len(r["hands"]) + len(r.get("door", {}).get("hands", [])),
                          doors=int("door" in r), shop_actions=len(r.get("shop", {}).get("actions", [])),
                          hires=int("member" in r.get("contract", {})),
                          awakenings=sum(x["kind"] == "awakening" for x in r["steps"]),
                          positions=len(r["roles"]), plans=sum("hammer" in x for x in r["spins"]))
            held = r.get("door", r)["held"]
    require(counts["waves"], "No eligible Hammer observations")
    return dict(counts)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--library", type=Path, default=LIBRARY)
    cli.add_argument("--run", type=int)
    args = cli.parse_args()
    print(json.dumps(verify(args.source, args.library, args.run), indent=2))


if __name__ == "__main__":
    main()
