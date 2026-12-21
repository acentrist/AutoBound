"""Validate the Lab stream, join it to its catalog, and publish versioned evidence."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

import analyze
import rules
import verification
import study
import encounters
import interactions
import query
import screens
import wheel
import wave_events
import sessions
import auras
import awakening
import lookup
import delivery
import budget
import offers
import assembled
import core_path
import transactions
import formations
import rarity
import poison
import progression
import responses
import stones
import traits
import journey
import road
import growth
import comeback
import equipment
import support
import settlement
import jackpot
import allocation
import evidence
import donors
import trios
import streams
import forecast
import spin_path
import zones
import relay
import triggers
import draws
import timing
import awards
import seal

HERE = Path(__file__).resolve().parent
REQUIRED = set("""
    run_initial entry_guard overflow hire carry chain reveal market_cycle bounty bounty_hits carry_value road
    lever_test draw_income echo_late grade_trials field_map
    trait_weights trait_controls trait_deals trait_trials
    stand_catalog stand_receipts stone_receipts quest_hands quest_pairs card_cycle quest_history
    research_profiles unlock_effects prism_routes door_rewards door_fate door_seeds wave_scores
    formations poison_pulses
    core_actions shop_actions admitted_cash slot_limits
    core_counts core_eligibility core_bands core_later core_windows core_guarantees shop_bands reroll_prices
    wave_income wave_cash wave_donors leaf_history leaf_admission absorb_receipts poor_wins
    payout_delivery payout_followups
    callback_links awakening_hands awakening_orders awakening_ranges awakening_effects awakening_responses
    arrow_rain awakening_delivery
    aura_pairs aura_falls revival_chains seraph_teams
    session_trials funded_trials spin_budget spin_discounts clock_settlement assist_gates paid_steps spore_carry
    waves depths enemies endless_samples branches roster power growth signatures factions
    slot_patterns slot_cases assists luck awakening_trials item_levels core_filters stone_rules
    quest_contexts trait_rolls door_samples
    combat_samples hit_traces conditional_samples item_opening item_pairs trait_opening
    awakening_parameters awakening_gate jackpot_payout stone_draws quest_matrix
    core_spins core_pairs crown_weights bloodline jackpot_nudge jackpot_x2
    imprint_paths imprint_choices absorb_inputs prism_five absorb_growth absorb_conversion
    promotion_gate imprint_combat shop_rules shop_draws echo_targets core_draws
    faction_teams miracle boss_combat tribe_effects door_choices elite_effects shade_trials
    blast_actions setup_trials correction_patterns correction_weights luck_state
    quest_events quest_roster quest_battles quest_boards quest_windows quest_balance stone_locks stone_spins
    combat_controls equipment_repeats item_combat trait_combat
    manuals gear_forms golem_stats shield_chain bloom_hits support legion hammer_time golden_delivery
    unbound_test trios
    random_path
    forecast draw_order
    zones zone_rolls placements
    contact_triggers counter_trigger slot_cost follow dot_relay banner
    trait_trigger cloak
    draw_pairs draw_repeat phase_draw
    field_timing wipe enemy_contact
    jackpot_setup windfall seal_order
    ranked_source fortify_contact amplify_area
    torch_geometry forced_layouts hot_rows mirror_fill nudge_preview
    upgrade_tree quest_room mass_order mass_sequence breach_upgrades
    breach_counts breach_flags empty_roster consecutive_breaches
    core_capacity sudden_death wave_ledger wave_results wave_entry overtime overtime_hits
    awakening_combat gear_levels spore_weights clover_cells
    extra_patterns golden_claims repeat_wins echo_usage spin_economy rescue_patterns swap_actions
    respin_actions loss_order hammer_stops nudge_effects
    grade_pity note_alignment selection_rules spin_trials spore_trials torch_trials
