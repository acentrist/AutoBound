"""Supply observed early recruits and measure one changed decision before each isolated battle."""
from __future__ import annotations

import argparse
import math
from collections import defaultdict
from pathlib import Path
from statistics import median

from autobound.core.records import digest, load, require, write, write_csv
from autobound.mechanics.journey import road
from autobound.policy.policy_replay import observations
from autobound.policy.roster_index import hash_object, lua_value
from autobound.studies import private_study
from autobound.workspace import source_file

SOURCE = source_file("OpeningCase/supply.json")
OUTPUTS = ("study.json", "outcomes.csv", "effects.csv")
ARMS = {9: ("field", "promote"), 10: ("field", "promote"),
        19: ("field", "partner", "retire"), 20: ("field", "partner", "retire")}
LABELS = (5701,5711,5737,5749,5779,5801,5821,5851,5861,5881,5897,5927)
STATS = ("id", "sym", "grade", "rank", "maxhp", "dmg", "atkPeriod", "absorbLV", "x", "y")


def supply(path):
    """Read the two settled attempts only. Retain their observed grant order and traits."""
    result = {}
    for ev in observations(path):
        if ev["run"] > 2:
            break
        r = ev["value"]
        if ev["kind"] == "begin":
            cfg = r["config"]
            require(cfg["policy"]=="hammer" and cfg["label"]==[137,563][ev["run"]-1], "Wrong pilot")
            case = dict(label=cfg["label"], seed=r["map"], steps=[], units=[], waves=[], promotions=[],
                        awakenings=[], controls=[], digests=[])
        if ev["kind"] == "end":
            require(r["terminal"] and not r["victory"] and r["waves"] in (10,20), "Unsettled source")
            result[str(r["waves"])] = case
        if ev["kind"] != "wave":
            continue
        case["digests"].append(hash_object(r))
        w = r["wave"]
        for _,u in road.acquired(r):
            require(u["id"]==len(case["units"])+1 and u["level"]==u["rank"]==1
                    and len(u["traits"])==1, "Unexpected body")
            case["units"].append(dict(id=u["id"], wave=w, symbol=u["symbol"], grade=u["grade"], trait=u["traits"][0]))
        for x in r["steps"]:
            if x["kind"]=="intake":
                case["steps"].append(dict(wave=w, a=x["before"]["id"], d=x["victim"]["id"],
                                          level=x["after"]["level"], op=x.get("request"), slot=x.get("slot")))
            elif x["kind"]=="promotion":
                case["promotions"].append(dict(id=x["before"]["id"], rank=x["rank"], pos=x["pos"],
                                               trait=x["after"]["traits"][-1]))
            else:
                require(x["kind"]=="awakening", "Unrecognized choice")
                case["awakenings"].append(dict(id=x["before"]["id"], slot=x["after"]["awakened"],
                                               choice=x["after"]["chosen"][-1]))
        case["waves"].append(dict(id=w, paid=r["pre"]["slots"]))
        if w in (19,20) or w in (9,10) and case["label"]==563:
            case["controls"].append(dict(wave=w, equipment=r["equipment"], held=r["held"], actors=r["field"],
                roles=r["roles"], hp=r["pre"]["hp"], shield=r["shield"],
                stats=[{k:u[k] for k in STATS} for u in r["fighters"]],
                first={k:r["combat"]["foes"][0][k] for k in ("kind","hp","dmg")}))
    require(set(result)=={"10","20"}, "Missing source")
    return dict(schema=1, build="27477013", labels=list(LABELS), cases=result)


def design():
    return [(wave, arm, label) for wave, arms in ARMS.items() for label in LABELS for arm in arms]


def config(files):
    require(files["study"]=="openingcase" and files["build"]=="27477013", "Changed study")
    require(files["OpeningCase/supply.json"]==digest(SOURCE), "Changed fixed inputs")
    require(files["battle_limit"]==108000, "Use the expedition time limit")
    require("clock" not in files and "Sprint/clock.lua" not in files, "No rescaling")
    return len(design())


def embedded(file):
    data=load(SOURCE)
    require(data["labels"]==list(LABELS), "Wrong seeds")
    with file.open("x",encoding="utf-8",newline="\n") as out:
        out.write("Expedition.sample="+lua_value(data)+"\n")


