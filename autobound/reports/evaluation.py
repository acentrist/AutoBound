"""Score only the predeclared panels, preserving every planned start."""
from __future__ import annotations

import gzip
from collections import Counter, defaultdict

from autobound.core.records import load, packed, parse_line, require
from autobound.reports.handoff import first_event
from autobound.workspace import source_file


def decode(spec):
    return [dict(policy=p, label=int(n), waves=int(w)) for p,n,w in
            (part.split(":") for part in spec.split(","))]


def verify_panel(plan, key, files, paths):
    planned = decode(plan[key])
    require(files["build"] == plan["build"] and files["spec"] == plan[key], "Wrong evaluation schedule")
    require(files["battle_limit"] == plan["battle_limit"], "Different clock limit")
    require(all(files.get(k) == v for k,v in plan["files"].items()), "Evaluation source drift")
    require([p.cfg for p in paths] == planned[:len(paths)], "Attempt order changed")
    require(len(paths) == len(planned) or paths and paths[-1].run["outcome"] == "unresolved",
            "Schedule was truncated")
    return planned


def clean(p, wave):
    return len(p.rows) >= wave and all(x["win"] and not x["lost"] for x in p.rows[:wave])


def describe(p, plan):
    end = plan["primary"]
    first = dict(p.run.get("first",{}))
    first["eligible"] = first_event(p.rows, "eligible")
    reached = len(p.rows)
    lost = first_event(p.rows,"lost")
    failure = next((r for r in p.rows if not r["win"] or r["lost"]), None)
    f = first.get("hammer")
    return dict(attempt=p.id, label=p.cfg["label"], policy=p.cfg["policy"], status=p.run["outcome"],
                last=reached, first_hp_drop=lost, first_bad=failure["wave"] if failure else None,
                bad_type=failure["encounter"] if failure else None,
                hammer_at_failure=bool(failure and f and f<=failure["wave"]),
                survived=reached >= end and p.run["outcome"] == "horizon",
                clean=clean(p,end) and p.run["outcome"] == "horizon",
                **{k:first.get(k) for k in plan["prerequisites"]})


def score(paths, plan, planned):
    groups = defaultdict(list)
    for p in paths:
        groups[p.cfg["policy"]].append(p)
    result = []
    for name, due in Counter(p["policy"] for p in planned).items():
        people = groups[name]
        details = [describe(p,plan) for p in people]
        def seen(k):
            return sum(bool(t[k]) for t in details)
        require(len(details)<=due, "Unexpected extra starts")
        early = [t for t in details if (t["hammer"] or 1001)<=20]
        risk = Counter(str(t["first_bad"]) for t in details if t["first_bad"])
        result.append(dict(policy=name, scheduled=due, started=len(details), not_started=due-len(details),
                           defeats=sum(t["status"]=="defeat" for t in details),
                           unresolved=sum(t["status"]=="unresolved" for t in details),
                           survived=seen("survived"), perfect=seen("clean"),
                           milestones={str(w):sum(clean(p,w) for p in people) for w in plan["milestones"]},
                           hammer_by_20=len(early), perfect_early=sum(t["clean"] for t in early),
                           perfect_eligible=sum(bool(t["eligible"]) and t["clean"] for t in details),
                           first_problem=dict(risk), counts={k:seen(k) for k in plan["prerequisites"]},
                           attempts=details))
    return result


def evaluate(root, paths):
    baseline = load(source_file("evaluation.json"))
    vanguard = load(source_file("vanguard.json"))
    pivot = load(source_file("pivot.json"))
    combined = load(source_file("vanguardpivot.json"))
    panels = defaultdict(list)
    for p in paths:
        panels[p.id.split("/")[0]].append(p)
    result = []
    for name, group in panels.items():
        with gzip.open(root/name/packed("files.json"), "rt", encoding="utf-8") as f:
            files = parse_line(f.read())
        for plan,key,study in ((baseline,"opening","opening"),(baseline,"comparison","comparison"),
                               (vanguard,"opening","vanguard"),(pivot,"opening","pivot"),
                               (combined,"opening","validation")):
            if files.get("spec") != plan[key]:
                continue
            planned = verify_panel(plan,key,files,group)
            result.append(dict(archive=name, schedule=study, end=plan["primary"],
                               groups=score(group,plan,planned)))
    return result


def present(panels, table):
    lines = []
    for panel in panels:
        if panel["schedule"] not in ("opening","vanguard","pivot","validation"):
            continue
        intro = ("Vanguard uses one new start per label, in a separate process on Nudge. The schedule and "
                 "combined collector were fixed before the opening studies. It changes several decisions together. "
                 "These observations cannot isolate the effect of an individual transfer."
                 if panel["schedule"]=="vanguard" else
                  "Each label appears once under each policy. The starting order alternates by label. "
                  "The two policies change core selection and shop spending together. A shared label does "
                  "not guarantee identical offers or combat.")
        title="Frozen Vanguard evaluation" if panel["schedule"]=="vanguard" else "Frozen opening evaluation"
        if panel["schedule"] == "pivot":
            title = "Pivot allocation check"
            intro = ("Pivot uses Hammer's opening on Blast. It seeks the first Overlord before four archer "
                     "stuns, and routes Legendary W to unmarked archers. These labels were observed in the "
                     "original opening study. This is a development check without matched histories.")
        if panel["schedule"] == "validation":
            title = "Vanguard and Pivot on new draws"
            intro = ("Ten previously unused labels test a single combined policy on Nudge. "
                     "The pilot and earlier opening labels are outside this panel. "
                     "The overlap with the late priority change is only W151.")
        lines += ["## "+title, "", intro+" Count all started runs, including unresolved ones. "
                  "The W columns require an uninterrupted chain of wins with zero base loss through that wave.", "",
                  "Archive " + panel["archive"] + ". See the [protocol](../../../docs/Evaluation.md).", ""]
        groups = panel["groups"]
        stages = list(groups[0]["milestones"])
        lines += table(["Policy","Started","Not started","Defeats","Unresolved","Survived",
                        *["W"+x for x in stages]],
                       [[g["policy"],g["started"],g["not_started"],g["defeats"],g["unresolved"],g["survived"],
                         *g["milestones"].values()] for g in groups])
        lines += [""] + table(["Policy","Hammer by W20","Phantom","Seraph","Prism D",
                               "Eligible","Recruit","Replacement","Perfect if eligible"],
                              [[g["policy"],g["hammer_by_20"],
                                *[g["counts"][k] for k in ("W09","A09","prism_D","eligible",
                                                           "recruit","replacement_at_cap")],
                                (f"{g['perfect_eligible']}/{g['counts']['eligible']}"
                                 if g["counts"]["eligible"] else None)] for g in groups])
        lines += ["", "The conditional column counts perfect W151 runs among starts that reached the transfer "
                       "condition. The sample is small. Early Hammer access also depends on surviving to a hand, "
                       "so comparisons by acquisition time alone cannot establish its effect.", ""]
    return lines
