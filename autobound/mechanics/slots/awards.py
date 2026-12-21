"""Independent joins for the core preparation panel and guaranteed payout masks."""
from __future__ import annotations

from autobound.mechanics import rules
from autobound.mechanics.slots import jackpot, settlement


def masks():
    for mask in range(512):
        code = "".join("J" if mask & 1 << i else "W" for i in range(9))
        for kind in ("full", "reference", "pity", "plain"):
            if kind == "full" or mask%13 == 0 or mask in (2, 511):
                for n in ((1, 2) if kind == "full" else (2,)):
                    yield f"{code}/{kind}/{n}", 1957+2*mask


def check_prepared(c, row, design, key, weights):
    ids = set(design["ids"])
    panel = "direct_setup"
    c.fields(panel, key, row, dict(prior=jackpot.PHASES[design["phase"]], price=200,
                                    ban=design["ban"], joker=design["joker"], reward=2))
    expected = rules.prepared_weights(weights, "W" if "12" in ids else None, design["ban"])
    c.fields(panel, key+"/weights", row["weights"], expected)
    q = row["joker"] + (1-row["joker"])*row["weights"]["W"]
    c.check(panel, key+"/match", q, design["match"])
    marks, generated = row["fixed"], row["grid"]
    c.check(panel, key+"/seal", marks.count("W"), 3)
    c.check(panel, key+"/wild", marks.count("J"), design["fixed"])
    c.check(panel, key+"/open", marks.count("."), 6-design["fixed"])
    c.check(panel, key+"/sizes", (len(marks),len(generated)), (9,9))
    c.check(panel, key+"/fixed", all(m in (".",g) for m,g in zip(marks,generated)), True)
    c.check(panel, key+"/legal", set(generated) <= (set(weights)|{"J"})-{design["ban"]}, True)
    c.check(panel, key+"/gold", row.get("gold") in range(1,10), design["gold"])
    c.check(panel, key+"/clover", row.get("clover") in range(1,10), "30" in ids)
    if design["gold"]:
        c.check(panel, key+"/grade", row["limit"], "prism")


def check_mask(c, key, seed, row):
    code, kind, count = key.split("/")
    n = int(count)
    full = kind in ("full", "pity")
    gold = row.get("actual")
    clover = row.get("clover")
    panel = "direct_reward"
    c.fields(panel, key, row, dict(code=code, n=n, kind=kind, award=code, seed=seed))
    c.check(panel, key+"/clover", clover in range(1,10), full)
    c.check(panel, key+"/gold", gold in range(1,10), full and "W" in code)
    if gold:
        c.check(panel, key+"/relocation", code[gold-1], "W")
    main = list(settlement.steps(code, gold, n, full))
    extras = list(jackpot.extra_grants(code, full, kind != "plain", clover))
    c.check(panel, key+"/extras", [(x["sourceKey"], x["sym"], x["count"]) for x in row["extras"]], extras)
    c.check(panel, key+"/consumed", all(x["consumed"] for x in row["extras"]), True)
    seq = list(jackpot.schedule(code, n, gold, full, extras, clover))
    c.check(panel, key+"/size", len(seq), len(main)+sum(x[2] for x in extras))
    c.check(panel, key+"/spawn", row["bodies"], len(seq))
    c.check(panel, key+"/notes", len(row["records"]), len(seq))
    r,l = (200,1000) if kind=="pity" else (0,0)
    for j, ((token, step, line), t) in enumerate(zip(seq, row["records"])):
        at = f"{key}/{j+1}"
        sym = "Joker" if token=="J" else "W"
        grade = t["grade"]
        c.fields(panel, at, t, dict(note=grade, step=step, sym=sym, rare=r, legend=l,
                                      force=step if token=="P" else None))
        c.check(panel, at+"/golden", "upgrade" in t, token in "GB" or
                (token=="P" and main[(step-1)*n]["golden"]))
        c.check(panel, at+"/grin", "grin" in t, token in "BD")
        if token in "PJ":
            c.check(panel, at+"/script", grade, "special" if token=="J" else "prism")
        else:
            support = dict(settlement.rarity_outcomes(r,l,token in "GB", token in "DB"))
            c.check(panel, at+"/support", grade in support, True)
        if "upgrade" in t:
            c.check(panel, at+"/raised", settlement.upgrade(t["upgrade"]), grade)
        if "grin" in t:
            c.check(panel, at+"/better", max(t["grin"],key=settlement.LEVELS.index), t.get("upgrade",grade))
        r,l = settlement.advance(r,l,grade)
    c.check(panel, key+"/after", row["after"], settlement.pity(r,l))
    c.check(panel, key+"/forced", sum("force" in t for t in row["records"]), n if "W" in code else 0)


def validate(c, data, catalog):
    setup = data["jackpot_setup"]
    designs = data["jackpot_model"]
    c.check("direct_setup", "panel", sorted(setup), sorted(designs))
    for key, row in setup.items():
        check_prepared(c, row, designs[key], key, catalog["constants"]["slot"]["symbolWeights"])
    cases = data["windfall"]
    c.check("direct_reward", "panel", sorted(cases), sorted(k for k,_ in masks()))
    for key, seed in masks():
        check_mask(c, key, seed, cases[key])