def record(item, control):
    w, arm, seed = item["wave"],item["arm"],item["label"]
    require(item["pre"]["slots"]<=8 and item["entered"] and item["pre"]["hp"]==control["hp"],
            "Opening case admission changed")
    require(item["equipment"]==control["equipment"] and item["held"]==control["held"], "Gear or core mismatch")
    require(item["event"]["waveId"]==w and item["event"]["victory"] in (True, False), "Incomplete fight")
    foes=item["combat"]["foes"]
    require(all(foes[0][k]==v for k,v in control["first"].items()), "Different opening enemy")
    outcome=item["event"]
    if outcome["victory"]:
        require(math.isclose(outcome["duration"],item["ticks"]*.95/60,abs_tol=1e-7), "Unexpected clock")
    by_id={u["id"]:u for u in item["field"]}
    require(len(by_id)==len(item["field"])==len(item["fighters"]), "Missing ally")
    require(item["shield"]==control["shield"], "Changed shield")
    coords={r["id"]:(r["x"],r["y"]) for r in control["roles"]}
    if arm in ("partner","retire"):
        coords[29]=(394,222)
    require(all((u["x"],u["y"]) == coords[u["id"]] for u in item["fighters"]), "Changed formation")
    if arm=="field":
        require(item["field"]==control["actors"], f"W{w} reconstructed roster drift")
        for i,u in enumerate(item["fighters"]):
            for k in STATS:
                a,b=u[k],control["stats"][i][k]
                require(math.isclose(a,b,abs_tol=1e-7) if isinstance(a,(float,int)) else a==b,
                        f"W{w} actor {u['id']} {k} got {a}, wanted {b}")
    elif arm=="promote":
        require(by_id[6]["owner"]=="W03" and by_id[6]["level"]==14, "Missing Elf Knight")
        require(set(by_id)==({6,11} if w==9 else {6,11,13,14}), "Different promotion resources")
    else:
        require(by_id[29]["owner"]=="W05" and (1 in by_id)==(arm=="partner"), "Missing Templar or carry")
        lv={19:25,20:31} if arm=="partner" else {19:41,20:48}
        require(by_id[29]["level"]==lv[w] and (arm=="retire" or by_id[1]["level"]==40),
                "Unexpected levels in supplied transfer")
        expected={x["id"] for x in control["actors"]}|{29}
        if arm=="retire":
            expected.remove(1)
        require(set(by_id)==expected, "Different donor budget")
    if arm!="field":
        require(all(u["id"] in {1,6,29} or u in control["actors"] for u in item["field"]),
                "Unrelated fighter changed")
    boss=next((v for v in foes if v.get("boss")),None)
    require((boss is not None)==(w%10==0), "Changed boss wave")
    return dict(wave=w, arm=arm, label=seed, won=outcome["victory"], base_dropped=item["close"]["hp"]<control["hp"],
                seconds=round(outcome["duration"],4), ticks=item["ticks"], hp_after=item["close"]["hp"],
                survivors=sum(bool(u["result"]["alive"]) for u in item["fighters"]),
                paid=item["pre"]["slots"], d_lv=by_id.get(1,{}).get("level"),
                w_lv=by_id.get(6 if w<=10 else 29,{}).get("level"), boss_hp=boss["hp"] if boss else None,
                boss_left=max(0,boss["remaining"]) if boss else None, calls=item["randomCalls"])


def effects(rows):
    out=[]
    groups=defaultdict(dict)
    for r in rows:
        groups[r["wave"],r["arm"]][r["label"]]=r
    for w,arms in ARMS.items():
        base=groups[w,"field"]
        for arm in arms:
            tests=groups[w,arm]
            require(set(tests)==set(LABELS), "Incomplete case")
            out.append(dict(wave=w,arm=arm,n=len(tests),wins=sum(v["won"] for v in tests.values()),
                no_hit=sum(not v["base_dropped"] for v in tests.values()),
                rescued=sum(tests[j]["won"] and not base[j]["won"] for j in LABELS),
                reversed=sum(base[j]["won"] and not tests[j]["won"] for j in LABELS),
                median_survivors=median(r["survivors"] for r in tests.values()),
                median_boss_left=median(r["boss_left"] for r in tests.values()) if w%10==0 else None))
    return out


def analyze(path):
    files,info,data=private_study.load_capture(path,"openingcase")
    config(files)
    cases=load(SOURCE)["cases"]
    seq=[(x["wave"],x["arm"],x["label"]) for x in data]
    require(seq==design(), "Unplanned or incomplete opening experiment")
    controls={x["wave"]:x for case in cases.values() for x in case["controls"]}
    rows=[record(x, controls[x["wave"]]) for x in data]
    info.update(cases=effects(rows),supplied=True, eligible=False, input_hash=digest(SOURCE))
    write_csv(path / "outcomes.csv",rows)
    write_csv(path / "effects.csv",info["cases"])
    write(path / "study.json",info)
    return info


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--archive",action="store_true")
    p.add_argument("--derive",action="store_true")
    p.add_argument("--lua",action="store_true")
    args=p.parse_args()
    if args.derive:
        require(not SOURCE.exists(),"Fixed supply already exists")
        SOURCE.parent.mkdir(parents=True,exist_ok=True)
        write(SOURCE,supply(args.folder))
    elif args.lua:
        embedded(args.folder)
    elif args.archive:
        print(private_study.archive(args.folder,analyze,OUTPUTS))
    else:
        print(analyze(args.folder)["cases"])


if __name__=="__main__":
    main()
