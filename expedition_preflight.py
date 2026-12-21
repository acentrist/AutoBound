"""Reject incompatible builds, broken collectors and invalid horizons before staging Lovely."""
from __future__ import annotations

import argparse
from pathlib import Path
import tomllib

from expedition import HERE, catalog_for, digest, horizon, require
from expedition_store import load
from policy_replay import LONG_POLICY, Lua, PRIORITIES
from battle_clock import CREDIT_SOURCE

SUPPORTED = frozenset(("verify","focus","bridge","harvest","guard","relay","bastion","knight",
                       "hammer","seek","keep","absorb","seekkeep","seekabsorb","vanguard","pivot","vanguardpivot","endurance"))


def validate(files, plan):
    require(files["study"] == "expedition" and "clock" not in files, "Not a fixed-clock expedition")
    arms = {x.split(":")[0] for x in files["spec"].split(",")}
    overlays = {k for k in files if k.startswith("Pivot/")}
    extended = "endurance" in arms
    extra = {k for k in files if k.startswith("Endurance/")}
    require(extra == ({*LONG_POLICY, "Endurance/20_adapter.lua", CREDIT_SOURCE} if extended else set()),
            "Unexpected Endurance overlay")
    if extended:
        from finite_choices import check_orders
        check_orders()
    combined = "vanguardpivot" in arms or extended
    clock = {k for k in files if k.startswith("Clock/")}
    require(clock == ({"Clock/10_receipts.lua"} if combined else set()), "Unexpected timing instrumentation")
    if combined:
        require(len(arms) == 1 and overlays == {"Pivot/10_route.lua", PRIORITIES, "Pivot/30_vanguard.lua"},
                "Isolate the combined policy")
        require("roster.lua" in files, "Missing combined roster")
        for k in (*overlays, *clock, *extra):
            require(files[k] == digest(HERE / k), "Combined source changed at " + k)
        original = load(HERE / "vanguard.json")
        for k, v in original["files"].items():
            if k != "combined.lua":
                require(files.get(k) == v, "Changed Vanguard component " + k)
        plan = load(HERE / "vanguardpivot.json")
    elif "pivot" in arms:
        require(len(arms) == 1 and overlays == {"Pivot/10_route.lua","Pivot/20_adapter.lua"},
                "Isolate the Pivot overlay")
        for k in overlays:
            require(files[k] == digest(HERE / k), "Pivot source changed at " + k)
        plan=load(HERE / "pivot.json")
    else:
        require(not overlays, "Unexpected Pivot overlay")
    if "vanguard" in arms:
        require(len(arms) == 1 and "roster.lua" in files, "Isolate Vanguard from earlier studies")
        plan=load(HERE / "vanguard.json")
    elif not combined:
        require("roster.lua" not in files, "Unexpected roster adapter")
    for start in files["spec"].split(","):
        policy,label,wave = start.split(":")
        require(policy in SUPPORTED, "Unknown policy " + policy)
        require(label == str(int(label)) and 0 <= int(label) < 10**9, "Use a canonical draw label")
        require(wave == str(int(wave)) and 1 <= int(wave) <= horizon(policy),
                "Invalid wave horizon for " + policy)
    if files["spec"] in (plan.get("comparison"),plan["opening"]):
        require(files["build"] == plan["build"] and files["battle_limit"] == plan["battle_limit"],
                "Frozen experiment build or timeout changed")
        for name,value in plan["files"].items():
            require(files.get(name) == value, "Frozen experiment differs at " + name)
    return len(files["spec"].split(","))


def boot_guard(files, manifest):
    """Check the isolated launch payload without changing the scheduled Lua program."""
    template = (HERE / "Catalog/lovely.toml").read_bytes()
    entry = b'pcall(require, "stage1_catalog")'
    guard = HERE / "Practice/00_before.lua"
    if files["study"] != "practice":
        require(files.get("boot_guard") == digest(guard), "Missing save guard")
        template = template.replace(entry, b"do\n"+guard.read_bytes()+b"\nend\n"+entry)
    require(manifest.read_bytes() == template, "Unexpected boot payload")
    obj = tomllib.loads(template.decode("utf8"))
    payload, = (p["pattern"]["payload"] for p in obj["patches"] if "pattern" in p)
    return payload.encode("utf8")


def check(stage, library):
    files = load(stage / "files.json")
    if files["study"] == "practice":
        from practice import config
        count = config(files)
    elif files["study"] == "counterplay":
        from counterplay import config
        count = config(files)
    elif files["study"] == "pauses":
        from pauses import config
        count = config(files)
    elif files["study"] == "pulses":
        from pulses import config
        count = config(files)
    elif files["study"] == "synergy":
        from synergy import config
        count = config(files)
    elif files["study"] == "effects":
        from effects import config
        count = config(files)
    elif files["study"] == "atlas":
        from atlas import config
        count = config(files)
    elif files["study"] == "tempo":
        from tempo import schedule
        count = len(schedule(files))
    elif files["study"] == "sprint":
        from sprint import settings
        settings(files)
        count = 1
    elif files["study"] == "openingcase":
        from openingcase import config
        count = config(files)
    elif files["study"] == "relaycase":
        from relaycase import config
        count = config(files)
    else:
        count = validate(files,load(HERE / "evaluation.json"))
    catalog_for(files)
    if "roster.lua" in files:
        from roster_index import load_book
        require(digest(stage / "roster.lua") == files["roster.lua"] and
                str(load_book()["build"]) == files["build"], "Wrong roster for this game")
    source = stage / "mods/Catalog/observe.lua"
    require(digest(source) == files["combined.lua"], "Collector changed")
    require(digest(stage/"mods/Catalog/lovely.toml") == files["lovely.toml"], "Manifest changed")
    boot = boot_guard(files,stage/"mods/Catalog/lovely.toml")
    require(digest(library) == files["lua51.dll"], "Runtime changed")
    code = source.read_bytes()
    if "Endurance/20_adapter.lua" in files:
        require(code.count(b"cfg.waves<=Expedition.horizon") == 1 and b"cfg.waves<=1000" not in code,
                "Unexpected expedition horizon")
    # The validator compiles only. No game modules or entry points are executed.
    with Lua(library) as runtime:
        runtime.status(runtime.dll.luaL_loadbuffer(runtime.state,boot,len(boot),b"@boot.lua"))
        runtime.status(runtime.dll.luaL_loadbuffer(runtime.state,code,len(code),b"@observe.lua"))
    print(f"Verified build {files['build']} and {files['study']} syntax for {count} trials.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",type=Path)
    p.add_argument("library",type=Path)
    args = p.parse_args()
    check(args.stage,args.library)
