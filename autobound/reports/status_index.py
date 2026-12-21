"""Map enemy effects to real promotion branches, donors and late spare conversions."""

from __future__ import annotations

import json
from collections import defaultdict

from autobound.campaign.expedition import crest
from autobound.core.records import load, require
from autobound.mechanics.combat import poison
from autobound.policy import roster_index
from autobound.policy.roster_index import load_book
from autobound.workspace import PROJECT

# The grouping describes the quantity each effect can change. A bonus to
# existing damage has a different late limit from a percentage of enemy HP.
MARKS = {
    "enemy max HP and attack": "majesty",
    "enemy HP threshold, conditional": "execute",
    "enemy max HP, damped after W150": "poison",
    "enemy attack via recruitment": "overlord",
    "damage routing": "transfer soul_split",
    "periodic owner attack": "ruin",
    "direct attack denial": "blind",
    "stun": "bash earthquake",
    "time stop": "timeless",
    "displacement or flight": "fear knockback skyward_strike",
    "attack and movement speed": "chill",
    "enemy attack and attack speed": "shrink",
    "owner HP and stun": "self_destruct",
    "summon and stun": "colossus_descent",
    "summon": "shadow_clone",
    "attack output": "brace chain meteor overdrive pierce relentless volley",
    "survival or return": "block enlarge lifesteal revival undying_soul fortify",
    "skill size": "amplify",
}
SKILLS = {
    "bleed": "bleeding_strike savage_slash execution_chain",
    "burn": "flame_eruption combustion_blast",
    "damage taken": "deadly_bullet",
    "silence": "condemning_strike judgments_radiance",
    "freeze": "frost_spike glacial_shatter",
    "binding": "binding_bolt binding_circle",
    "cage": "bramble_prison elderwood_prison",
    "enemy attack": "battle_cry",
    "direct damage": "shrink_ray titans_gaze",
    "attack speed": "guard_thrust",
    "attack range": "suppressive_round shatter_cannon",
    "movement speed": "shackle_arrow gale_bow heavy_kick beast_kick",
    "charm or redirection": "charm mass_charm two_faced_card",
    "stun": "assault_strike frenzied_assault collision_drive concussion_bomb crushing_slam",
    "taunt": "guardian_challenge ironwall_challenge mountain_roar",
    "displacement": "burst_thrust impact_strike arcane_collapse arrow_rain twilight_barrage chain_spear "
    "call_of_the_plains wild_stampede cleansing_wave triple_tide spellblade_vortex timed_keg",
    "time rift": "dimensional_duel temporal_assault",
    "reflection": "counter_stance",
    "projectile interception": "hollow_arrow devouring_arrow spear_cyclone",
}

SUPPORT = {
    "awakening": {
        "enemy attack range": "A07",
        "against suppressed targets": "A16",
        "displacement": "A18 H13 S19 D23",
        "silence or freeze, allied damage": "D15",
        "silence, enemy basic attack": "D16",
        "frozen target": "D18 D19",
        "shrink": "D20 D21",
        "next enemy hit": "J02 M12",
        "reflection": "J06 W09",
        "redirection, excludes boss": "J08",
        "charm immunity": "J11",
        "defense bypass": "S11 W17",
        "bleed": "S14",
        "burn": "W16 W21",
        "target HP threshold": "S07 W12",
        "displacement immunity": "S21",
    },
    "item": {
        "periodic damage transfer": "08",
        "root": "10",
        "overflow damage": "17",
        "highest ally ATK": "24 53",
        "kill refresh": "28",
        "damage taken per attacking class": "44",
        "enemy arrival": "49",
        "target redirection": "51",
    },
}


def classify(groups):
    tags = {}
    for name, ids in groups.items():
        for key in ids.split():
            require(key not in tags, "Double classification " + key)
            tags[key] = name
    return tags


def catalog(book):
    """Expose every skill and imprint, including those outside the enemy status screen."""
    marks, skills = classify(MARKS), classify(SKILLS)
    require(marks.keys() == book["imprints"].keys(), "Review new or changed imprints")
    require(skills.keys() <= book["skills"].keys(), "Review new or changed skills")
    source = load(roster_index.DEFAULT / roster_index.SOURCE)
    require(
        str(source["build"]) == str(book["build"]), "Book and catalog builds differ"
    )
    tables = roster_index.catalog(source)
    donor = {
        book["forms"][code]["signature"]: family
        for family, code in book["families"].items()
    }
    rows = []
    for group, index in (("imprint", marks), ("skill", skills)):
        for key, spec in sorted(book[group + "s"].items()):
            family = donor.get(key) if group == "imprint" else None
            definition = tables[group + "s"][key]
            if group == "skill":
                description = definition["description_en"]
                values = {
                    k: v
                    for k, v in definition["runtime"].items()
                    if isinstance(v, (int, float, list))
                    and k not in ("marker", "arrowQuad")
                }
            else:
                description = definition["effects_en"]["5"]
                values = spec[-1]
            sources = [
                f
                for f in book["forms"].values()
                if group == "skill" and key in f["skills"]
            ]
            rows.append(
                {
                    "kind": group,
                    "id": key,
                    "effect": index.get(key, "outside screen"),
                    "direct_donor": family,
                    "description": " ".join(description.split()),
                    "source_forms": " | ".join(f["name"] for f in sources),
                    "source_codes": " ".join(f["code"] for f in sources),
                    "skill_or_l5_values": json.dumps(
                        values, sort_keys=True, separators=(",", ":")
                    ),
                }
            )
    return rows


