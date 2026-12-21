"""Account for the supply of donor signatures during each recruited Prism's lifetime.

The upper bounds are hindsight counts on an observed stream. Diverting an ally
can change later fights and draws. A bound of 25 does not prove feasibility.
"""
from __future__ import annotations

from collections import Counter, defaultdict


def ceiling(counts):
    """A donor contributes at most one step on exactly one signature."""
    if any(type(n) is not int or n < 0 for n in counts.values()):
        raise ValueError("Signature counts must be nonnegative integers")
    return sum(min(5, n) for n in sorted(counts.values(), reverse=True)[:5])


def snapshot(unit):
    slots = {t["id"]: t["level"] for t in unit["imprints"]}
    if len(slots) > 5 or len(slots) != len(unit["imprints"]) or any(
            type(n) is not int or not 1 <= n <= 5 for n in slots.values()):
        raise ValueError("Inconsistent Prism inventory")
    return dict(total=sum(slots.values()), capped=sum(n == 5 for n in slots.values()), slots=slots,
                level=unit["level"], rank=unit["rank"], owner=unit.get("owner"))


def events(row):
    """A holding transfer is before the indicated draw. Field transfers come last."""
    phases = defaultdict(list)
    for i, step in enumerate(row["steps"], 1):
        if step["kind"] == "intake":
            phases[step["phase"]].append((i, step))
    for stone in row.get("stones", []):
        if stone["used"]:
            yield "join", "stone", stone["joined"]
    hire = row.get("contract", {})
    if hire.get("member"):
        yield "join", "hire", [hire["member"]]
    for i, spin in enumerate(row["spins"], 1):
        for pos, step in phases.pop(f"draw{i}", ()):
            yield "transfer", pos, step
        if spin["ok"]:
            yield "join", f"draw{i}", spin["joined"]
    for pos, step in phases.pop("field", ()):
        yield "transfer", pos, step
    if phases:
        raise ValueError(f"Unknown transfer phases {sorted(phases)}")


def outcome(p):
    """Describe the tightest observable constraint for this individual."""
    if p["first_field"] is not None:
        return "deployed"
    if p["peak"] == 25:
        return "completed_between_battles"
    if p["supply_bound"] < 25:
        return "insufficient_supply"
    if p["fed_bound"] < 25:
        return "insufficient_transfers"
    return "unused_or_replaced"


def track(run, signatures):
    """Count each ID at most once for each potential recipient. Stop at retirement."""
    if run["opts"].get("control"):
        return {}
    owned = {}
    records = {}
    active = {}
    seen = set()

    def count_supply(p, bodies, w):
        for uid, sig in bodies.items():
            if uid != p["actor"]:
                p["supply"][sig] += 1
        p["supply_bound"] = ceiling(p["supply"])
        if p["supply_bound"] == 25 and p["first_supply"] is None:
            p["first_supply"] = w

    for row in run["rows"]:
        w = row["wave"]
        for what, detail, data in events(row):
            if what == "join":
                arrivals = {}
                for u in data:
                    uid = u["id"]
                    if uid in seen:
                        raise ValueError("A received actor ID cannot be reused")
                    seen.add(uid)
                    arrivals[uid] = signatures[u["symbol"]][u["grade"]]
                for p in active.values():
                    count_supply(p, arrivals, w)
                owned.update(arrivals)
                for u in data:
                    if u["grade"] != "prism":
                        continue
                    uid = u["id"]
                    if u["imprints"]:
                        raise ValueError("Newly received Prism already has imprints")
                    p = dict(actor=uid, symbol=u["symbol"], origin=detail, wave=w, retired=None,
                             supply=Counter(), fed=Counter(), transfers=0, displaced=0, excess=0,
                             supply_bound=0, fed_bound=0, peak=0, best_capped=0, first_supply=None,
                             first_fed=None, first_complete=None, first_field=None, deployments=0,
                             last=snapshot(u), trail=[], fields=[])
                    records[str(uid)] = active[uid] = p
                    count_supply(p, owned, w)
                continue

            victim = data["victim"]["id"]
            uid = data["before"]["id"]
            if uid == victim or uid not in owned or owned.pop(victim) != data["tag"]:
                raise ValueError("Unowned donor, recipient or inconsistent signature")
            if victim in active:
                retired = active.pop(victim)
                retired["retired"] = w
                retired["last"] = snapshot(data["victim"])
            if uid not in active:
                continue
            p = active[uid]
            before = snapshot(data["before"])
            after = snapshot(data["after"])
            if p["last"]["slots"] != before["slots"]:
                raise ValueError("Unobserved change in imprints between transfers")
            tag = data["tag"]
            p["fed"][tag] += 1
            p["transfers"] += 1
            p["fed_bound"] = ceiling(p["fed"])
            old = before["slots"]
            new = after["slots"]
            removed = {k: old[k] for k in old.keys()-new.keys()}
            credited = new.get(tag, 0)-old.get(tag, 0)
            if credited not in (0, 1) or before["total"] + credited - sum(removed.values()) != after["total"]:
                raise ValueError("Transfer did not reconcile with the five-slot inventory")
            p["displaced"] += sum(removed.values())
            p["excess"] += 1-credited
            p["peak"] = max(p["peak"], after["total"])
            p["best_capped"] = max(p["best_capped"], after["capped"])
            if p["fed_bound"] == 25 and p["first_fed"] is None:
                p["first_fed"] = w
            if after["total"] == 25 and p["first_complete"] is None:
                p["first_complete"] = w
            if credited or removed:
                p["trail"].append(dict(wave=w, step=detail, victim=victim, tag=tag, new=new.get(tag),
                                       removed=removed, total=after["total"], level=after["level"]))
            p["last"] = after

        field = {u["id"]: u for u in row["field"]}
        if owned.keys() != field.keys():
            raise ValueError("Field membership differs from transfer order")
        for uid, p in active.items():
            status = snapshot(field[uid])
            if p["last"]["slots"] != status["slots"]:
                raise ValueError("Deployed imprints changed outside a transfer")
            p["deployments"] += 1
            p["last"] = status
            p["fields"].append(dict(wave=w, total=status["total"], capped=status["capped"],
                                    level=status["level"], fed_bound=p["fed_bound"],
                                    supply_bound=p["supply_bound"]))
            if status["total"] == 25 and p["first_field"] is None:
                p["first_field"] = w
    for p in records.values():
        p["supply"] = dict(p["supply"])
        p["fed"] = dict(p["fed"])
        p["outcome"] = outcome(p)
    return records


