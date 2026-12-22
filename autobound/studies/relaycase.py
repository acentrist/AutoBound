"""Measure the effect of keeping or absorbing Phantom on a supplied Stage 1 formation."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from autobound.core.records import digest, load, require, write, write_csv
from autobound.core.validation import Checks
from autobound.mechanics.journey import road
from autobound.policy.policy_replay import observations
from autobound.policy.roster_index import hash_object, load_book, lua_value
from autobound.reports import handoff
from autobound.studies import openingcase, private_study
from autobound.workspace import source_file

SOURCE = source_file("Succession/supply.json")
OUTPUTS = ("study.json", "waves.csv", "outcomes.csv")
DESIGN = [(7321, "keep"), (7321, "repeat"), (7321, "absorb"),
          (7433, "absorb"), (7433, "keep"), (7507, "keep"), (7507, "absorb")]
START, LAST = 114, 151


def supply(path):
    """Keep admission data. Combat results are excluded from the fixture."""
    waves, promotions, awakenings = [], [], []
    next_id = 0
    for event in observations(path):
        if event["run"]!=3:
            continue
        r = event["value"]
        if event["kind"]=="begin":
            require(r["config"]==dict(policy="hammer",label=947,waves=1000) and r["map"]==44,
                    "Wrong source campaign")
        if event["kind"]!="wave":
            continue
        require(len(waves)+1==r["wave"]<=START, "Missing original wave")
        require(handoff.eligible(r["field"])==(r["wave"]==START), "Changed first eligible field")
        grants, transfers = [], []
        for _,u in road.acquired(r):
            next_id += 1
            require(next_id==u["id"] and u["rank"]==1 and len(u["traits"])==1,"Grant order")
            trait=u["traits"][0]
            grants.append([u["symbol"], u["grade"], u["level"], trait["id"], trait.get("value")])
        for s in r["steps"]:
            if s["kind"]=="intake":
                transfers.append([s["before"]["id"],s["victim"]["id"],s["after"]["level"],
                                  s.get("request"),s.get("slot")])
            elif s["kind"]=="promotion":
                promotions.append(dict(id=s["before"]["id"],rank=s["rank"],pos=s["pos"],
                                       trait=s["after"]["traits"][-1]))
            else:
                require(s["kind"]=="awakening","Unexpected preparation")
                awakenings.append(dict(id=s["before"]["id"],slot=s["after"]["awakened"],
                                       choice=s["after"]["chosen"][-1]))
        waves.append(dict(grants=grants,transfers=transfers))
        if r["wave"]==START:
            require(not any(u.get("follower") for u in r["field"]), "Incoming follower")
            before=dict(actors=r["field"],positions=r["roles"],gear=r["equipment"],held=r["held"],
                        hp=r["pre"]["hp"],shield=r["shield"],coins=r["pre"]["coins"],essence=r["pre"]["jungsu"])
            stats=[{k:u[k] for k in openingcase.STATS} for u in r["fighters"]]
            return dict(schema=1,build="27477013",label=947,map=44,first=START,last=LAST,
                        waves=waves,promotions=promotions,awakenings=awakenings,before=before,stats=stats,
                        cases=[dict(label=n,arm=a) for n,a in DESIGN])
    raise ValueError("Incomplete calibration data")


def export_source(path):
    data=supply(path)
    # A single line per preparation keeps a diff local to its changed wave.
    waves = data.pop("waves")
    text = json.dumps(data,indent=2,ensure_ascii=False).rstrip()[:-2]
    body = ",\n".join("    "+json.dumps(r,ensure_ascii=False,separators=(",",":")) for r in waves)
    with SOURCE.open("x",encoding="utf-8",newline="\n") as f:
        f.write(text+',\n  "waves": [\n'+body+'\n  ]\n}\n')
    require(load(SOURCE)==supply(path),"Supply serialization changed")


def config(files):
    require(files["study"]=="relaycase" and files["build"]=="27477013","Wrong intervention build")
    require(files["Succession/supply.json"]==digest(SOURCE),"Unrecognized roster")
    require("clock" not in files and "spec" not in files and "Sprint/clock.lua" not in files and
            files["battle_limit"]==108000,"Rescaled branch")
    verify_supply(load(SOURCE))
    return len(DESIGN)


def embedded(path):
    data=load(SOURCE)
    verify_supply(data)
    with path.open("x",encoding="utf-8",newline="\n") as out:
        out.write("Expedition.sample="+lua_value(data)+"\n")



def verify_supply(data):
    require(data["build"]=="27477013" and data["map"]==44 and data["label"]==947,
            "Different supply source")
    require(data["first"]==len(data["waves"])==START and data["last"]==LAST,"Wrong relay horizon")
    require([(x["label"],x["arm"]) for x in data["cases"]]==DESIGN,"Trial order changed")
    roster, serial, transfers, stones = {}, 0, 0, []
    for row in data["waves"]:
        for sym, grade, level, trait, _ in row["grants"]:
            serial += 1
            if level!=1:
                stones.append((serial,level))
            roster[serial]=(sym,grade,level)
        for a,d,lv,op,slot in row["transfers"]:
            require(a in roster and d in roster and a!=d,"Invalid intake identities")
            require(op in (None,"convert","replace") and (op=="replace")==bool(slot),"Invalid operation")
            require(lv>roster[a][-1],"Missing gain")
            roster[a]=(*roster[a][:2],lv)
            del roster[d]
            transfers+=1
    require((serial,transfers)==(1717,1709) and stones==[(827,5),(1152,5),(1373,14)],"Changed supply totals")
    units=data["before"]["actors"]
    require(len(units)==len(roster) and roster=={x["id"]:(x["symbol"],x["grade"],x["level"]) for x in units},
            "Supply does not reconstruct the opening actors")
    preview=handoff.transfer_preview(units,load_book()["grades"])
    require(preview and (preview["receiver"],preview["victim"],preview["gain"],preview["freed"])==(201,71,271,1),
            "Wrong first eligible transfer")
    return preview


def intervention(item,data,preview):
    source=data["before"]
    before=item["before"]
    require(before["seed"]==1171 and before["actors"]==source["actors"] and
            before["gear"]==source["gear"] and before["held"]==source["held"], "Lost calibration")
    require(before["grants"]==1717 and before["intakes"]==1709 and
            before["receiver"]==preview["receiver"] and before["victim"]==preview["victim"], "Changed fork")
    state=before["state"]
    require(state["hp"]==source["hp"] and state["coins"]==source["coins"] and
            state["jungsu"]==source["essence"] and state["finished"]==START-1 and state["slots"]==8,
            "Wrong branch state")
    op=item["intervention"]
    require(op["seed"]==1172, "Unexpected handoff seed")
    steps=handoff.arr(op["steps"])
    expected=source["actors"]
    if item["arm"]=="absorb":
        require(len(steps)==1,"Expected one handoff")
        s=steps[0]
        old=handoff.fighter(expected,"A09")
        new=dict(old,level=old["level"]+preview["gain"])
        require(s["kind"]=="intake" and s["before"]==old and s["victim"]==handoff.fighter(expected,"W09") and
                s["after"]==new and s["tag"]=="majesty" and s["action"]=="max" and
                s["preview"]+s["bonus"]==preview["gain"],"Wrong intake receipt")
        expected=[new if u["id"]==old["id"] else u for u in expected if u["id"]!=preview["victim"]]
    else:
        require(item["arm"] in ("keep","repeat") and not steps,"Unexpected intervention")
    require(item["after"]==expected,"Unexpected change to a retained unit")
    return expected


def check_stats(units,actors,data,absorbed):
    expected={x["id"]:x for x in data["stats"]}
    active=list(units.values()) if isinstance(units,dict) else units
    levels={x["id"]:x["level"] for x in actors}
    require(len(active)==len(levels) and {u["id"] for u in active}==set(levels),"Missing entry fighter")
    for u in active:
        uid=u["id"]
        for key in openingcase.STATS:
            a,b=u[key],expected[uid][key]
            if key=="absorbLV":
                b=levels[uid]
            # The transfer can change team bonuses. Calibrate stats for the unchanged arm.
            if absorbed and key in ("dmg","maxhp","atkPeriod"):
                require(math.isfinite(a) and a>0, "Invalid transfer stat")
                continue
            require(math.isclose(a,b,abs_tol=1e-7) if isinstance(a,(int,float)) else a==b,
                    f"W{START} actor {uid} {key} got {a}, wanted {b}")


def paid(units):
    return [u for u in units if not u.get("follower")]


def record(item,data,preview):
    from autobound.campaign.expedition_ledger import follower_history, slot_count
    actors=intervention(item,data,preview)
    label,arm=item["label"],item["arm"]
    initial=data["before"]
    checks=Checks()
    hp,shield,held,roster=initial["hp"],initial["shield"],initial["held"],actors
    seen={x["id"] for x in initial["actors"]}
    rows=[]
    terminal=False
    for w,r in enumerate(item["rows"],START):
        require(w<=LAST and not terminal and w==r["wave"]==r["event"]["waveId"] and
                r["seed"]==label*1000+w and r["entered"] and 0<r["ticks"]<=108000,"Wrong battle")
        require(r["pre"]["finished"]==w-1 and r["final"]["finished"]==w and
                r["field"]==roster and paid(r["finalRoster"])==actors and r["pre"]["hp"]==hp and
                not r["pre"]["terminal"] and r["pre"]["slots"]==slot_count(actors) and
                r["final"]["slots"]==slot_count(actors),"Broken field continuity")
        require(r["equipment"]==initial["gear"] and r["held"]==held and r["shield"]==shield,"Equipment drift")
        held=r.get("door",{}).get("held",held)
        if w==START:
            check_stats(r["fighters"],actors,data,arm=="absorb")
        won=r["event"]["victory"]
        require(isinstance(won,bool),"No result")
        if won:
            require(math.isclose(r["event"]["duration"],r["ticks"]*.95/60,abs_tol=1e-7),"Clock drift")
        lost=0
        for x in handoff.arr(r["hpChanges"]):
            require(x["before"]==hp,"HP change gap")
            hp=x["after"]
            lost+=max(0,x["before"]-hp)
        require(hp==r["final"]["hp"] and (not shield or r["shieldAfter"]),"Lost HP or shield event")
        used=not shield and r["shieldAfter"]
        shield=r["shieldAfter"]
        visits=follower_history(checks,str(w),dict(r,openRoster=roster))
        require(not checks.failures,"Follower ledger mismatch "+str(checks.examples[:1]))
        require(not set(visits["new"])&seen,"Reused identity")
        seen.update(visits["new"])
        roster=r["finalRoster"]
        log=r["combat"]
        taken=log["taken"].get("paid",{})
        damage={k:v["clipped"] for k,v in log["damage"].items()}
        amount=sum(damage.values())
        followers=damage.get("follower",0)
        terminal=r["final"]["terminal"]
        rows.append(dict(label=label,arm=arm,wave=w,source=r["source"],hosts=" ".join(r["hosts"]),
            won=won,hp=hp,lost=lost,shield=used,slots=slot_count(actors),terminal=terminal,
            seconds=r["event"]["duration"],ticks=r["ticks"],deaths=r["event"]["allyDeaths"],
            **handoff.survival(r),paid_hits=taken.get("count",0),first_hit=taken.get("first"),
            recruited=len(visits["new"]),followers=len(roster)-len(actors),
            follower_damage=followers,total_damage=amount,fraction=followers/amount if amount else None,
            casts=log["casts"],calls=r["randomCalls"],gameplay=hash_object(r)))
    require(rows and (terminal or rows[-1]["wave"]==LAST),"Truncated sequence")
    return rows


def outcome(rows):
    result={key:sum(x[key] for x in rows) for key in ("won","lost","shield","deaths","hero_deaths",
        "seraph_deaths","other_paid_deaths","follower_deaths","paid_hits","recruited","seconds")}
    dmg=sum(x["total_damage"] for x in rows)
    gate=next((x for x in rows if x["wave"]==150),{})
    last=rows[-1]
    return dict(label=last["label"],arm=last["arm"],through=last["wave"],hp=last["hp"],
                complete=last["wave"]==LAST and not last["terminal"],perfect=last["wave"]==LAST and
                result["won"]==len(rows) and not result["lost"] and not result["shield"] and not last["terminal"],
                gate_won=gate.get("won"),gate_fraction=gate.get("fraction"),
                follower_fraction=sum(x["follower_damage"] for x in rows)/dmg if dmg else None,**result)


def mismatch(left,right,keys):
    for a,b in zip(left,right):
        if any(a[k]!=b[k] for k in keys):
            return a["wave"]
    if len(left)!=len(right):
        return START+min(len(left),len(right))
    return None


def analyze(path):
    files,info,items=private_study.load_capture(path,"relaycase")
    config(files)
    data=load(SOURCE)
    preview=verify_supply(data)
    require([(r["label"],r["arm"]) for r in items]==DESIGN,"Missing or different arm")
    groups={(r["label"],r["arm"]):record(r,data,preview) for r in items}
    repeated=mismatch(groups[7321,"keep"],groups[7321,"repeat"],["gameplay"])
    cases=[outcome(group) for group in groups.values()]
    contrasts=[]
    for label,arm in DESIGN:
        if arm!="keep":
            continue
        a,b=groups[label,"keep"],groups[label,"absorb"]
        n=min(len(a),len(b))
        contrasts.append(dict(label=label,common_through=START+n-1,
            first_map_difference=mismatch(a[:n],b[:n],["source","hosts"]),
            **{k+"_change":sum(y[k]-x[k] for x,y in zip(a,b)) for k in
               ("won","lost","paid_hits","deaths","seraph_deaths","other_paid_deaths","recruited","seconds")}))
    info.update(supplied=True,eligible=False,first=START,last=LAST,preview=preview,cases=cases,
                input_hash=digest(SOURCE),contrasts=contrasts,repeat_first_difference=repeated)
    write_csv(path/"waves.csv",[x for group in groups.values() for x in group])
    write_csv(path/"outcomes.csv",cases)
    write(path/"study.json",info)
    return info


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    mode=p.add_mutually_exclusive_group()
    for flag in ("archive","derive","lua"):
        mode.add_argument("--"+flag,action="store_true")
    args=p.parse_args()
    if args.derive:
        export_source(args.folder)
    elif args.lua:
        embedded(args.folder)
    elif args.archive:
        print(private_study.archive(args.folder,analyze,OUTPUTS))
    else:
        print(analyze(args.folder)["cases"])


if __name__=="__main__":
    main()