""".split())
OBSERVATIONS = {"random_path", "stream_tests",
                "placements", "placement_rates",
                "contact_triggers", "follow",
                "trait_trigger", "cloak",
                "field_timing", "wipe", "enemy_contact",
                "windfall", "jackpot_setup",
                "amplify_area", "area_pairs",
                "trios", "trio_rates", "trio_pairs", "trio_interactions", "unbound_test", "unbound_pairs", "coverage", "prism_allocation", "equipment_draws", "bloom_hits", "hammer_time", "hammer_summary",
                "golden_delivery", "golden_grants", "echo_late", "grade_trials", "grade_rates", "grade_pairs",
                "lever_test", "lever_rates", "draw_income", "hire", "carry", "chain", "reveal", "road", "road_samples", "road_rates", "road_pairs", "road_panels", "road_training", "prism_growth", "prism_groups",
                "target_windows", "target_counts", "seal_events",
                "trait_deals", "trait_trials", "card_cycle", "stone_receipts", "formations", "formation_rates", "formation_pairs", "poison_pulses", "poison_rules",
                "awakening_responses", "awakening_deltas", "arrow_rain", "awakening_delivery", "arrow_conditions",
                "core_counts", "core_windows", "awakening_effects", "awakening_ranges", "payout_delivery", "payout_followups", "delivery_totals",
                "identifier_index", "aura_falls", "revival_chains", "seraph_teams",
                "funded_rates", "funded_trials", "session_rates", "session_trials", "breach_counts", "breach_flags", "empty_roster", "consecutive_breaches",
                "wave_entry", "sudden_death", "overtime_hits", "wave_samples", "endless_samples", "door_samples", "combat_samples", "skill_observations",
                "conditional_samples", "jackpot_nudge", "peddler_samples", "core_positions", "hit_traces",
                "spin_trials", "spore_trials", "torch_trials", "trial_rates",
                "shop_draws", "core_draws", "imprint_combat", "boss_combat", "miracle",
                "combat_controls", "equipment_repeats", "item_combat", "trait_combat", "equipment_observations",
                "forced_layouts", "layout_diagnostics", "mirror_fill", "nudge_preview",
                "awakening_combat", "awakening_observations", "torch_comparison",
                "imprint_observations", "shade_trials", "blast_actions", "setup_trials", "shade_hits", "quest_deals",
                "clover_samples", "stone_spins", "respin_actions", "hammer_stops", "nudge_effects"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON field")
    require("$nonfinite" not in obj, "Non-finite value from Lua")
    return obj


def finite(value):
    number = float(value)
    require(math.isfinite(number), "JSON number overflow")
    return number


def reject(value):
    raise ValueError(f"Non-finite JSON number {value}")


def parse(raw: bytes) -> tuple[dict, dict]:
    require(0 < len(raw) < query.RAW_LIMIT, "Invalid input size")
    records = {}
    # Decode each suite separately. A long multi-language run should not
    # allocate a second decoded copy of the entire instrument stream.
    for line in raw.split(b"\n"):
        if not line:
            continue
        row = json.loads(line.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject, parse_float=finite)
        require(isinstance(row, dict) and set(row) == {"name", "data"} and isinstance(row["name"], str),
                "Invalid record format")
        name = row["name"]
        require(re.fullmatch(r"[a-z0-9_]+", name) and name not in records, "Duplicate or invalid suite")
        data = row["data"]
        if isinstance(data, dict) and "error" in data:
            raise ValueError(f"Suite {name} failed: {data['error']}")
        records[name] = data
    require(list(records)[:1] == ["meta"] and list(records)[-1:] == ["done"], "Incomplete stream")
    meta = records.pop("meta")
    footer = records.pop("done")
    require(meta["schema"] == 2 and meta["stage"] == 1, "Wrong schema or stage")
    require(footer["count"] == len(records), "Bad footer count")
    require(set(records) == REQUIRED, f"Missing or new suites: {sorted(REQUIRED ^ records.keys())}")
    require(all(records.values()), "Empty suite")
    return meta, records


def write(path, value):
    # Stable UTF-8 and LF even when invoked on Windows.
    if path.stem in {"road", "seal_events", "prism_growth", "prism_allocation", "windfall",
                     "target_windows", "jackpot_setup", "grade_trials", "jackpot_model", "draw_pairs", "phase_draw"}:
        # Keep a reviewable line per ID even in large panels.
        def dump(v):
            return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        text = "{\n" + ",\n".join("  "+dump(k)+":"+dump(value[k]) for k in sorted(value)) + "\n}"
    else:
        text = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
    path.write_bytes((text + "\n").encode("utf-8"))


def load_catalog(directory):
    manifest = analyze.read(directory / "manifest.json")
    require(manifest["app_id"] == 4459590 and manifest["stage"] == 1, "Unexpected game or stage")
    raw = directory / "raw" / "tables.tsv"
    require(analyze.digest(raw) == manifest["sha256"], "Catalog fingerprint mismatch")
    # Regenerate every join from the raw export. A stale edited file cannot silently change the result.
    tables, metadata = analyze.parse(raw)
    catalog = analyze.normalize(tables, metadata)
    require(all(analyze.read(directory / (k + ".json")) == v for k, v in catalog.items()),
            "Catalog outputs differ from the raw export")
    return manifest, catalog


def lists(t):
    """Lua's empty table has no array/object tag. Normalize known array positions only."""
    if t == {}:
        return []
    require(isinstance(t, list), "Expected array")
    return t