def shared_ceiling(counts, size):
    """Capacity of a common donor pool, with no donor available to two receivers.

    One slot can take up to five bodies with the same signature. Split
    each count into full slots and a possible partial slot, keeping at
    most one slot per receiver. Select the best 5*size slots. Group the
    selection by signature and assign it cyclically to the receivers.
    No signature repeats for a receiver and none takes over five slots.
    This construction attains the bound when all donors are freely
    assignable. The observed battle sequence cannot promise that freedom.
    """
    if type(size) is not int or size < 1:
        raise ValueError("Group size must be a positive integer")
    if any(type(n) is not int or n < 0 for n in counts.values()):
        raise ValueError("Signature counts must be nonnegative integers")
    chunks = []
    for n in counts.values():
        full, rem = divmod(min(n, 5*size), 5)
        chunks.extend([5]*full)
        if rem:
            chunks.append(rem)
    return sum(sorted(chunks, reverse=True)[:5*size])


def receipts(run):
    """Align actual identities with the ordered reward callbacks for each draw."""
    found = {}
    for row in run["rows"]:
        for pos, spin in enumerate(row["spins"], 1):
            if not spin["ok"]:
                continue
            payout = ((stage, body) for stage in spin["stages"] for body in stage["members"])
            for u, (stage, t) in zip(spin["joined"], payout, strict=True):
                if (u["symbol"], u["grade"]) != (t["symbol"], t["grade"]):
                    raise ValueError("Changed reward order")
                if u["grade"] != "prism":
                    continue
                found[str(u["id"])] = dict(wave=row["wave"], draw=pos, phase=stage["phase"],
                                            code=stage["code"], jackpot=stage["award"],
                                            doubled=spin["mods"]["rewardMul"] == 2,
                                            guaranteed=t.get("forcedStep") is not None)
    return found


def together(run, signatures, actors):
    """Track sets received in one draw. Stop before the first member is consumed."""
    result = {}
    if run["opts"].get("control") or not actors:
        return result
    by_draw = defaultdict(list)
    for uid, grant in receipts(run).items():
        actors[uid]["payout"] = grant
        by_draw[grant["wave"], grant["draw"]].append(int(uid))
    if all(len(group) < 2 for group in by_draw.values()):
        return result
    pool, active = {}, {}
    for r in run["rows"]:
        w = r["wave"]
        for what, detail, data in events(r):
            if what == "transfer":
                uid = data["victim"]["id"]
                del pool[uid]
                for key, v in list(active.items()):
                    if uid in v["actors"]:
                        v["first_retirement"] = w
                        del active[key]
                continue
            arrivals = {u["id"]: signatures[u["symbol"]][u["grade"]] for u in data}
            for v in active.values():
                v["supply"].update(arrivals.values())
            pool.update(arrivals)
            if not detail.startswith("draw"):
                continue
            pos = int(detail[4:])
            ids = by_draw.get((w, pos), [])
            if len(ids) < 2:
                continue
            key = f"{w}/{pos}"
            guarantees = sum(actors[str(uid)]["payout"]["guaranteed"] for uid in ids)
            joint = Counter(sig for uid, sig in pool.items() if uid not in ids)
            active[key] = result[key] = dict(
                wave=w, draw=pos, actors=ids, guaranteed=guarantees, size=len(ids), supply=joint,
                first_retirement=None, first_possible=None, first_complete=None, fields=[])
        current = {u["id"]: u for u in r["field"]}
        for v in active.values():
            amounts = [snapshot(current[uid])["total"] for uid in v["actors"]]
            total = sum(amounts)
            limit = shared_ceiling(v["supply"], v["size"])
            if limit == 25*v["size"] and v["first_possible"] is None:
                v["first_possible"] = w
            if total == 25*v["size"] and v["first_complete"] is None:
                v["first_complete"] = w
            v["fields"].append(dict(wave=w, bounds=limit, total=total, individual=amounts))
    for v in result.values():
        v["supply"] = dict(v["supply"])
        v["shared_bound"] = shared_ceiling(v["supply"], v["size"])
        v["peak_deployed"] = max((x["total"] for x in v["fields"]), default=0)
    return result


