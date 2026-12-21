"""Test training feasibility at fixed historical supply. This does not simulate a win."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from autobound.core.records import require
from autobound.policy.policy_replay import LIBRARY, Lua, core_path, observations
from autobound.policy.vanguard import prepare, pressure


def flags(cores):
    return dict(seal="15" in cores, hammer="26" in cores, spore="45" in cores, double="07" in cores)


def supply(folder, run, horizon, use_pressure=False):
    require(1<=horizon<=25 and run>=1, "Expected an opening run through W1 to W25")
    result = []
    warning = False
    for x in observations(folder):
        if x["run"]>run:
            break
        if x["run"]!=run:
            continue
        r = x["value"]
        if x["kind"]=="begin":
            held = r["cores"]
        if x["kind"]!="wave":
            continue
        require(len(result)+1 == r["wave"], "Unknown prefix")
        extra = [list(x["joined"]) for x in r["stones"] if x["used"]]
        contract = r.get("contract", {})
        if "member" in contract:
            extra.append([contract["member"]])
            held = contract["post"]["cores"]
        draws = [dict(join=list(d.get("joined", [])), price=d["price"], grid=d["grid"],
                      gold=d["before"]["coins"], **flags(cores))
                 for d,cores in zip(r["spins"], core_path(r, held))]
        require(draws and draws[0]["seal"] == r["spins"][0]["bloodline"], "Changed starting Seal")
        result.append(dict(wave=r["wave"], gear=r["equipment"], pressure=warning, extra=extra,
                           spins=draws, final=flags(r["held"])))
        warning = use_pressure and pressure(r)
        held = r.get("door", r)["held"]
        if len(result)==horizon:
            return result
    raise ValueError("Requested horizon unavailable")


def project(vm, rows):
    out = vm.read_json("projectSupply", rows)
    require(len(out)==len(rows), "Missing projected field")
    ids = set()
    for w,r in enumerate(out, 1):
        src = rows[w-1]
        receipts = [u for group in src["extra"] for u in group] + [u for spin in src["spins"] for u in spin["join"]]
        require(len(receipts)==r["added"] and r["wave"]==w, "Changed supply budget")
        for u in receipts:
            require(u["id"] not in ids, "Repeated supply")
            ids.add(u["id"])
        r["intakes"] = list(r["intakes"])
        r["line"] = list(r["line"])
        for step in r["intakes"]:
            require(step["donor"] in ids and step["recipient"] in ids and
                    step["recipient"] != step["donor"],"Unfunded transfer")
            ids.remove(step["donor"])
        require(len(r["intakes"])==r["spent"] and 0<=r["slots"]<=8,"Illegal deployment")
        require(ids=={u["id"] for u in r["line"]} and len(ids)==len(r["line"]), "Roster mismatch")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--run",type=int,required=True)
    p.add_argument("--waves",type=int,required=True)
    p.add_argument("--observed-pressure",action="store_true")
    p.add_argument("--library",type=Path,default=LIBRARY)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    ins = supply(args.source,args.run,args.waves,args.observed_pressure)
    with Lua(args.library) as vm:
        prepare(vm,"projection")
        out=project(vm,ins)
    report=dict(study="resource projection",run=args.run,observed_pressure=args.observed_pressure,
                assumptions=["Recorded incoming bodies, gear, cores and draw budgets",
                             "No new promotion traits, locks or awakenings", "No combat or future income model"],
                rows=out)
    text=json.dumps(report,indent=2)
    if args.output:
        args.output.write_text(text+"\n",encoding="utf-8")
    else:
        print(text)


if __name__=="__main__":
    main()
