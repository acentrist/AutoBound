"""Build the Stage 1 damage-source index from the measured roster and English tables."""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from autobound.core.records import load, require, write_csv
from autobound.policy import roster_index
from autobound.reports.status_index import MARKS, classify
from autobound.workspace import OUTPUT

DEST = roster_index.DEFAULT.parent / "research"
ICONS = {"hp": "HP", "atk": "ATK", "aspd": "attack speed", "spd": "movement speed",
         "dist": "range", "gold": "Gold", "essence": "Essence", "fire": "burn"}

# These are dependencies to investigate, not estimates of the strength of an effect.
# Spell names, owner IDs and awakening IDs belong to different namespaces.
SKILLS = {
    "owner and enemy ATK modifier": "battle_cry",
    "incoming damage": "counter_stance crescent_requital",
    "enemy action or extra basic attack": "charm mass_charm two_faced_card",
    "repeat an ally spell": "spell_echo prophetic_mirror",
    "damage taken by target": "deadly_bullet",
    "projectile interaction": "devouring_arrow hollow_arrow spear_cyclone",
    "target HP threshold, owner ATK": "headshot",
    "owner ATK with a cap on consecutive tiers": "absolute_judgment heavens_judgment",
    "life or shield support": "celestial_return guard_stance guardian_challenge guardian_oath "
                              "healing_field healing_sanctuary holy_barrier ironwall_challenge "
                              "moonlit_memory salvation_arrow shadow_harvest",
    "action frequency": "ferret_courier ferret_express victory_signal wings_of_victory",
    "summoned unit": "call_of_the_dead flame_call flame_descent legion_of_the_dead "
                     "mountain_roar savage_tusk",
    "owner ATK and healing": "life_sap life_siphon root_drain soul_feast triple_tide",
    "owner ATK and paid HP": "blood_price blood_rampage",
    "owner ATK and a kill condition": "chain_snipe eclipse_snipe overload_discharge ruin_tremor",
    "owner ATK and a second target": "doom_resonance spellblade_vortex",
    "owner ATK and ally casts": "celestial_arsenal rift_arsenal",
    "owner ATK and periodic damage": "bleeding_strike combustion_blast execution_chain "
                                      "flame_eruption savage_slash",
    "owner attack": (
        "abyssal_ray arcane_collapse arcane_core arcane_orb arcane_unleashing arrow_rain "
        "assault_barrier assault_guard assault_strike beast_kick berserk_axe binding_bolt "
        "binding_circle blade_wave blood_surge bramble_prison burst_thrust call_of_the_plains "
        "cataclysm_flurry chain_spear cleansing_wave collision_drive concussion_bomb condemning_strike "
        "crushing_counter crushing_slam dimensional_duel down_strike earth_crush elderwood_prison "
        "emperors_roar flash_barrage flash_slash frenzied_assault frost_spike gale_bow "
        "glacial_shatter grail_swordfall ground_slam guard_thrust guardblade guardian_swordfall "
        "heavy_kick impact_strike judgments_radiance lance_extension nightmare_flurry "
        "peerless_spear piercing_bullet piercing_thrust precision_shot reapers_dance "
        "rupturing_descent shackle_arrow shatter_cannon shrink_ray soul_severance spectral_return "
        "spectral_rush storm_blade suppressive_round temporal_assault timed_keg titans_gaze "
        "triple_shot twilight_barrage twin_bolt volt_saw wild_stampede"
    ),
}
AWAKENINGS = {
    "partner basic damage": "J04",
    "direct HP and shield loss": "J06 W09",
    "enemy action": "J08 J09 J10",
    "damage taken by target": "D15",
    "conditional HP threshold, basic damage": "S07 W12",
    "ignore part of damage reduction": "S11 W17",
    "incoming damage routed to shields or healing": "H22 H23",
    "copy with Oracle ATK": "M33",
    "ally attack or speed": "H18 H26 M06 W18",
    "action timing or movement": "H10 H14 J13 J14 J16 M20 M34 M35",
    "summon damage": "M22 M36",
    "periodic damage": "S14 W16 W21",
    "extra hit or redistribution": (
        "A11 A13 A15 A17 A19 A23 A26 A27 D04 D22 D25 H05 H16 H17 H20 H25 J11 J12 M11 M28 "
        "M29 M30 M32 S06 S12 S13 S17 S20 S25 S26 W14 W24 W25 W27 W28 W30"
    ),
    "own attack multiplier or tempo": (
        "A01 A02 A04 A05 A09 A14 A16 A20 A21 A25 D01 D02 D03 D05 D08 D17 D19 D21 D24 D26 "
        "H04 H07 H08 H13 H21 M10 M26 S01 S03 S15 S21 S24 W02 W04 W05 W22"
    ),
    "range, control or targeting": (
        "A07 A08 A18 D14 D16 D20 D23 D27 H01 H19 J01 J02 J05 M08 M12 S05 S09 S19 W15 W23"
    ),
    "survival, guard or healing": (
        "A12 A22 A24 D06 D10 D11 D12 D13 D18 H02 H03 H09 H11 H12 H15 H24 H27 J07 J15 "
        "M01 M02 M03 M04 M05 M13 M14 M15 M16 M17 M18 M19 M23 M24 M25 M27 M31 "
        "S04 S08 S10 S16 S18 S22 S23 S27 W01 W03 W06 W10 W11 W13 W19 W20 W26 W29"
    ),
}
TRAITS = {
    "event count": "11 23 24",
    "action frequency or range": "03 06 22 28 29 30",
    "economy, targeting or roster": "12 13 14 18 25 31",
    "life or survival": "02 07 16",
    "owner attack or multiplier": "01 04 05 08 09 10 15 17 19 20 21 26 27 32",
}
FACTIONS = {
    "attack multiplier": "abyss arcane outlaw undead",
    "action frequency": "tribe",
    "equipment levels": "engineer",
    "life or survival": "celestial empire forest holy",
}


