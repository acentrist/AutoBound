"""Attribute Bloodline Seal placements to actual transfers on detached rosters."""
from __future__ import annotations

from collections import Counter
from itertools import product

ORDINARY = "WASMDH"


def schedules():
    for parts in product(("none","W","Joker"), ("none","A","Joker"),
                         ("idle","retry","poor","free","paid","stone","automatic"),
                         ("none","D","Joker")):
        yield "/".join(parts)


def events(row):
    """Yield snapshots in the original execution order, including refusals.

    Omitted means the Seal is absent. An empty object is an owned Seal with
    neither a pending request nor a used-wave marker. The last two phases
    span callbacks that can clear a pending request or remove the core.
    """
    def section(phase):
        for i,s in enumerate(row["steps"]):
            if s["kind"] == "intake" and s["phase"] == phase:
                yield "intake", phase, i, s.get("sealBefore"), s.get("sealAfter"), s
    yield "stones", "open", None, row.get("sealOpen"), row.get("sealAfterStones"), {}
    yield from section("open")
    for i,s in enumerate(row["spins"]):
        phase = f"draw{i+1}"
        yield from section(phase)
        yield "draw", phase, i, s.get("sealBefore"), s.get("sealAfter"), s
    yield from section("field")
    yield "battle", "field", None, row.get("sealPre"), row.get("sealClose"), {}
    if "after" in row:
        yield "advance", "close", None, row.get("sealClose"), row.get("sealNext"), {}


def trace(d):
    """Carry identity only while the observed pending symbol survives.

    Lost continuity clears attribution. An equal symbol on its own is
    insufficient evidence for credit. A fresh trigger must be observed on
    the transfer itself. A missed or refused request has no delivery.
    """
    result = []
    donor = None
    previous = None
    reserved = None
    for row in d["rows"]:
        wave = row["wave"]
        for kind,phase,index,before,after,s in events(row):
            if before != previous:
                donor = None
            previous = after
            if before is None and after is None:
                continue
            victim = s.get("victim", {})
            prior = (before or {}).get("symbol")
            pending = (after or {}).get("symbol")
            trigger = bool(kind=="intake" and pending and pending==victim["symbol"]
                           and (not prior or before.get("used") != after.get("used")))
            if trigger:
                donor = (wave, victim["id"], victim["id"] == reserved)
            delivery = bool(kind=="draw" and s["ok"] and prior and not pending
                            and sum(v == prior for v in s["mods"].get("forced", [])) == 3)
            x = dict(wave=wave, phase=phase, kind=kind, index=index, before=before, after=after,
                     victim=victim.get("id"), symbol=victim.get("symbol"), trigger=trigger,
                     accepted=bool(s["ok"]) if kind=="draw" else None, delivered=delivery,
                     origin=donor[1] if donor else None, origin_wave=donor[0] if donor else None,
                     reserved=bool(donor and donor[2]), spent=bool(prior and not pending))
            result.append(x)
            if not pending:
                donor = None
        reserved = row.get("reserve")
    return result


def match(rows, receipts):
    """Augment the previous co-occurrence counts with exact transfer identity."""
    draws = {(r["wave"],r["index"]+1):r for r in receipts if r["kind"]=="draw"}
    for r in rows:
        hit = draws.get((r["wave"],r["position"]), {})
        supplied = hit.get("delivered", False) and r["fixed"]
        actor = hit.get("origin") if supplied else None
        r.update(origin=actor, origin_wave=hit.get("origin_wave") if supplied else None,
                 delivered=supplied,
                 attributed=bool(r["ready"] and actor==r["consumed"] and hit.get("reserved")
                                 and hit["origin_wave"]==r["wave"]))


def counts(rows):
    used = [r for r in rows if r["attributed"]]
    return dict(delivered=sum(r["delivered"] for r in rows), attributed=len(used),
                attributed_bet=sum(r["doubled"] for r in used),
                attributed_pairs=sum(r["doubled"] and r["aimed"]>=2 for r in used),
                other_source=sum(r["delivered"] and not r["attributed"] for r in rows))