def normalize(data, catalog):
    signatures = catalog["signature_queries"]
    data["prism_growth"] = {key: track(run, signatures) for key, run in data["road"].items()}
    data["prism_groups"] = {key: together(run, signatures, data["prism_growth"][key])
                            for key, run in data["road"].items()}


def validate_groups(c, run, sample, groups, actors):
    if sample["fixture"] != "from_start":
        c.check("prism_group", run+"/excluded", groups, {})
        return
    c.check("prism_group", run+"/count", len(groups), sample["multi"])
    c.check("prism_group", run+"/forced", sum(t["guaranteed"] >= 2 for t in groups.values()),
            sample["guaranteed_pairs"])
    payouts = [r["payout"] for r in actors.values() if "payout" in r]
    c.check("prism_group", run+"/grants", sum(t["guaranteed"] for t in payouts), sample["guaranteed"])
    c.check("prism_group", run+"/other", len(payouts), sample["new_prism"]-sample["stone_prism"])
    for label, t in groups.items():
        key = run+"/"+label
        def check(k, a, b):
            c.check("prism_group", key+"/"+k, a, b)
        bodies = [actors[str(uid)] for uid in t["actors"]]
        check("ids", len(set(t["actors"])), t["size"])
        check("origin", all(r["wave"] == t["wave"] and r["payout"]["draw"] == t["draw"] for r in bodies), True)
        check("overlap", len(t["fields"]), min(r["deployments"] for r in bodies))
        check("envelope", 0 <= t["peak_deployed"] <= t["shared_bound"] <= 25*t["size"], True)
        check("upper", t["shared_bound"] <= sum(r["supply_bound"] for r in bodies), True)
        check("ready", t["first_complete"] is not None, t["peak_deployed"] == 25*t["size"])
        previous = 0
        for i, field in enumerate(t["fields"]):
            check(f"{i}/wave", field["wave"], t["wave"]+i)
            check(f"{i}/levels", field["individual"], [p["fields"][i]["total"] for p in bodies])
            check(f"{i}/shared", max(previous, field["total"]) <= field["bounds"] <= t["shared_bound"], True)
            previous = field["bounds"]


def validate(c, data):
    for key, actors in data["prism_growth"].items():
        sample = data["road_samples"][key]
        validate_groups(c, key, sample, data["prism_groups"][key], actors)
        if sample["fixture"] == "granted":
            c.check("prism_growth", key+"/excluded", actors, {})
            continue
        c.check("prism_growth", key+"/recruited", len(actors), sample["new_prism"])
        c.check("prism_growth", key+"/retired",
                sum(t["retired"] is not None for t in actors.values()), sample["absorbed_prism"])
        c.check("prism_growth", key+"/field",
                min((t["first_field"] for t in actors.values() if t["first_field"] is not None), default=None),
                sample["reached"]["developed"])
        for name, p in actors.items():
            at = key+"/"+name
            def test(k, a, b):
                c.check("prism_growth", at+"/"+k, a, b)
            test("actor", str(p["actor"]), name)
            test("order", 0 <= p["last"]["total"] <= p["peak"] <= p["fed_bound"] <= p["supply_bound"] <= 25, True)
            test("dominated", Counter(p["fed"]) <= Counter(p["supply"]), True)
            test("receipts", sum(p["fed"].values()), p["transfers"])
            test("direct", p["transfers"]-p["excess"]-p["displaced"], p["last"]["total"])
            test("credited", len(p["trail"]), p["transfers"]-p["excess"])
            test("peak", max((x["total"] for x in p["trail"]), default=0), p["peak"])
            test("slots", p["peak"] == 25, p["best_capped"] == 5)
            test("timing", p["deployments"], (p["retired"] or sample["last"]+1)-p["wave"])
            for bound, first in (("supply_bound", "first_supply"), ("fed_bound", "first_fed"),
                                 ("peak", "first_complete")):
                test(bound, p[bound] == 25, p[first] is not None)
            times = [p[k] for k in ("wave", "first_supply", "first_fed", "first_complete", "first_field", "retired")
                     if p[k] is not None]
            test("sequence", times, sorted(times))
            test("deployment", p["first_field"], next((x["wave"] for x in p["fields"] if x["capped"] == 5), None))
            test("frequency", all(x["total"] <= x["fed_bound"] <= x["supply_bound"] for x in p["fields"]), True)
