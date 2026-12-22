"""Explain one Stage 1 formation and its next transfer with the shared Lua policy."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from autobound.core.records import require
from autobound.policy.policy_replay import LIBRARY, Lua, observations
from autobound.policy.roster_index import load_book
from autobound.workspace import source_file


def prepare(vm, tool="inspect"):
    require(tool in ("inspect","projection"), "Unknown roster tool")
    vm.prepare()
    vm.vanguard()
    code = source_file("Lab/00_setup.lua").read_text(encoding="utf-8")
    start = code.index("local function quote(s)")
    end = code.index("local function module(name)", start)
    vm.execute(code[start:end] + source_file(f"Roster/{tool}.lua").read_text(encoding="utf-8"),
               ("@Roster/"+tool+".lua").encode("ascii"))


def pressure(row):
    fighters=row["fighters"]
    active=fighters.values() if isinstance(fighters,dict) else fighters
    paid = [a for a in active if not a.get("follower")]
    lost = sum(not a["result"]["alive"] for a in paid)
    return bool(not row["event"]["victory"] or paid and lost * 2 >= len(paid)
                or any(c["before"] > c["after"] for c in row["hpChanges"]))


def observation(actors, wave, equipment, held, warning, classes, limit=8):
    require(1 <= wave <= 1000 and limit == 8, "Expected Stage 1 full research")
    return dict(wave=wave, equipment=equipment, pressure=warning, limit=limit, units=actors,
                classes={u["id"]:classes[u["id"]] for u in actors if u.get("rank")==2},
                harvest=True, guard=True, bastion=True, knight=True,
                seal="15" in held, double="07" in held, hammer="26" in held, spore="45" in held)


def saved_field(path, run, wave):
    """Use the settled formation before combat. The current outcome is never included."""
    branches = load_book()["classes"]
    classes = {}
    expected = 1
    warning = False
    for x in observations(path):
        if x["run"] != run or x["kind"] != "wave":
            continue
        row = x["value"]
        require(row["wave"] == expected, "Incomplete history")
        for s in row["steps"]:
            if s["kind"] == "promotion" and s["rank"] == 2:
                classes[s["before"]["id"]] = branches[s["choices"][s["pos"]-1]["class"]]
        if expected == wave:
            return observation(row["field"], wave, row["equipment"], row["held"], warning, classes)
        expected += 1
        warning = pressure(row)
    raise ValueError("Requested field has not been observed")


def explain(vm, view):
    value = vm.read_json("explainRoster", view)
    value["units"] = list(value["units"])
    for unit in value["units"]:
        unit["imprints"] = list(unit["imprints"])
    if view.get("transfers"):
        value["transfers"]=list(value["transfers"])
        require(sum(x["selected"] for x in value["transfers"])==int(value["action"]["kind"]=="intake"),
                "The policy decision is absent from the prompt set")
    return value


TRANSFER_COLUMNS = ("recipient","form","before","donor","source","role","donor_level","signature",
                    "request","action","slot","removed","body","marks","lunch","preview","conversion",
                    "gain","after","freed","gold","essence","reachable","selected")


def write_transfers(file,rows):
    with file.open("w",encoding="utf-8",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=TRANSFER_COLUMNS,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--run", type=int, required=True)
    cli.add_argument("--wave", type=int, required=True)
    cli.add_argument("--library", type=Path, default=LIBRARY)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--transfers",type=Path,help="Export every directional intake and prompt to a CSV")
    args = cli.parse_args()
    view = saved_field(args.source, args.run, args.wave)
    view["transfers"] = args.transfers is not None
    with Lua(args.library) as vm:
        prepare(vm)
        report = explain(vm, view)
    if args.transfers:
        require(not args.output or args.transfers.resolve()!=args.output.resolve(),"Use distinct output paths")
        write_transfers(args.transfers,report.pop("transfers"))
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(text+"\n", encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