def validate_trace(c, key, d, records, windows):
    by_id = {}
    by_wave = {x["wave"]:x for x in d["rows"]}
    for wave,row in by_wave.items():
        for step, spin in enumerate(row["spins"]):
            c.check("seal_run", f"{key}/{wave}/owned/{step}", "sealBefore" in spin, spin["bloodline"])
    for j, r in enumerate(records):
        at = key+"/"+str(j)
        phase = r["phase"]
        wave = r["wave"]
        row = by_wave[wave]
        if r["kind"] in ("intake","draw") and r["before"] is not None:
            request = "absorb" if r["kind"]=="intake" else "paid" if r["accepted"] else "poor"
            state, fixed = advance(r["before"],wave,request,r["symbol"])
            if r["kind"]=="intake":
                c.check("seal_run", at+"/resolved", r["after"], state)
            else:
                # A core selection during the accepted spin may remove the Seal.
                if r["after"] is not None:
                    c.check("seal_run", at+"/consumption", r["after"], state)
                c.check("seal_run", at+"/expected", r["delivered"], fixed is not None)
        if r["trigger"]:
            by_id[r["origin"]] = r
            c.check("seal_run", at+"/donor", r["symbol"] in ORDINARY, True)
            c.check("seal_run", at+"/wave", r["after"]["used"], wave)
        if r["kind"]=="draw":
            s = row["spins"][r["index"]]
            c.check("seal_run", at+"/position", phase, f"draw{r['index']+1}")
            c.check("seal_run", at+"/owned", s["bloodline"], r["before"] is not None)
            if r["delivered"]:
                c.check("seal_run", at+"/consumed", r["spent"] and r["accepted"], True)
                if r["origin"] is not None:
                    cause = by_id[r["origin"]]
                    c.check("seal_run", at+"/origin", r["before"]["symbol"], cause["symbol"])
                    c.check("seal_run", at+"/prior", cause["wave"] <= wave, True)
    for r in windows:
        if r["attributed"]:
            at = key+"/"+str(r["wave"])
            c.check("seal_run", at+"/claim", bool(r["ready"] and r["delivered"]), True)
            c.check("seal_run", at+"/reserved", r["reserve"], r["origin"])
            c.check("seal_run", at+"/intake", r["consumed"], r["origin"])


def scenario(code):
    first, second, mode, last = code.split("/")
    if first != "none":
        yield 41,"absorb",first
    if mode not in ("idle","retry"):
        yield 41,mode,None
    if second != "none":
        yield 41,"absorb",second
    if mode not in ("idle","free"):
        yield 41,"paid",None
    yield 41,"battle",None
    yield 41,"victory",None
    if last != "none":
        yield 42,"absorb",last
    yield 42,"paid",None
    yield 42,"absorb","H"
    yield 42,"free",None


def advance(state, wave, kind, symbol=None):
    """Predict exactly which private request consumes a same-wave seal."""
    if kind == "absorb":
        if symbol == "Joker" or state.get("used") == wave:
            return state, None
        if symbol not in ORDINARY:
            raise ValueError("Unknown donor")
        return dict(used=wave,symbol=symbol), None
    if kind in ("poor","battle","victory","stone"):
        return state, None
    if kind not in ("paid","free","automatic"):
        raise ValueError("Unknown event")
    after = dict(state)
    pending = after.pop("symbol",None)
    return after, pending if state.get("used")==wave else None


def validate_order(c, cases):
    c.check("seal_order","coverage",sorted(cases),sorted(schedules()))
    for key, case in cases.items():
        events = list(scenario(key))
        state, paid = {}, Counter()
        c.fields("seal_order",key,case,dict(seed=127,before=state))
        c.check("seal_order",key+"/events",len(case["events"]),len(events))
        for i, (raw, (wave, kind, sym)) in enumerate(zip(case["events"],events)):
            path = key+"/"+str(i)
            c.fields("seal_order",path,raw,dict(kind=kind,wave=wave,sym=sym,prior=state))
            state, output = advance(state,wave,kind,sym)
            c.fields("seal_order",path,raw,dict(after=state,saved=dict(state,id="15")))
            if kind in ("free","paid","poor"):
                cash = 99 if kind=="poor" else 500
                if kind=="paid":
                    cash -= 100+50*paid[wave]
                    paid[wave] += 1
                c.fields("seal_order",path,raw,dict(cash=cash,ok=kind!="poor",
                         paid=None if kind=="poor" else kind=="paid"))
            if kind in ("paid","free","automatic","stone"):
                m = raw["mods"]
                c.fields("seal_order",path,m,dict(fixed=3 if output else 0,jokers=0))
                c.check("seal_order",path+"/symbol",list(m.get("forced",[])),[output]*3 if output else [])
