"""Per-definition coverage of Stage 1 screens. Counters describe evidence, never efficacy."""
from __future__ import annotations

from collections import Counter

from autobound.catalog import query

# Sources with a deliberate perturbation, a trigger or a transaction. The reference
# card must also point to a case in that source. This keeps arbitrary co-occurrences
# in the formation/policy panel out of the targeted-test column.
TARGETS = {
    "item": {"follow", "dot_relay", "banner", "zones", "placement_rates", "contact_triggers", "cloak", "manuals", "gear_forms", "bloom_hits", "shield_chain", "golem_stats"},
    "trait": {"counter_trigger", "slot_cost", "contact_triggers", "trait_trigger", "manuals", "absorb_receipts", "slot_limits", "bounty", "bounty_hits"},
    "skill": {"contact_triggers", "conditional_samples", "support", "legion", "bloom_hits"},
    "imprint": {"aura_rules", "poison_rules", "poison_pulses", "unbound_test", "donor_sources", "area_pairs", "fortify_contact"},
    "core": {"spore_weights", "core_actions", "paid_steps", "echo_usage", "nudge_preview",
             "mirror_fill", "hammer_summary", "windfall", "golden_grants", "spore_carry",
             "hot_rows", "leaf_history", "admitted_cash", "respin_actions", "assist_gates",
             "clover_cells", "spin_discounts", "lever_rates", "payout_delivery", "draw_income",
             "wave_donors", "random_inputs", "seal_order", "wave_cash", "payout_followups", "echo_late"},
    "form": {"manuals", "gear_forms", "prism_routes", "ranked_source"},
    "quest": {"quest_events", "quest_battles", "quest_roster", "quest_balance"},
    "owner": {"awakening_responses", "awakening_effects", "prism_routes"},
    "awakening": {"awakening_responses", "awakening_effects", "awakening_delivery"},
    "stone": {"stone_receipts", "stone_locks", "stone_spins"},
    "enemy": {"enemy_contact","boss_combat"},
    "host": {"tribe_effects"},
    "elite": {"elite_effects", "shade_hits"},
    "faction": {"factions", "faction_teams"},
    "upgrade": {"research_profiles", "lever_rates", "breach_upgrades"},
    "wave": {"field_timing", "wipe", "wave_entry", "wave_ledger", "wave_results", "overtime", "overtime_hits"},
}


def signals(cases):
    """Nonzero values counted at most once per measurement name and case."""
    counters = Counter()
    touched = 0
    for fields in cases:
        keys = {k for k, value in fields.items() if value}
        counters.update(keys)
        touched += bool(keys)
    return dict(cases=len(cases), changed=touched, fields=dict(sorted(counters.items())))


def gear(data, kind, key):
    levels = data["equipment_observations"][kind][key]
    samples = [x for tier in levels if not tier.get("unavailable") for x in tier.values()]
    return dict(**signals([x["delta"] for x in samples]),
                unavailable=sum(bool(t.get("unavailable")) for t in levels),
                repeat_drift=sum(bool(x["repeat_changes"]) for x in samples),
                random_drift=sum(x["draw_difference"] != 0 for x in samples),
                requests=sum(x.get("requests", 0) for x in samples))