def support(book):
    """Keep IDs in separate namespaces and list the actual eligible owners of each awakening."""
    src = load(roster_index.DEFAULT / roster_index.SOURCE)
    tables = roster_index.catalog(src)
    require(str(book["build"]) == src["build"], "Wrong support build")
    owners = defaultdict(list)
    for owner, x in tables["awakening_owners"].items():
        for candidate in x["candidates"]:
            owners[candidate].append(owner)
    entries = load(PROJECT / "output" / src["catalog"] / "awakenings.json")
    require(owners.keys() == entries.keys(), "Awakening pool mismatch")
    rows = []
    for kind, index in (("awakening", entries), ("item", tables["items_stage1"])):
        selected = classify(SUPPORT[kind])
        require(selected.keys() <= index.keys(), "Review changed " + kind)
        for k, x in sorted(index.items()):
            if kind == "awakening":
                variants = {str(i): x["texts_en"][f"{i}.text"] for i in range(1, 6)}
                sources = sorted(owners[k])
                limit = x["texts_en"].get("5.limit", "")
            else:
                variants = x.get("effects_en") or {"1": x["description_en"]}
                sources = []
                limit = ""
            end = str(x["maxLevel"]) if kind == "item" else max(variants, key=int)
            if kind == "item":
                require(
                    end in variants and int(end) == len(x["prices"]),
                    "Inconsistent shop levels " + k,
                )
            rows.append(
                {
                    "kind": kind,
                    "id": k,
                    "name": x["name_en"],
                    "effect": selected.get(k, "outside screen"),
                    "source_codes": " ".join(sources),
                    "source_forms": " | ".join(
                        tables["awakening_owners"][o]["english"] for o in sources
                    ),
                    "first": " ".join(variants["1"].split()),
                    "last_level": int(end),
                    "last": " ".join(variants[end].split()),
                    "extra_text_levels": " ".join(
                        sorted((i for i in variants if int(i) > int(end)), key=int)
                    ),
                    "limit": limit,
                }
            )
    return rows


def spare(row, book):
    """Local alternatives to feeding a spare to Seraph. Do not project altered draws."""
    phantom = next((u for u in row["field"] if u.get("owner") == "W09"), None)
    if not phantom or not crest(phantom, "poison") or len(phantom["imprints"]) != 5:
        return
    # If the hero changed within preparation, the final hand cannot represent
    # earlier offers in that wave. Treat only an unchanged full hand as known.
    before = next((x for x in row["openRoster"] if x["id"] == phantom["id"]), None)
    if (
        not before
        or before["imprints"] != phantom["imprints"]
        or before.get("owner") != "W09"
    ):
        return
    for s in row["steps"]:
        if (
            s["kind"] != "intake"
            or s.get("request") != "convert"
            or s["before"].get("owner") != "A09"
        ):
            continue
        d = s["victim"]
        if d["rank"] != 1 or d["level"] != 1 or s["sealAfter"] != s["sealBefore"]:
            continue
        family = d["symbol"] + "/" + d["grade"]
        tag = book["forms"][book["families"][family]]["signature"]
        require(
            tag == s["tag"] and s["before"]["imprints"] == s["after"]["imprints"],
            "Unexpected conversion",
        )
        if crest(phantom, tag):
            continue
        yield {
            "id": d["id"],
            "wave": row["wave"],
            "signature": tag,
            "family": family,
            "forgone": s["after"]["level"] - s["before"]["level"],
        }


class StatusAudit:
    def __init__(self, start=151):
        self.book = load_book()
        self.start = start
        self.supply = defaultdict(list)
        self.pulses = []

    def observe(self, stream):
        for row in stream:
            w = row["wave"]
            if w >= self.start:
                for candidate in spare(row, self.book):
                    self.supply[candidate["signature"]].append(candidate)
            if w >= 100 and w % 50 == 0:
                for u in row["field"]:
                    lv = crest(u, "poison")
                    if not lv:
                        continue
                    for boss in row["combat"]["foes"]:
                        if boss["boss"]:
                            self.pulses.append(
                                {
                                    "wave": w,
                                    "unit": u["id"],
                                    "owner": u.get("owner"),
                                    "level": lv,
                                    "hp": boss["hp"],
                                    "fraction": poison.fraction(lv)
                                    * 1.036 ** -max(0, w - 150),
                                    "raw_pulse": poison.pulse(boss["hp"], w, lv),
                                    "raw_max": poison.pulse(boss["hp"], w, 5),
                                }
                            )
            yield row

    def opportunities(self):
        tags = classify(MARKS)
        rows = []
        for tag, grants in sorted(self.supply.items()):
            require(len({x["id"] for x in grants}) == len(grants), "Reused donor")
            first = grants[:5]
            rows.append(
                {
                    "signature": tag,
                    "effect": tags[tag],
                    "family": first[0]["family"],
                    "available": len(grants),
                    "first": first[0]["wave"],
                    "fifth": first[4]["wave"] if len(first) == 5 else None,
                    "ids": " ".join(str(x["id"]) for x in first),
                    "original_seraph_levels": sum(x["forgone"] for x in first),
                }
            )
        return rows
