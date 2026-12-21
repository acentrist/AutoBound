"""Measure the exact material stream and the actual recipient of each enabling imprint."""
from __future__ import annotations

from collections import Counter

from autobound.campaign.expedition import crest
from autobound.campaign.expedition_ledger import slots
from autobound.catalog.build import GAME_FILES
from autobound.core.records import load, require
from autobound.mechanics.journey.road import acquired, all_hands
from autobound.workspace import PROJECT

GOODS = ("prism_W","legendary_W","prism_A","advanced_A","prism_D","rare_D")
KEY = ("earthquake","overlord","blind","majesty","execute","relentless","transfer")


def names(files):
    for catalog in (PROJECT / "output").glob("build-"+files["build"]+"-*"):
        expected = load(catalog/"manifest.json")["files"]
        if all(files[k] == expected.get(k) for k in GAME_FILES):
            return {k:load(catalog/(k+".json")) for k in
                    ("awakening_owners","awakenings","imprints","traits","items_stage1","cores")}
    raise ValueError("No known definitions for formation")


class Formation:
    """Remember the first time an ID entered combat and the last actual deployment."""

    def __init__(self):
        self.cores, self.equipment, self.bodies = {}, {}, {}
        self.last = None

    def observe(self, entries):
        for r in entries:
            w = r["wave"]
            for k in (*r["held"],*r.get("door",{}).get("held",[])):
                self.cores.setdefault(k,w)
            for item in r["equipment"]:
                self.equipment.setdefault(item["id"],w)
            for u in r["field"]:
                self.bodies.setdefault(u["id"],w)
            self.last = r
            yield r

    def summary(self, catalog):
        r = self.last
        if not r:
            return None
        def label(group,key):
            row = catalog[group][key]
            return row.get("name_en") or row.get("english") or key
        def describe(u):
            return dict(id=u["id"],name=label("items_stage1",u["id"]),level=u["level"],
                        seen=self.equipment[u["id"]])
        team = []
        for u,f in zip(r["field"], r["fighters"], strict=True):
            require(u["id"] == f["id"], "Unmatched body at admission")
            owner = u.get("owner")
            person = (u["kind"] if u.get("follower") else label("awakening_owners",owner)
                      if owner else u["grade"].title()+" "+u["symbol"])
            team.append(dict(id=u["id"],name=person,owner=owner,first=self.bodies[u["id"]],slots=slots(u),
                             x=f["x"],y=f["y"],level=u.get("level"),entry_max_hp=f["maxhp"],
                             attack=f["dmg"],period=f["atkPeriod"],
                             imprints=[label("imprints",x["id"])+" "+str(x["level"])
                                       for x in u.get("imprints",[])],
                             traits=[label("traits",x["id"]) for x in u.get("traits",[])],
                             awakenings=[label("awakenings",k) for k in u.get("chosen",[])]))
        return dict(wave=r["wave"],fighters=team,equipment=[describe(u) for u in r["equipment"]],
                    cores=[dict(id=k,name=label("cores",k),seen=self.cores[k]) for k in r["held"]])


def order(row):
    intent = row.get("decision",{})
    return intent.get("task","other"), intent.get("target",row.get("target","W"))


def source_counts(row):
    return Counter(f"{x['grade']}_{x['symbol']}" for _,x in acquired(row))


def material_stream(rows, totals):
    """Aggregate adjacent decisions only. A return to W later starts another interval."""
    intervals = []
    counts, seen, provenance = Counter(), {}, []
    for r in rows:
        w = r["wave"]
        task,target = order(r)
        if not intervals or (intervals[-1]["task"],intervals[-1]["target"]) != (task,target):
            intervals.append(dict(start=w,end=w,task=task,target=target,waves=0,spin_cost=0,
                                  spins=0,manual=0,match=0,jackpot=0,total=0,
                                  **{k:0 for k in GOODS},golden_offer=None,golden_active=0))
        segment = intervals[-1]
        segment["end"] = w
        segment["waves"] += 1
        drew = source_counts(r)
        counts.update(drew)
        segment["total"] += sum(drew.values())
        for key in GOODS:
            segment[key] += drew[key]
        origins = {u["id"]:dict(stone=x["stone"],quest=x["quest"])
                   for x in r.get("stones",[]) if x["used"] for u in x["joined"]}
        for position,spin in enumerate(r["spins"],1):
            if spin["ok"]:
                for u in spin["joined"]:
                    origins[u["id"]] = dict(spin=position,hammer="hammer" in spin)
        for via,u in acquired(r):
            require(u["id"] not in seen, "Material counted twice")
            seen[u["id"]] = (via,w,u["grade"],u["symbol"],origins.get(u["id"],{}))
        for spin in r["spins"]:
            if spin["ok"]:
                segment["spins"] += 1
                segment["spin_cost"] += spin["price"] + 200*int(bool(spin.get("double")))
                segment["golden_active"] += int(bool(spin["mods"].get("golden")))
            if "hammer" in spin:
                segment["manual"] += 1
                code = spin["stages"][0]["code"]
                segment["match"] += int(code == spin["hammer"]["intent"])
                segment["jackpot"] += int(set(code)-{"J"} == {target})
        if segment["golden_offer"] is None and any("23" in x["cards"] for _,h in all_hands(r) for x in h["tries"]):
            segment["golden_offer"] = w
        for step in r["steps"]:
            if step["kind"] != "intake" or step["tag"] not in KEY:
                continue
            k = step["tag"]
            before,after = crest(step["before"],k), crest(step["after"],k)
            if after <= before:
                continue
            donor,receiver = step["victim"],step["before"]
            via,arrival,grade,symbol,info = seen[donor["id"]]
            require((donor["grade"],donor["symbol"]) == (grade,symbol), "Donor changed material")
            provenance.append(dict(wave=w,id=donor["id"],obtained=arrival,via=via,stone=info.get("stone"),
                                   quest=info.get("quest"),spin=info.get("spin"),hammer=info.get("hammer"),
                                   grade=grade,symbol=symbol,
                                   receiver=receiver["id"],owner=receiver.get("owner"),signature=k,
                                   before=before,after=after,task=task,target=target))
    require(dict(counts) == totals, "Material summary mismatch")
    return intervals,provenance