def flatten(rows, catalog, picker):
    names = catalog["character_aliases"]["names"]
    chars = catalog["characters"]
    basics = {r["symbol"]: r["option"] for r in picker if r["grade"] == "normal" and r["rank"] == 1}
    # Include the stat-table-free base classes and Jester.
    forms = {}

    def add(row, code, parent, edges):
        require(code not in forms, f"Duplicate form {code}")
        unit = {k: v for k, v in row.items() if k not in {"choices", "next"}}
        names_to_try = [row.get(k) for k in ("subclassKey", "subclass", "id", "subclassName", "name")]
        if row["rank"] == 1 and row["grade"] == "normal":
            base = basics.get(row["sym"], {})
            names_to_try += [base.get("id"), base.get("name")]
        key = next((k for k in names_to_try if k in chars), None)
        label = chars.get(key, {}).get("name_en") or next((names[k] for k in names_to_try if k in names), None)
        if not label and row.get("primary"):
            label = catalog["skills"][row["primary"]].get("ownerKey")
        unit.update(code=code, name_en=label, stat_key=key, parent=parent, promotions=edges)
        unit["skills"] = lists(row["skills"])
        forms[code] = unit

    for family in rows:
        base = f"{family['sym']}/{family['grade']}"
        mids = lists(family["choices"])
        mid_codes = [f"{base}/2.{i}" for i in range(1, len(mids)+1)]
        add(family, base + "/1", None, mid_codes)
        for idx, mid in enumerate(mids, 1):
            leaves = lists(mid["next"])
            final_codes = [f"{base}/3.{idx}.{j}" for j in range(1, len(leaves)+1)]
            add(mid, mid_codes[idx-1], base + "/1", final_codes)
            for code, leaf in zip(final_codes, leaves):
                add(leaf, code, mid_codes[idx-1], [])
    return forms


def equivalent(actual, expected):
    if type(expected) in (float, int):
        return type(actual) in (int, float) and math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-25)
    return actual == expected and type(actual) is type(expected)


class Checks:
    def __init__(self):
        self.totals = Counter()
        self.failures = Counter()
        self.examples = []

    def check(self, suite, at, actual, expected):
        self.totals[suite] += 1
        if not equivalent(actual, expected):
            self.failures[suite] += 1
            if self.failures[suite] <= 10:
                self.examples.append(dict(suite=suite, at=at, actual=actual, expected=expected))

    def fields(self, suite, at, row, expected):
        for key, value in expected.items():
            self.check(suite, f"{at}/{key}", row.get(key), value)

    def report(self):
        return dict(checks=sum(self.totals.values()), failed=sum(self.failures.values()),
                    totals=dict(self.totals), failures=dict(self.failures), examples=self.examples)