def text(s):
    for tag, name in ICONS.items():
        s = s.replace("{" + tag + ".png}", name)
    require(".png}" not in s, "Unknown stat icon in " + s)
    return " ".join(s.split())


def tables():
    src = load(roster_index.DEFAULT / roster_index.SOURCE)
    book = roster_index.load_book()
    data = roster_index.catalog(src)
    require(str(book["build"]) == src["build"], "Mismatched scaling inputs")
    for table in ("awakenings", "awakening_rules"):
        data[table] = load(OUTPUT / src["catalog"] / (table + ".json"))
    return book, data


def pools(book, data):
    """Only final measured classes and their reachable awakening stages count."""
    final = {k: book["forms"][v] for k, v in book["owners"].items()}
    owners = data["awakening_owners"]
    require(owners.keys() == final.keys(), "Changed endpoints")
    gates = data["awakening_rules"]["milestones"]
    require([g["level"] for g in gates if g["rank"] <= 3] == [30, 60, 100],
            "Review reachable awakening stages")
    eligible = defaultdict(list)
    for key, unit in sorted(final.items()):
        source = owners[key]
        require(source["rank"] == unit["rank"] == 3 and source["grade"] == unit["grade"],
                "Unmatched awakening owner " + key)
        for effect in source["candidates"]:
            require(key not in eligible[effect], "Duplicate candidate " + effect)
            eligible[effect].append(key)
    require(eligible.keys() == data["awakenings"].keys(), "Unlinked awakenings")
    return final, eligible


def effects(book, data):
    final, eligible = pools(book, data)
    prism = {k for k, v in final.items() if v["grade"] == "prism"}
    skills, donors = defaultdict(list), {}
    for code, unit in sorted(book["forms"].items()):
        for ability in unit["skills"]:
            skills[ability].append(unit["owner"] or code)
        if unit["rank"] == 1:
            donors[unit["signature"]] = unit["family"]
    require(skills.keys() == data["skills"].keys(), "Unlinked skills")
    require(set(data["imprints"]) - donors.keys() == {"amplify", "fortify"},
            "Review imprints without direct donors")

    entries = []
    for kind, groups, source in (("skill", SKILLS, "skills"), ("imprint", MARKS, "imprints"),
                                 ("awakening", AWAKENINGS, "awakenings"), ("trait", TRAITS, "traits"),
                                 ("faction", FACTIONS, "factions")):
        driver = classify(groups)
        missing = set(data[source]) ^ driver.keys()
        require(not missing, "Review " + kind + " IDs " + ", ".join(sorted(missing)))
        for key, entry in sorted(data[source].items()):
            origins = []
            tiers = []
            if kind == "awakening":
                origins = eligible[key]
                words = entry["texts_en"]
                tiers = [text(words[f"{i}.text"] + " " + words[f"{i}.limit"]) for i in range(1, 4)]
                description = tiers[-1]
            elif kind == "imprint":
                origins = [donors.get(key, "no direct donor")]
                tiers = [text(entry["effects_en"][str(i)]) for i in range(1, 6)]
                description = tiers[-1]
            elif kind == "faction":
                origins = [k for k, u in final.items() if u["faction"] == key]
                info = entry["synergy_en"]
                tiers = [f"{n} types: " + text(info["value_fmt"] % entry["values"][i]
                         if "value_fmt" in info else info[f"tier{i+1}"])
                         for i, n in enumerate(entry["thresholds"])]
                description = text(info["condition"])
            else:
                if kind == "skill":
                    origins = skills[key]
                description = text(entry["description_en"])
            row = dict(kind=kind, id=key, name=entry["name_en"], dependency=driver[key],
                       source=" ".join(origins), prism_owners=" ".join(sorted(prism.intersection(origins))),
                       description=description)
            row.update({f"tier_{i+1}": v for i, v in enumerate(tiers + [""] * (5 - len(tiers)))})
            entries.append(row)
    return entries


def prism_classes(book, data):
    final, eligible = pools(book, data)
    rows = []
    for key, unit in sorted(final.items()):
        if unit["grade"] != "prism":
            continue
        ability = unit["primary"]
        pool = data["awakening_owners"][key]["candidates"]
        unique = [k for k in pool if eligible[k] == [key]]
        rows.append(dict(owner=key, unit=unit["name"], faction=unit["faction"], skill=ability,
                         skill_effect=text(data["skills"][ability]["description_en"]),
                         donor_imprint=unit["signature"], slots=unit["slots"],
                         choices=" ".join(pool), exclusive=" ".join(unique),
                         exclusive_at_III=" | ".join(
                             k + " " + text(data["awakenings"][k]["texts_en"]["3.text"]) for k in unique)))
    return rows


def generate(folder: Path):
    book, data = tables()
    rows = effects(book, data)
    classes = prism_classes(book, data)
    folder.mkdir(parents=True, exist_ok=True)
    write_csv(folder / "damage_sources.csv", rows)
    write_csv(folder / "prism_classes.csv", classes)
    return len(rows), len(classes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEST)
    print("%d indexed effects and %d final Prism classes" % generate(parser.parse_args().out))