def screen(data, card):
    kind, key = card["kind"], card["id"]
    if kind in ("item", "trait"):
        return "combat difference", gear(data, kind, key)
    if kind == "imprint":
        samples = [r for panel in data["imprint_observations"].values()
                   for r in panel.get(key, {}).values()]
        direct = [k for k, f in data["forms"].items() if f.get("signature") == key]
        if not direct:
            artificial = [t for t in data["unbound_pairs"].values() if t["imprint"]==key]
            return "artificial assignment", dict(**signals([x["delta"] for x in artificial]), direct_donors=[])
        return "combat difference", dict(**signals([x["delta"] for x in samples]),
                                         direct_donors=sorted(direct))
    if kind == "skill":
        skills = data["skill_observations"][key]
        watched = ("entered", "cooldown_drops", "skill", "heal")
        return "cast or meter", dict(**signals([{k: x[k] for k in watched}
                                                for x in skills["encounters"]]),
                                      primary=len(skills["primary"]), owners=len(skills["owners"]))
    if kind == "core":
        pairs = data["core_pairs"]
        subset = [p for code, p in pairs["pairs"].items() if key in code.split("+")]
        diffs = pairs["singles"][key]
        return "single spin modifier", dict(**signals([diffs.get(str(i+1), {})
                                                        for i in range(len(pairs["baseline"]))]),
                                             pairs=len(subset),
                                             order_delta=sum(p["forward"] != p["reverse"] for p in subset))
    if kind == "awakening":
        x = data["awakening_deltas"][key]
        return "first awakening", dict(cases=x["pairs"], changed=x["changed"], fields=x["channels"])
    if kind == "stone":
        samples = [s for name, s in data["stone_receipts"].items() if name.startswith(key+"/")]
        return "redemption accepted", dict(**signals([dict(used=x["used"]) for x in samples]),
                                           actors=sum(len(x.get("actors", [])) for x in samples))
    if kind == "quest":
        tests = ["events", "quest_roster", "quest_battles"]
        return "quest probes", dict(cases=sum(k in card["evidence"] for k in tests),
                                    probes=[k for k in tests if k in card["evidence"]])
    if kind == "enemy":
        waves = sorted(int(n) for n, r in data["wave_samples"].items() if key in r["enemyList"])
        return "wave list", dict(cases=len(waves), first=waves[:1], last=waves[-1:])
    if kind == "host":
        return "host pairs", dict(cases=sum(key in k.split("|") for k in data["tribe_effects"]))
    if kind == "faction":
        teams = data["faction_teams"].get(key, {})
        return "team sizes", dict(cases=sum(len(teams.get(k, [])) for k in ("distinct", "duplicate")))
    if kind == "form":
        t = data["combat_samples"][key]
        return "arena entry", dict(cases=1+bool(t.get("group")),
                                   primary=t.get("primary"), signature=data["forms"][key].get("signature"))
    return "index", {}


def create(data):
    """Use one key per typed definition. A null changed count means no common metric."""
    result = {}
    for code, card in data["reference"].items():
        kind = card["kind"]
        files = sorted({p.split("/", 1)[1].split(".", 1)[0]
                        for label, p in card["evidence"].items()
                        if label not in {"definition", "coverage"} and p.startswith("lab/")})
        panel, details = screen(data, card)
        targeted = sorted(set(files) & TARGETS.get(kind, set()))
        gaps = []
        if kind == "imprint" and not details["direct_donors"]:
            gaps.append("no direct signature")
        if details.get("unavailable"):
            gaps.append("unavailable variant")
        if details.get("changed") == 0 and details["cases"]:
            gaps.append("no signal in screen")
        if not files:
            gaps.append("no linked test")
        result[code] = dict(kind=kind, id=card["id"], name=card["name"], panel=panel,
                            cases=details.pop("cases", None), changed=details.pop("changed", None),
                            measurements=details, sources=files, targeted=targeted, flags=gaps)
        card["evidence"]["coverage"] = query.pointer("lab", "coverage", code)
    return result


def summary(rows):
    result = {}
    for r in rows.values():
        g = result.setdefault(r["kind"], dict(definitions=0, linked=0, screened=0,
                                               signal=0, quiet=0, targeted=0, flagged=0))
        g["definitions"] += 1
        g["linked"] += bool(r["sources"])
        g["screened"] += bool(r["cases"])
        g["signal"] += bool(r["changed"])
        g["quiet"] += r["changed"] == 0 and bool(r["cases"])
        g["targeted"] += bool(r["targeted"])
        g["flagged"] += bool(r["flags"])
    return dict(sorted(result.items()))


def validate(c, data):
    rows = data["coverage"]
    c.check("coverage", "complete", sorted(rows), sorted(data["reference"]))
    for code, row in rows.items():
        cases, changed = row["cases"], row["changed"]
        c.check("coverage", code+"/key", row["kind"]+":"+row["id"], code)
        c.check("coverage", code+"/bounds", changed is None or 0 <= changed <= cases, True)
        c.check("coverage", code+"/targets", set(row["targeted"]) <= set(row["sources"]), True)
        if row["kind"] in {"quest", "stone", "skill", "core", "awakening", "form", "item"}:
            c.check("coverage", code+"/cases", bool(cases), True)
        if row["kind"] == "imprint":
            c.check("coverage", code+"/path", bool(row["measurements"]["direct_donors"]),
                    row["id"] in data["imprint_paths"])