def audit(data, catalog):
    c = Checks()
    test = c.check
    for name, count in {"waves": 1000, "growth": 1001, "power": 420, "depths": 101,
                        "luck": 1280, "quest_contexts": 88, "door_samples": 40}.items():
        test("sample_counts", name, len(data[name]), count)
    for suite, reference in [("core_filters", "cores"), ("item_levels", "items_stage1"),
                             ("trait_rolls", "traits"), ("factions", "factions"),
                             ("awakening_trials", "awakening_owners")]:
        test("join", suite, sorted(data[suite]), sorted(catalog[reference]))
    test("join", "stones", sorted(data["stone_rules"]["stones"]), sorted(catalog["stones"]))
    for i, x in enumerate(data["waves"], 1):
        test("sequence", i, x["wave"], i)
        c.fields("wave", i, x, rules.wave(i, x.get("tribes", []), catalog["endless"]))
        if i <= 30:
            test("wave_source", i, x["source"], i)
        elif i % 10 == 0:
            test("wave_source", i, x["source"], 30 if x["gatekeeper"] else 10 * (1 + (i//10 - 1) % 3))
        elif i % 10 == 5:
            test("wave_source", i, x["source"], 25)
    for start in range(30, 1000, 10):
        block = data["waves"][start:start+10]
        test("wave_source", start+1, sorted(x["source"] for x in block if x["wave"] % 5),
             catalog["endless"]["NORMAL_WAVES"])
    for i, row in enumerate(data["depths"]):
        c.fields("depth", i, row, dict(depth=i, **rules.depth(i)))
    for i, row in enumerate(data["growth"]):
        c.fields("growth", i, row, dict(input=i, **rules.growth(i)))
    for i, row in enumerate(data["power"]):
        expected = rules.power(row["hp"], row["atk"], row["rate"])
        if row["rate"] > 0:
            expected["combat"] = expected["power"]
        c.fields("power", i, row, expected)
    for i, row in enumerate(data["luck"]):
        chance = rules.correction(row["wave"], row["spin"], row["losses"])
        c.fields("correction", i, row, dict(combined=chance, ineligible=0))
    patterns = data["slot_patterns"]
    test("slots", "patterns", patterns["patterns"], 115179)
    test("slots", "mismatches", patterns["mismatches"], 0)
    test("slots", "pattern counts", sum(sum(v["lines"]) for v in patterns["shapes"].values()),
         patterns["patterns"])
    test("slots", "paylines", [[(y-1)*3+x-1 for y, x in line] for line in patterns["lines"]],
         [list(seq) for seq in rules.LINES])
    for grid, v in data["slot_cases"].items():
        lines, grid_jackpot = rules.evaluate(grid)
        for part in (v, v["longForm"]):
            test("slots", grid, lists(part["lines"]), list(lines))
            test("slots", grid+"/first", part.get("first"), next(iter(lines.values()), None))
            test("slots", grid+"/grid", part["gridJackpot"], grid_jackpot)
        test("slots", grid+"/result", v["resultJackpot"], grid_jackpot)
    for grid, v in data["assists"].items():
        for i, case in enumerate(v["nudge"]):
            test("nudge", f"{grid}/{i}", "".join(sum(case["grid"], [])),
                 rules.nudge(grid, case["col"], case["direction"], case["cycle"]))
        for i, case in enumerate(v["blast"]):
            test("blast", f"{grid}/{i}", "".join(sum(case["grid"], [])),
                 rules.blast(grid, case["symbol"], case["rise"]))
    dist = data["slot_distribution"]
    test("slots", "board count", dist["represented_boards"], 7**9)
    test("slots", "probability mass", sum(dist["lines"]), 1.0)
    forms = data["forms"]
    for k, source in [("stat_key", "characters"), ("primary", "skills"), ("owner", "awakening_owners")]:
        test("join", k, sorted({u[k] for u in forms.values() if u.get(k)}), sorted(catalog[source]))
    for code, form in forms.items():
        test("forms", code+"/label", bool(form["name_en"]), True)
        if form["stat_key"]:
            base = catalog["characters"][form["stat_key"]]["base"]
            c.fields("forms", code, form, dict(maxhp=base["hp"], dmg=base["atk"]))
        if form.get("primary"):
            test("forms", code+"/primary", form["primary"] in form["skills"], True)
        for dst in form["promotions"]:
            test("forms", dst+"/parent", forms[dst]["parent"], code)
            test("forms", dst+"/rank", forms[dst]["rank"], form["rank"]+1)
    candidates = set()
    for owner, result in data["awakening_trials"].items():
        expected_pool = catalog["awakening_owners"][owner]["candidates"]
        test("awakening", owner+"/identity", result["identity"], owner)
        test("awakening", owner+"/pool", sorted(result["pool"]), sorted(expected_pool))
        test("awakening", owner+"/coverage", sorted(result["firstChoices"]), sorted(expected_pool))
        candidates.update(result["firstChoices"])
        for candidate, choice in result["firstChoices"].items():
            c.fields("awakening", f"{owner}/{candidate}", choice,
                     dict(accepted=True, stage=1, level=1, has=True))
        for n, accepted in result["thresholds"].items():
            test("awakening", f"{owner}/level/{n}", accepted, int(n) >= 30)
        test("awakening", owner+"/steps", len(result["steps"]), 3)
        for j, step in enumerate(result["steps"], 1):
            c.fields("awakening", f"{owner}/{j}", step, dict(accepted=True, invalidChoice=False,
                     stage=j, level=j, repeatOffer=step["offered"]))
            test("awakening", f"{owner}/{j}/all", sorted(step["levels"].values()), [j]*j)
            for n, accepted in step["nextEligible"].items():
                test("awakening", f"{owner}/{j}/next/{n}", accepted,
                     j < 3 and int(n) >= (30, 60, 100)[j])
    test("join", "awakening candidates", sorted(candidates), sorted(catalog["awakenings"]))
    for k, row in data["core_filters"].items():
        machine = catalog["cores"][k].get("machine")
        c.fields("core_filter", k, row, dict(blast=machine != "nudge", nudge=machine != "blast"))
    for k, row in data["item_levels"].items():
        cap = catalog["items_stage1"][k]["maxLevel"]
        test("item", k+"/cap", row["cap"], cap)
        test("item", k+"/samples", len(row["levels"]), cap+1)
        for j, v in enumerate(row["levels"], 1):
            c.fields("item", f"{k}/{j}", v, dict(owned=True, maxed=j >= cap))
    for k, row in data["trait_rolls"].items():
        test("trait", k+"/mass", row["mass"], 1.0)
        for j, v in enumerate(row["variants"]):
            if v.get("id"):
                test("trait", f"{k}/{j}", v.get("value"), v.get("expected"))
    for k, row in data["stone_rules"]["stones"].items():
        test("stone", k+"/mass", sum(row.get("effective", {}).values()) + row.get("special", 0), 1)
    for idx, row in enumerate(data["quest_contexts"]):
        test("quest", idx, sorted(row["available"]), sorted(catalog["quests"]))
    verification.validate(c, data, catalog)
    encounters.validate(c, data, catalog)
    interactions.validate(c, data, catalog)
    wheel.validate(c, data)
    wave_events.validate(c, data)
    sessions.validate(c, data, catalog)
    delivery.validate(c, data, catalog)
    budget.validate(c, data)
    offers.validate(c, data, catalog)
    assembled.validate(c, data)
    core_path.validate(c, data)
    transactions.validate(c, data, catalog)
    poison.validate(c, data, catalog)
    formations.validate_map(c, data["field_map"])
    formations.validate(c, data, catalog)
    trios.validate(c, data, catalog)
    zones.validate(c, data, catalog)
    rarity.validate(c, data, catalog)
    progression.validate(c, data, catalog)
    auras.validate(c, data, catalog)
    awakening.validate(c, data, catalog)
    lookup.validate(c, data, catalog)
    responses.validate(c, data, catalog)
    stones.validate(c, data, catalog)
    traits.validate(c, data, catalog)
    journey.validate(c, data, catalog)
    comeback.validate(c, data)
    comeback.validate_echo(c, data["echo_late"])
    road.validate(c, data, catalog)
    growth.validate(c, data)
    allocation.validate(c, data)
    screens.validate_awakenings(c, data, catalog)
    screens.validate_loadouts(c, data, catalog)
    screens.validate_skills(c, data, catalog)
    equipment.validate(c, data, catalog)
    support.validate(c, data, catalog)
    settlement.validate(c, data)
    jackpot.validate_model(c, data, catalog)
    awards.validate(c, data, catalog)
    seal.validate_order(c, data["seal_order"])
    donors.validate(c, data, catalog)
    timing.validate(c, data)
    draws.validate(c, data, catalog)
    forecast.validate(c, data, catalog)
    spin_path.validate_order(c, data['draw_order'])
    c.check('draw_order', 'summary', data['draw_order_summary'], spin_path.order_view(data['draw_order']))
    streams.validate(c, data, catalog)
    triggers.validate(c, data, catalog)
    relay.validate(c, data, catalog)
    evidence.validate(c, data)
    query.check(c, data["reference"], data, catalog)
    return c.report()


def normalize(records, catalog):
    data = deepcopy(records)
    data["wave_samples"] = {str(x["wave"]): x.pop("observation") for x in data["waves"]}
    data["forms"] = flatten(data["branches"], catalog, data["roster"])
    data["slot_distribution"] = rules.distribution(data["slot_patterns"], catalog["constants"]["slot"]["symbolWeights"])
    for group in data["assists"].values():
        group["blastable"] = lists(group["blastable"])
    for sample in data["endless_samples"]:
        sample["enemies"] = lists(sample["enemies"])
    for form in data["roster"]:
        form["skills"] = lists(form["skills"])
        form["promotions"] = lists(form["promotions"])
        form["battle"]["skillIds"] = lists(form["battle"]["skillIds"])
    random_items = {i for i, d in catalog["items_stage1"].items() if d["key"] == "PeddlersPack"}
    samples = {}
    for key, value in list(data["item_pairs"].items()):
        if set(key.split("+")) & random_items:
            samples[key] = data["item_pairs"].pop(key)
    for sym, row in data["item_opening"].items():
        for key in random_items:
            samples[sym + "/" + key] = row["items"].pop(key)
    data["peddler_samples"] = samples
    positions = {}
    for i, core in data["core_spins"].items():
        cases = {name: t["modifiers"] for name, t in core["cases"].items()}
        cases.update({str(n): t for n, t in enumerate(core["sequence"], 1)})
        for case, spin in cases.items():
            recorded = {key: spin[key] for key in ["forceCells", "forceJokerCell", "forceJokerCells", "goldenCell"]
                        if spin.get(key)}
            if recorded:
                positions[f"{i}/{case}"] = recorded
                for key, value in recorded.items():
                    if isinstance(value, list):
                        spin[key] = sorted([x.get("symbol", "Joker") for x in value])
                    else:
                        spin[key] = True
    data["core_positions"] = positions
    # Lua iterates the six weights in hash-table order, which changes the last few bits.
    # Keep the exact original stream. Round only this derived percentage projection.
    for cases in data["crown_weights"].values():
        for row in cases.values():
            row["projection"] = {k: round(v, 12) for k, v in row["projection"].items()}
    for cases in data["spore_weights"]["blast"].values():
        for row in cases.values():
            for phase in ("active", "following"):
                row[phase] = {k: round(v, 12) for k, v in row[phase].items()}
    data["deal_odds"] = offers.summary(data, catalog)
    data["awakening_odds"] = awakening.summary(data["awakening_orders"])
    data["opener_models"] = study.scenarios(catalog)
    data["trial_rates"] = study.trial_rates(data)
    data["session_rates"] = sessions.summarize(data["session_trials"])
    data["funded_rates"] = sessions.summarize(data["funded_trials"])
    data["set_odds"] = assembled.study(data, catalog, [
        "reference", "torchCandle", "torchReverse", "tornCandle", "hotSecond", "tornHot",
        "freshClover", "goldOnly", "tornSeed", "tornGold", "tornWild", "tornClover"])
    data["core_paths"] = core_path.study(data, catalog)
    data["delivery_totals"] = delivery.summary(data)
    data["recovery_profiles"] = study.recovery_profiles(data, catalog)
    data["imprint_observations"] = study.imprint_observations(data)
    data["equipment_observations"] = screens.summarize_loadouts(data)
    data["skill_observations"] = screens.skill_observations(data, catalog)
    data["awakening_observations"] = screens.summary_of_awakening(data)
    data["torch_comparison"] = wheel.compare(data, catalog)
    data["layout_diagnostics"] = wheel.layout_stats(data)
    data["conditioned_openers"] = wheel.loadouts(catalog)
    interactions.separate(data)
    interactions.separate_shade(data)
    data["aura_rules"] = auras.summarize(data)
    data["awakening_deltas"] = responses.summarize(data, catalog)
    data["arrow_conditions"] = responses.rain_summary(data["arrow_rain"])
    data["identifier_index"] = lookup.summarize(data, catalog)
    transactions.normalize(data, catalog)
    poison.normalize(data)
    formations.normalize(data)
    trios.normalize(data)
    zones.normalize(data)
    rarity.normalize(data)
    progression.normalize(data)
    data["stone_summary"] = stones.summary(data, catalog)
    data["panel_counts"] = stones.hand_sizes(data, catalog)
    traits.normalize(data, catalog)
    road.normalize(data)
    growth.normalize(data, catalog)
    allocation.normalize(data)
    equipment.normalize(data)
    settlement.normalize(data)
    jackpot.normalize(data, catalog)
    data["lever_rates"] = comeback.summary(data["lever_test"])
    donors.normalize(data, catalog)
    draws.normalize(data, catalog)
    forecast.normalize(data)
    data['draw_order_summary'] = spin_path.order_view(data['draw_order'])
    streams.normalize(data)
    data["reference"] = query.reference(data, catalog)
    data["coverage"] = evidence.create(data)
    data["audit"] = audit(data, catalog)
    return data


def compact_change(entry):
    """Bound example size even when a complete dataset is added or removed."""
    def clip(value):
        if isinstance(value, (list, dict)):
            s = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            if len(s) > 600:
                return {"entries": len(value), "bytes": len(s), "sha256": hashlib.sha256(s).hexdigest()}
        return value
    return {k: clip(v) for k, v in entry.items()}


def differences(previous, data):
    report = dict(previous=previous.name if previous else None, changed={}, observations={})
    if not previous:
        return report
    prior = analyze.read(previous/"manifest.json")
    require(prior["stage"] == 1 and prior["schema"] in (1, 2) and prior["app_id"] == 4459590,
            "Incompatible reference")
    for k in sorted(set(prior["files"]) | data.keys()):
        require(re.fullmatch(r"[a-z0-9_]+", k), "Invalid prior suite")
        if k in prior["files"]:
            old_path = previous / (k + ".json")
            require(analyze.digest(old_path) == prior["files"][k], "Previous evidence changed: " + k)
            before = analyze.read(old_path)
        else:
            before = None
        now = data.get(k)
        if before == now:
            continue
        # Enumerate top-level array indices for useful paths. Do not include a
        # multi-megabyte copy of the old and new wave series for one changed row.
        def rows(x):
            return {str(i): row for i, row in enumerate(x)} if isinstance(x, list) else x
        if k == "audit" and before and now:
            # The number of successful checks can depend on sample size and observed transitions.
            counts = sorted(g for g in before["totals"].keys() | now["totals"].keys()
                            if before["totals"].get(g) != now["totals"].get(g))
            report["observations"]["checks_by_group"] = dict(changed_rows=len(counts), example_keys=counts[:10])
            def contract(v):
                return {p: t for p, t in v.items() if p not in {"checks", "totals"}} | {"groups": sorted(v["totals"])}
            before, now = contract(before), contract(now)
            if before == now:
                continue
        if k in OBSERVATIONS:
            old, new = rows(before) or {}, rows(now) or {}
            ids = [i for i in sorted(old.keys() | new.keys()) if old.get(i) != new.get(i)]
            report["observations"][k] = dict(changed_rows=len(ids), example_keys=ids[:10])
        else:
            count, examples = 0, []
            for change in analyze.changes(rows(before), rows(now)):
                count += 1
                if count <= 25:
                    examples.append(compact_change(change))
            report["changed"][k] = dict(count=count, examples=examples)
    return report


def load_raw(path):
    require(0 < path.stat().st_size < query.RAW_LIMIT, "Invalid stream size")
    if path.suffix == ".gz":
        with gzip.open(path, "rb") as f:
            return f.read(query.RAW_LIMIT)
    return path.read_bytes()


def publish(raw_path, catalog_dir, out, previous=None):
    raw = load_raw(raw_path)
    meta, records = parse(raw)
    source, catalog = load_catalog(catalog_dir)
    for key in ("version", "hotfix", "love"):
        require(meta[key] == source[key], "Catalog/runtime mismatch: " + key)
    require(meta["luajit"] == source["lua"], "LuaJIT mismatch")
    require(meta.get("catalog_sha256") == source["sha256"], "Catalog and Lab stream are from different captures")
    build = source["steam_build"]
    require(build.isdecimal(), "Non-numeric Steam build")
    data = normalize(records, catalog)
    sha = hashlib.sha256(raw).hexdigest()
    out.mkdir(exist_ok=True, parents=True)
    dest = out / f"mechanics-{build}-{sha[:12]}"
    fingerprint = {p.name: analyze.digest(p) for p in (HERE/"Lab").glob("*.lua")}
    require(fingerprint, "No Lab files")
    for name, digest in fingerprint.items():
        require(source.get("files", {}).get("Lab/"+name) == digest,
                f"Wrong Lab sources for this catalog: {name}")
    meta.update(app_id=4459590, steam_build=build, catalog=catalog_dir.name,
                catalog_sha256=source["sha256"], raw_sha256=sha, lab=fingerprint,
                analyzer={p:analyze.digest(HERE/p) for p in [
                    "measure.py", "rules.py", "analyze.py", "verification.py", "study.py", "encounters.py",
                    "interactions.py", "query.py", "screens.py", "wheel.py", "wave_events.py", "sessions.py",
                    "auras.py", "lookup.py", "awakening.py", "delivery.py", "budget.py", "offers.py", "assembled.py", "transactions.py",
                    "formations.py", "poison.py", "core_path.py", "progression.py", "responses.py", "stones.py", "traits.py",
                    "journey.py", "road.py", "comeback.py", "rarity.py", "growth.py",
                    "equipment.py", "support.py", "settlement.py", "allocation.py", "jackpot.py", "evidence.py", "seal.py", "donors.py", "trios.py", "streams.py", "forecast.py", "spin_path.py", "zones.py", "relay.py", "triggers.py", "draws.py", "timing.py", "awards.py"]},
                catalog_outputs={k: analyze.digest(catalog_dir/(k+".json")) for k in catalog},
                observations=sorted(OBSERVATIONS))
    if previous is None:
        candidates = [m for m in out.glob("mechanics-*/manifest.json") if m.parent != dest]
        if candidates:
            previous = max(candidates, key=lambda p: p.stat().st_mtime_ns).parent
    tmp = Path(tempfile.mkdtemp(dir=out, prefix=".building-"))
    try:
        (tmp/"raw").mkdir()
        (tmp/"raw"/"results.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
        for k, v in data.items():
            write(tmp/(k+".json"), v)
        meta["files"] = {k: analyze.digest(tmp/(k+".json")) for k in data}
        write(tmp/"manifest.json", meta)
        diff = differences(previous, data)
        write(tmp/"changes.json", diff)
        if dest.exists():
            require(meta == analyze.read(dest/"manifest.json"), "Immutable snapshot already exists. Choose a new --out")
            require(load_raw(dest/"raw"/"results.jsonl.gz") == raw, "Existing raw capture was changed")
            for k, digest in meta["files"].items():
                require(analyze.digest(dest/(k+".json")) == digest, "Existing file was changed: "+k)
        else:
            tmp.rename(dest)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    print(dest)
    print("Checks", data["audit"]["checks"], "Failures", data["audit"]["failed"])
    print("Changed rule data", sorted(diff["changed"]), "Sample changes", sorted(diff["observations"]))
    if data["audit"]["failed"]:
        print("Review", dest/"audit.json")
        return 2
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--catalog", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=HERE/"output")
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    raise SystemExit(publish(args.results, args.catalog, args.out, args.previous))
