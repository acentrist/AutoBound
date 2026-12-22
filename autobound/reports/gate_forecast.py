"""Predict gatekeeper combat time from prior battles with a renewed four-follower line."""
from __future__ import annotations

import math
from statistics import median

from autobound.core.records import load, require
from autobound.strategy.balance import ramp_area, ramp_time
from autobound.workspace import source_file

PLAN = source_file("gate900.json")


def predict(history, target, plan):
    """Intensity integrated against the continuous overtime curve, in battle seconds."""
    n = plan["window"]
    sample = history[-n:]
    require(len(sample)==n and all(x["duration"]>0 for x in sample), "Incomplete timing window")
    end = sample[-1]["wave"]
    require([x["wave"] for x in sample]==list(range(end-50*(n-1),end+1,50)) and
            end<target and target%50==0, "Expected consecutive gates before the target")
    clock = plan["clock"]
    q = plan["hp"]/plan["attack"]
    area = median(ramp_area(x["duration"],*clock)*q**(target-x["wave"]) for x in sample)
    before = ramp_area(sample[-1]["duration"],*clock)
    held = before*plan["hp"]**(target-end)
    seconds = ramp_time(area,*clock)
    return dict(anchor=end,wave=target,renewed=seconds,held=ramp_time(held,*clock),
                over_cap=seconds>clock[0]+math.log(clock[2])/math.log1p(clock[1]),
                tick_budget=math.ceil(seconds*60/.95))


def analyze(gates, plan=None):
    plan = plan or load(PLAN)
    start = plan["through"]
    by_wave={r["wave"]:r for r in gates}
    require(len(by_wave)==len(gates),"Duplicate gate")
    for entry in plan["gates"]:
        g=by_wave.get(entry["wave"],{})
        require(all(g.get(k)==v for k,v in entry.items()),"Different timing reference")
    prior=[by_wave[w] for w in range(500,start+1,50)]
    require(all(x["win"] and x["entry"]==4 for x in prior),"Different calibration regime")
    rows=[]
    def add(kind, history, target):
        trial=predict(history,target,plan)
        observation=by_wave.get(target,{})
        duration=observation.get("duration") if observation.get("win") else None
        rows.append(dict(kind=kind,**trial,observed=duration,
                         error=duration-trial["renewed"] if duration else None,
                         entry=observation.get("entry"),followers_to_hp=observation.get("followers_to_hp"),
                         paid_hits=observation.get("paid_hits"),control_gap=observation.get("after_lock_gap")))
    for i in range(plan["window"],len(prior)):
        add("retrospective",prior[:i],prior[i]["wave"])
    for wave in plan["forecast"]:
        add("forecast",prior,wave)
    for wave in (1050,1100,1150,1200,1250,1300,1350,1400):
        add("sensitivity",prior,wave)
    return rows


def for_panel(paths):
    plan=load(PLAN)
    for p in paths:
        if (p.cfg["label"],p.cfg["policy"],p.id.split("/")[1])!=(plan["label"],plan["policy"],str(plan["run"])):
            continue
        if not p.gate_log or p.gate_log[-1]["wave"]<plan["through"]:
            continue
        if not all(any(g["wave"]==x["wave"] and g["duration"]==x["duration"] for g in p.gate_log)
                   for x in plan["gates"]):
            continue
        return dict(attempt=p.id,rows=analyze(p.gate_log,plan))
    return None


def present(summary,table):
    observed=summary["rows"]
    calibration=[x for x in observed if x["kind"]=="retrospective"]
    mad=median(abs(r["error"]) for r in calibration)
    def fmt(t):
        return f"{t:.2f}" if t is not None else None
    lines=["## How long can followers keep pace?", "",
           "The forecast for "+summary["attempt"]+" was fixed after W900, before W950. It uses only the "
           "four most recent gatekeeper durations through W900. Each 50 waves, a boss with the same other "
           "modifiers gets 5.86 times as much HP. A refreshed attack source grows about 2.44 times. "
           "That leaves about 2.40 times as much work per point of attack. After the first 60 seconds "
           "the overtime multiplier grows at 6% per battle second, so that extra work takes about 15 more "
           "seconds per gate until the multiplier reaches its ceiling near 415.65 seconds.", "",
           "The retrospective W700–900 forecasts used the four previous gates for each estimate. "
           f"The median absolute error was {mad:.2f} battle seconds. The W950 and W1000 forecasts both "
           "use W750–900. Observed time is shown only for a recorded victory.", ""]
    lines+=table(["Wave","Estimate (s)","Observed (s)","Observed − estimate (s)","Basis"],
                 [[f"W{x['wave']}",fmt(x["renewed"]),fmt(x["observed"]),fmt(x["error"]),x["kind"]]
                  for x in observed if x["kind"]=="forecast" or x["wave"] in (1100,1150,1200,1400)])
    lines+=["","The [calculation](gate_timing.csv) integrates the measured overtime multiplier, takes the median "
            "adjusted work of four earlier gates and inverts the curve. The held column instead fixes attack "
            "at the last observation. Both assume stationary contact and comparable enemies. They ignore "
            "changes in host traits, targeting, the age and type of recruits, and deaths. Values beyond "
            "W1000 are sensitivity calculations. They give no survival guarantee.", ""]
    return lines
