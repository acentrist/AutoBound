"""Verify donor identity separately from artificial assignment of otherwise unbound effects."""
from __future__ import annotations

from collections import Counter

UNBOUND = ("amplify", "fortify")


def pairs(data, catalog):
    forms = data["forms"]
    labels = set(catalog["imprints"]) - {r.get("signature") for r in forms.values()}
    if labels != set(UNBOUND):
        raise ValueError(f"Review direct signature routes. Current unbound definitions are {sorted(labels)}.")
    rows = data["unbound_test"]
    cases = {}
    for key, panel in rows.items():
        base = panel["base"]
        for sig in UNBOUND:
            for i, rec in enumerate(panel[sig], 1):
                source = base["loss"]
                outputs = ("loss", "damage", "skill", "net", "ticks", "range")
                diff = {k: [base.get(k),rec.get(k)] for k in outputs if base.get(k)!=rec.get(k)}
                cases[f"{key}/{sig}/{i}"] = dict(owner=base["actor"], scene=key.split("/")[-1],
                    imprint=sig, level=i, control=source, loss=rec["loss"], delta=diff)
    data["unbound_pairs"] = cases


def validate_unbound(c,data,catalog):
    rows = data["unbound_test"]
    owners = {form["owner"] for form in data["forms"].values() if form.get("owner") and form["grade"]=="prism"}
    keys = sorted(f"{k}/{scene}" for k in owners for scene in ("single","crowd"))
    c.check("unbound", "panel", sorted(rows), keys)
    c.check("unbound", "size", len(data["unbound_pairs"]), len(keys)*10)
    for key, p in rows.items():
        owner = key.split("/")[0]
        c.check("unbound", key+"/treatments", sorted(p), sorted(("base",*UNBOUND)))
        normal = p["base"]
        c.fields("unbound", key+"/baseline", normal, dict(actor=owner, level=29, ticks=360, seed=983))
        c.check("unbound", key+"/enemy", normal["loss"]%6, 0)
        for sig in UNBOUND:
            c.check("unbound", key+"/"+sig+"/levels", len(p[sig]), 5)
            for i,sample in enumerate(p[sig], 1):
                at = f"{key}/{sig}/{i}"
                definition = catalog["imprints"][sig]["levels"][i-1]["stats"]
                c.check("unbound", at+"/slots", len(sample["stored"]), 1)
                c.fields("unbound", at+"/assignment", sample["stored"][0],
                         dict(id=sig, level=i, maxLevel=5, stats=definition))
                hit = 6 if sig=="amplify" else 5 if i<=2 else 4
                c.check("unbound", at+"/loss", sample["loss"], normal["loss"]//6*hit)
                c.check("unbound", at+"/meter", sample["finish"]["_battleTaken"], sample["loss"])
                for field in ("actor","level","ticks","damage","skill","net","range"):
                    c.check("unbound", at+"/"+field, sample.get(field), normal.get(field))


def by_signature(data):
    outcomes = {}
    for key, form in data["forms"].items():
        record = data["ranked_source"][key]
        sig = form["signature"]
        marks = outcomes.setdefault(sig, dict(forms=[], owners=[], ranks=Counter(), branches=Counter(),
                                              clean=0, artificial=0))
        marks["forms"].append(key)
        if form.get("owner"):
            marks["owners"].append(form["owner"])
        marks["ranks"][str(form["rank"])]+=1
        for label, sample in record.items():
            marks["branches"][sample["grant"]["id"]]+=1
            marks["clean" if label=="none" else "artificial"]+=1
    for sig, group in outcomes.items():
        group["forms"].sort()
        group["owners"].sort()
        for key in ("ranks","branches"):
            group[key] = dict(group[key])
    return outcomes


def loss(raw, reduction):
    """The controlled W09 contact rounds the product after subtracting the modifier."""
    from math import floor
    if not isinstance(raw, int) or isinstance(raw, bool) or raw < 1 or not 0 <= reduction < 1:
        raise ValueError("Expected a positive integer and a fractional reduction")
    return max(1, floor(raw*(1-reduction)+.5))


def normalize(data, catalog):
    pairs(data, catalog)
    data["donor_sources"] = by_signature(data)
    r = data["area_pairs"] = {}
    for k, base in data["amplify_area"].items():
        if not k.endswith("/0"):
            continue
        other = data["amplify_area"][k[:-1]+"5"]
        fields = ("begin","targets","hits","damage","skillDamage","properties")
        diff = {f:[base.get(f),other.get(f)] for f in fields if base.get(f)!=other.get(f)}
        r[k[:-2]] = dict(owner=base["owner"], skill=base["skill"], layout=base["layout"],
                         offset=base["offset"], began="begin" in base, hit=any(base["targets"]), delta=diff)


def validate_sources(c, data, catalog):
    forms = data["forms"]
    raw, groups = data["ranked_source"], data["donor_sources"]
    c.check("ranked_source", "forms", sorted(raw), sorted(forms))
    c.check("ranked_source", "signatures", sorted(groups), sorted(set(catalog["imprints"])-set(UNBOUND)))
    for key, form in forms.items():
        sig = form["signature"]
        source = dict(id=sig, rarity=form["grade"])
        states = raw[key]
        c.check("ranked_source", key+"/states", sorted(states), sorted(("none", *UNBOUND)))
        definition = catalog["imprints"][sig]["levels"]
        grant = dict(source, level=1, maxLevel=len(definition), stats=definition[0]["stats"])
        for label, row in states.items():
            at = key+"/"+label
            held = label != "none"
            c.fields("ranked_source", at, row, dict(seed=223, sym=form["sym"], grade=form["grade"],
                     absorbLV=1, rank=form["rank"], source=form.get("owner"), subclassKey=form.get("subclassKey"),
                     maxImprintSlots=form["maxImprintSlots"], before=source, loaded=source, grant=grant,
                     action="insert", after=[grant], beforeLevel=0, inherited=5*held, gain=1+5*held))
            if held:
                t = catalog["imprints"][label]["levels"][4]["stats"]
                c.check("ranked_source", at+"/held", row["held"],
                        [dict(id=label, level=5, maxLevel=5, rarity="normal", stats=t)])
            else:
                c.check("ranked_source", at+"/empty", row["held"], {})
    for sig, group in groups.items():
        keys = sorted(k for k,f in forms.items() if f["signature"]==sig)
        c.fields("donor_source", sig, group, dict(forms=keys, clean=len(keys), artificial=2*len(keys),
                 ranks={"1":1,"2":2,"3":2}, branches={sig:3*len(keys)}))


def validate(c, data, catalog):
    from itertools import product
    validate_unbound(c, data, catalog)
    validate_sources(c, data, catalog)
    hits = data["fortify_contact"]
    modifiers = [0]+[x["stats"]["damageReduction"] for x in catalog["imprints"]["fortify"]["levels"]]
    c.check("contact_loss", "levels", len(hits), len(modifiers))
    for lv, rows in enumerate(hits):
        c.check("contact_loss", str(lv)+"/contacts", len(rows), 101)
        for n, row in enumerate(rows,1):
            c.fields("contact_loss", f"{lv}/{n}", row,
                     dict(raw=n, damage=n, loss=loss(n, modifiers[lv]), tick=10, seed=983))
    skills = {f["owner"]:f["primary"] for f in data["forms"].values() if f.get("owner") and f["grade"]=="prism"}
    plan = {f"{owner}/{shape}/{gap}":(owner,shape,gap) for owner,shape,gap
            in product(skills,("width","depth"),range(16,113,16))}
    c.check("assigned_area","pairs",sorted(data["area_pairs"]),sorted(plan))
    c.check("assigned_area","inputs",len(data["amplify_area"]),2*len(plan))
    for key, (actor,shape,gap) in plan.items():
        pair = data["area_pairs"][key]
        c.check("assigned_area",key+"/matched",pair["delta"],{})
        for level in (0,5):
            ref = f"{key}/{level}"
            row = data["amplify_area"][ref]
            c.fields("assigned_area",ref,row,dict(owner=actor,skill=skills[actor],layout=shape,
                     offset=gap,lv=level,seed=983))
            c.check("assigned_area",ref+"/targets",len(row["targets"]),4)
            c.check("assigned_area",ref+"/contact",bool(row["hits"]),any(row["targets"]))
            c.check("assigned_area",ref+"/recorded",row["skillDamage"]>0,any(row["targets"]))
