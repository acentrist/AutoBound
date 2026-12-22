"""Replay imprint decisions on the observed donor order through the last shared deployment.

These calculations hold the combat history and the identity of every spent body fixed.
Changed training can alter both in play. Only "recorded" was actually played.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from autobound.mechanics import rules
from autobound.mechanics.journey import road
from autobound.mechanics.roster import growth

METHODS = ("recorded", "keep", "normal", "frequency", "hindsight")


def quotas(counts, size):
    """Construct a best assignment of a fixed multiset to up to five slots per owner."""
    expected = growth.shared_ceiling(counts, size)
    blocks = []
    for tag, n in counts.items():
        blocks.extend((tag, min(5, n-j)) for j in range(0, min(n, 5*size), 5))
    chosen = sorted(blocks, key=lambda b: (-b[1], b[0]))[:5*size]
    result = [{} for _ in range(size)]
    for i, (tag, n) in enumerate(sorted(chosen)):
        result[i % size][tag] = n
    if sum(sum(q.values()) for q in result) != expected:
        raise ValueError("Shared budget was not attained")
    return result


def change(slots, tag, drop=None):
    """Return the resulting slot dictionary, displaced levels and whether conversion applied."""
    out = slots.copy()
    if tag in out:
        if drop is not None:
            raise ValueError("A matching signature cannot displace another slot")
        out[tag] = min(5, out[tag]+1)
        return out, 0, slots[tag] == 5
    if drop is not None:
        if len(out) != 5 or drop not in out:
            raise ValueError("Only a full inventory can replace an existing signature")
        lost = out[drop]
        return {tag if k == drop else k: 1 if k == drop else v for k, v in out.items()}, lost, False
    if len(out) < 5:
        out[tag] = 1
        return out, 0, False
    return out, 0, True


def choose(method, inventories, tag, seen):
    """Rank the possible next recipients from earlier transfers and this offer only."""
    def priority(k):
        if method == "keep":
            return 0
        if method == "frequency":
            return seen[k]
        if method == "normal":
            return dict(zip(road.COMMON.values(), range(5, 0, -1))).get(k, 0)
        raise ValueError("Expected a forward-only decision rule")

    def option(i):
        current = inventories[i]
        old = None
        if tag not in current and len(current) == 5:
            lowest = min(current, key=lambda k: (priority(k), current[k]))
            if priority(tag) > priority(lowest):
                old = lowest
        candidate, lost, converted = change(current, tag, old)
        # Prefer an actual increment, the smallest replacement loss,
        # then a signature closest to completion. Order breaks ties.
        return (not converted, -lost, candidate.get(tag, 0), -i), i, old
    _, i, remove = max(option(i) for i in range(len(inventories)))
    return i, remove


def apply(method, actors, waves, by_wave, plan):
    slots = [{} for _ in actors]
    spent, displaced, credit, extra = 0, 0, 0, 0
    seen = Counter()
    first = None
    fields = []
    trace = []
    if method == "hindsight":
        assigned = defaultdict(list)
        for i, row in enumerate(plan):
            for tag, qty in row.items():
                assigned[tag].extend([i]*qty)
    for w in waves:
        for step, record in by_wave[w]:
            tag = record["tag"]
            observed = actors.index(record["before"]["id"])
            seen[tag] += 1
            spent += 1
            drop = None
            if method == "recorded":
                i = observed
                if slots[i] != growth.snapshot(record["before"])["slots"]:
                    raise ValueError("Observed receiver differs before transfer")
                if record.get("request") == "replace":
                    drop = record["before"]["imprints"][record["slot"]-1]["id"]
            elif method == "hindsight":
                queue = assigned[tag]
                i = queue.pop() if queue else observed
                current = slots[i]
                if tag in plan[i] and tag not in current and len(current) == 5:
                    drop = min((k for k in current if k not in plan[i]), key=current.get)
            else:
                i, drop = choose(method, slots, tag, seen)
            slots[i], lost, converted = change(slots[i], tag, drop)
            bonus = rules.CONVERT[record["victim"]["grade"]] if converted else 0
            if method == "recorded" and (
                slots[i] != growth.snapshot(record["after"])["slots"] or
                record["after"]["level"]-record["before"]["level"] != record["preview"]+bonus
            ):
                raise ValueError("Observed receiver differs after transfer")
            displaced += lost
            credit += int(not converted)
            extra += bonus
            if method == "hindsight" and not converted:
                trace.append(dict(wave=w, step=step, actor=actors[i], donor=record["victim"]["id"],
                                  tag=tag, drop=drop, level=slots[i][tag]))
        values = [sum(s.values()) for s in slots]
        fields.append(dict(wave=w, total=sum(values), individual=values))
        if min(values) == 25 and first is None:
            first = w
    entry = dict(credit=credit, converted=spent-credit, bonus=extra, displaced=displaced,
                 peak=max((x["total"] for x in fields), default=0), final=sum(sum(s.values()) for s in slots),
                 inventories=slots, completed=first, fields=fields)
    if method == "hindsight":
        entry["trace"] = trace
    return entry


def experiment(run, actors, deployments):
    """A donor enters only when actually consumed by a member before a common deployment."""
    waves = [f["wave"] for f in deployments]
    by_wave = {}
    counts = Counter()
    for w in waves:
        row = run["rows"][w-run["rows"][0]["wave"]]
        if row["wave"] != w:
            raise ValueError("Missing wave in the allocation window")
        rows = [(n, a) for n, a in enumerate(row["steps"], 1)
                if a["kind"] == "intake" and a["before"]["id"] in actors]
        if any(t["victim"]["id"] in actors for _, t in rows):
            raise ValueError("A retired group member was still deployed")
        by_wave[w] = rows
        counts.update(t["tag"] for _, t in rows)
    planned = quotas(counts, len(actors))
    outcomes = {m: apply(m, actors, waves, by_wave, planned) for m in METHODS}
    return dict(actors=actors, start=waves[0] if waves else None, end=waves[-1] if waves else None,
                bodies=sum(counts.values()), by_signature=dict(counts), plan=planned,
                limit=growth.shared_ceiling(counts, len(actors)), outcomes=outcomes)


def opening(run):
    """Describe arrivals and intakes through the first Prism grant on its own wave."""
    for row in run["rows"]:
        prefix = []
        for kind, place, value in growth.events(row):
            prefix.append((kind, place, value))
            if kind == "join" and any(t["grade"] == "prism" for t in value):
                # Include the visible result, funds, draw and actual receipts. Later
                # training choices are absent from these fields.
                info = {k: row.get(k) for k in ("open", "board")}
                if place.startswith("draw"):
                    info.update(hire=row.get("contract"), shop=row.get("shop"),
                                spins=row["spins"][:int(place[4:])])
                return row["wave"], prefix, info
    return None


def compare_path(data, key, other):
    """Inspect the prefix before comparing the effects of changing post-Prism choices."""
    a, b = (data["road"][k] for k in (key, other))
    sa, sb = (data["road_samples"][k] for k in (key, other))
    def common(row):
        return {k: v for k, v in row.items() if k != "target"}
    first_diff = next((x["wave"] for x, y in zip(a["rows"], b["rows"]) if common(x) != common(y)), None)
    if first_diff is None and len(a["rows"]) != len(b["rows"]):
        first_diff = min(sa["last"], sb["last"])+1
    left, right = opening(a), opening(b)
    both = left is not None and right is not None
    paired = bool(both and left == right and (first_diff is None or first_diff >= left[0]))
    def best(name):
        return max((f["total"] for p in data["prism_growth"][name].values() for f in p["fields"]), default=0)
    return dict(baseline=other, panel=sa["panel"], first_difference=first_diff,
                first=left[0] if left else None, first_base=right[0] if right else None,
                both=both, matched=paired, peak=best(key), peak_base=best(other),
                survived=sa["survived"], survived_base=sb["survived"])


def normalize(data):
    data["road_training"] = {
        key: compare_path(data, key, f'{road.TRAINING[v["policy"]]}/{v["seed"]}')
        for key, v in data["road_samples"].items() if v["policy"] in road.TRAINING
    }
    entries = data["prism_allocation"] = {}
    for key, run in data["road"].items():
        for uid, p in data["prism_growth"][key].items():
            entries[f"{key}/unit/{uid}"] = experiment(run, [p["actor"]], p["fields"])
        for label, g in data["prism_groups"][key].items():
            entries[f"{key}/group/{label}"] = experiment(run, g["actors"], g["fields"])


def validate_frequency(c, key, run):
    """Rebuild the set of active receivers at every intake, excluding the offered body."""
    active, seen = {}, Counter()
    for row in run["rows"]:
        for event, detail, rec in growth.events(row):
            if event == "join":
                for u in rec:
                    if u["grade"] == "prism":
                        active[u["id"]] = {}
                continue
            active.pop(rec["victim"]["id"], None)
            uid, tag = rec["before"]["id"], rec["tag"]
            if not active:
                continue
            seen[tag] += 1
            i, remove = choose("frequency", list(active.values()), tag, seen)
            owner = list(active)[i]
            expected, _, _ = change(active[owner], tag, remove)
            label = f'{key}/{row["wave"]}/{detail}'
            c.check("frequency", label+"/owner", uid, owner)
            c.check("frequency", label+"/slots", growth.snapshot(rec["after"])["slots"], expected)
            requested = "replace" if remove else (
                "convert" if tag not in active[owner] and len(active[owner]) == 5 else None)
            c.check("frequency", label+"/action", rec.get("request"), requested)
            active[uid] = growth.snapshot(rec["after"])["slots"]
        c.check("frequency", f'{key}/{row["wave"]}/roster', list(active),
                [u["id"] for u in row["field"] if u["grade"] == "prism"])


def validate(c, data):
    c.check("training_pair", "count", len(data["road_training"]), sum(
        v["policy"] in road.TRAINING for v in data["road_samples"].values()))
    for key, t in data["road_training"].items():
        v = data["road_samples"][key]
        u = data["road_samples"][t["baseline"]]
        c.fields("training_pair", key, u, dict(panel=v["panel"], seed=v["seed"], map=v["map"],
                 profile=v["profile"], horizon=v["horizon"], policy=road.TRAINING[v["policy"]]))
        c.fields("training_pair", key, t, dict(first=v["reached"]["new_prism"],
                 first_base=u["reached"]["new_prism"], both=bool(v["new_prism"] and u["new_prism"])))
        for a, b in [(v, t["peak"]), (u, t["peak_base"])]:
            c.check("training_pair", key+"/peak", b == 25, bool(a["reached"]["developed"]))
        if t["matched"]:
            c.check("training_pair", key+"/aligned", t["first"] == t["first_base"] and t["both"], True)
    for key, run in data["road"].items():
        if run["opts"].get("train") == "frequency":
            validate_frequency(c, key, run)
    entries = data["prism_allocation"]
    c.check("allocation", "coverage", len(entries), sum(len(e) for name in (
        "prism_growth", "prism_groups") for e in data[name].values()))
    for key, r in entries.items():
        policy, seed, kind, label = key.split("/", 3)
        run = f"{policy}/{seed}"
        src = data["prism_growth" if kind == "unit" else "prism_groups"][run][label]
        n = len(r["actors"])
        def test(name, a, b):
            c.check("allocation", key+"/"+name, a, b)
        test("members", r["actors"], [src["actor"]] if kind == "unit" else src["actors"])
        test("bodies", r["bodies"], sum(r["by_signature"].values()))
        test("capacity", r["limit"], sum(sum(t.values()) for t in r["plan"]))
        test("assignment", len(r["plan"]) == n and all(len(q) <= 5 for q in r["plan"]), True)
        test("limits", r["limit"] <= (src["fed_bound"] if n == 1 else src["shared_bound"]), True)
        test("budget", sum((Counter(x) for x in r["plan"]), Counter()) <= Counter(r["by_signature"]), True)
        expected = [dict(wave=x["wave"], total=x["total"], individual=x.get("individual", [x["total"]]))
                    for x in src["fields"]]
        test("observed", r["outcomes"]["recorded"]["fields"], expected)
        test("witness", r["outcomes"]["hindsight"]["final"], r["limit"])
        test("witness_steps", len(r["outcomes"]["hindsight"]["trace"]), r["outcomes"]["hindsight"]["credit"])
        test("methods", sorted(r["outcomes"]), sorted(METHODS))
        for method, v in r["outcomes"].items():
            test(method+"/spent", v["credit"]+v["converted"], r["bodies"])
            test(method+"/retained", v["credit"]-v["displaced"], v["final"])
            test(method+"/bounds", 0 <= v["final"] <= v["peak"] <= r["limit"] <= 25*n, True)
            test(method+"/complete", v["completed"] is not None, v["peak"] == 25*n)
            test(method+"/waves", [f["wave"] for f in v["fields"]], [e["wave"] for e in expected])
            test(method+"/slots", all(len(s) <= 5 and all(1 <= x <= 5 for x in s.values())
                                       for s in v["inventories"]), True)
            for j, e in enumerate(v["fields"]):
                bound = src["fields"][j]["fed_bound" if n == 1 else "bounds"]
                test(f"{method}/{j}/limit", e["total"] <= bound, True)
