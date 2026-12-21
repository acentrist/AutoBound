"""Search the joined Stage 1 index or expand one record and its local evidence."""
from __future__ import annotations

import argparse
from hashlib import sha256
import gzip
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re
import sys

import analyze

HERE = Path(__file__).resolve().parent
CATEGORIES = {
    "form": "forms", "skill": "skills", "faction": "factions",
    "awakening": "awakenings", "owner": "awakening_owners",
    "imprint": "imprints", "trait": "traits", "core": "cores",
    "item": "items_stage1", "quest": "quests", "stone": "stones",
    "enemy": "enemies", "elite": "elites", "host": "hosts", "wave": "waves",
    "upgrade": "upgrade_labels"
}


def pointer(source, file, *where):
    """Logical category followed by an RFC 6901 pointer within that file."""
    path = "".join("/"+str(k).replace("~", "~0").replace("/", "~1") for k in where)
    return f"{source}/{file}.json#{path}"


def reference(data, catalog):
    """Build a cross-index. References are local to this pair of snapshots."""
    records = {}
    forms = data["forms"]
    owner_form = {v["owner"]: k for k, v in forms.items() if v.get("owner")}
    by_name = {v["key"]: k for k, v in catalog["stones"].items()}
    for kind, file in CATEGORIES.items():
        source = "lab" if kind in {"form", "enemy", "wave"} else "catalog"
        collection = data[file] if source == "lab" else catalog[file]
        rows = ((str(x["wave"]), x) for x in collection) if kind == "wave" else collection.items()
        for key, entry in rows:
            title = entry.get("name_en") or entry.get("english") or entry.get("en", {}).get("name") or key
            alias = [entry["key"]] if isinstance(entry.get("key"), str) and entry["key"].isascii() else []
            address = pointer(source, file, int(key)-1 if kind == "wave" else key)
            ref = {"definition": address}
            links = set()
            def link(category, identity):
                if identity:
                    links.add(f"{category}:{identity}")

            def attach(label, dataset, *indices):
                ref[label] = pointer("lab", dataset, *indices)

            if kind in {"form", "owner"}:
                if kind == "form":
                    for mode in ("base", "full"):
                        attach("trait_pool_"+mode, "trait_pools", mode, key)
                target = key if kind == "owner" else entry.get("owner")
                if target:
                    attach("trait_chances", "trait_chances", target)
                for name, route in data["promotion_costs"].items():
                    if route["owner"] == (key if kind == "owner" else entry.get("owner")):
                        attach("route_"+route["mode"], "promotion_costs", name)
                        if route["mode"] == "default":
                            attach("growth", "prism_routes", name)
            if kind in {"trait", "stone"}:
                for name in data["unlock_effects"]:
                    attach("profile_"+name, "unlock_effects", name, kind+"s", key)
            if kind in {"form", "owner", "imprint", "item"}:
                for name, cost in data["formation_costs"].items():
                    if ((kind == "form" and entry.get("owner") in cost["owners"]) or
                        (kind == "owner" and key in cost["owners"]) or
                        (kind == "imprint" and key in cost["donors"]) or
                        (kind == "item" and key in cost["gear"])):
                        attach("team_"+name, "formation_costs", name)
            if kind == "imprint" and key in data["carry_value"]["chains"]:
                attach("inherited", "carry_value", "chains", key)
            if kind == "core":
                for name, policy in data["road_config"].items():
                    if key in policy["opts"]["targets"]:
                        attach("target_"+name, "road_config", name)
                if key in ("07", "15"):
                    for name in data["carry"]:
                        attach("donor_"+name, "carry", name)
                if key == "10":
                    attach("merc_contract", "hire")
            if (kind=="core" and key in ("15", "19")) or (kind=="upgrade" and key=="comebackspin"):
                attach("comeback", "lever_rates")
            if kind=="core" and key=="08":
                attach("essence_credit", "draw_income")
                attach("after_acquisition", "echo_late")
            if kind == "trait" and key == "31":
                attach("bounty_payments", "bounty")
                attach("bounty_sources", "bounty_hits")
            if kind == "form" and entry.get("owner"):
                for grade, case in data["chain"].items():
                    if case["last"].get("owner") == entry["owner"]:
                        attach("training", "chain", grade)
            if kind+":"+key in data["identifier_index"]:
                attach("identifier_uses", "identifier_index", kind+":"+key)
            if key in catalog["unlock_links"].get(kind, {}):
                ref["unlock_node"] = pointer("catalog", "unlock_links", kind, key)
            if kind == "upgrade":
                if key in data["research_profiles"]["names"]:
                    for context in ("only", "allExcept"):
                        attach(context, "research_profiles", context, key)
                for reward, rule in data["upgrade_tree"]["requirements"].items():
                    if key == reward:
                        attach("requirements", "upgrade_tree", "requirements", key)
                        for item in rule["nodes"]:
                            if item in catalog["upgrade_labels"]:
                                link("upgrade", item)
                    if key in rule["nodes"]:
                        link("upgrade", reward)
                if key in {"noviceshield", "comebackspin", "maxhp", "maxhp2"}:
                    attach("base_tests", "breach_upgrades")
                if key == "interest":
                    attach("at_entry", "admitted_cash")
                if key in {"maxunit", "maxunit2", "maxunit3"}:
                    attach("slots", "slot_limits")
                if key in {"itemrefund", "iteminventory", "iteminventory2", "shopdiscount"}:
                    attach("prices", "item_transactions")
                if key == "dormantpower":
                    attach("gate", "awakening_gate")
            elif kind == "form":
                owner = entry.get("owner")
                if owner:
                    alias.append(owner)
                    link("owner", owner)
                    for plan, case in data["grade_inputs"].items():
                        if case["owner"] == owner:
                            attach("rarity_"+plan, "grade_inputs", plan)
                    for datafile in ("prism_five", "imprint_observations", "awakening_observations"):
                        if owner in data[datafile]:
                            attach(datafile, datafile, owner)
                link("form", entry["parent"])
                for target in entry["promotions"]:
                    link("form", target)
                for skill in entry["skills"]:
                    link("skill", skill)
                link("faction", entry.get("faction"))
                link("imprint", entry.get("signature"))
                if entry["stat_key"]:
                    ref["base_stats"] = pointer("catalog", "characters", entry["stat_key"])
                if entry.get("grade") == "prism":
                    attach("bulk_examples", "mass_sequence")
                attach("combat", "combat_samples", key)
            elif kind == "owner":
                link("form", owner_form[key])
                for item in entry["candidates"]:
                    link("awakening", item)
                attach("availability", "awakening_trials", key)
                attach("offers", "awakening_orders", key)
                attach("odds", "awakening_odds", "owners", key)
                attach("parameters", "awakening_parameters", key)
                attach("samples", "awakening_observations", key)
                attach("ranges", "awakening_ranges", key)
                attach("effects", "awakening_effects", key)
                attach("contact", "awakening_responses", key)
            elif kind == "awakening":
                attach("responses", "awakening_deltas", key)
                if key in data["awakening_delivery"]:
                    attach("delivery", "awakening_delivery", key)
                if key == "A20":
                    attach("rain", "arrow_conditions")
                for owner, v in catalog["awakening_owners"].items():
                    if key in v["candidates"]:
                        link("owner", owner)
                        attach(owner, "awakening_parameters", owner, key)
                        attach(owner+"_samples", "awakening_observations", owner, "choices", key)
                        attach(owner+"_ranges", "awakening_ranges", owner, key)
                        attach(owner+"_effects", "awakening_effects", owner, key)
                        attach(owner+"_contact", "awakening_responses", owner, key)
            elif kind in {"skill", "imprint", "faction"}:
                for code, form in forms.items():
                    matches = (key in form["skills"] if kind == "skill" else
                               form.get("signature" if kind == "imprint" else "faction") == key)
                    if matches:
                        link("form", code)
                if kind == "imprint":
                    if key in data["imprint_paths"]:
                        attach("transfers", "imprint_paths", key)
                        for actor in data["imprint_observations"]:
                            attach(actor, "imprint_observations", actor, key)
                    if key == "poison":
                        attach("pulses", "poison_rules")
                        for case in ("100/5/1/13", "100/1/5/13", "100/5/5/37"):
                            attach("refresh_"+case, "poison_pulses", case)
                    if key in ("majesty", "ruin"):
                        attach("stack", "aura_rules", "pairs", key)
                if ((kind == "skill" and key == "celestial_return") or
                        (kind == "imprint" and key in ("undying_soul", "revival"))):
                    attach("return", "aura_rules", "revival")
                    attach("allies", "aura_rules", "distinct")
                if kind == "skill":
                    attach("runtime", "skill_observations", key)
                    if key in data["conditional_samples"]:
                        attach("condition", "conditional_samples", key)
                if kind == "faction":
                    attach("thresholds", "factions", key)
            elif kind == "trait":
                if key == "32":
                    attach("weight", "slot_limits")
                if key in {"12", "13", "18"}:
                    attach("transfer", "absorb_receipts")
                attach("roll", "trait_rolls", key)
                attach("distribution", "trait_controls", "variants", key)
                attach("source", "trait_controls", "isolated", key)
                for owner, modes in data["trait_chances"].items():
                    if key in modes["full"]["all"]:
                        link("owner", owner)
                attach("opening", "trait_opening", key)
                attach("combat", "equipment_observations", "trait", key)
            elif kind == "core":
                for i, t in enumerate(data["core_actions"]):
                    spec = t["config"]
                    if spec.get("old") == key:
                        attach(spec["machine"]+"_"+spec["action"], "core_actions", i)
                if key in {"05", "28"}:
                    attach("at_entry", "admitted_cash")
                if key in {"07", "15", "19", "11"}:
                    attach("transfer", "absorb_receipts")
                    attach("donor_order", "wave_donors")
                if key == "07":
                    attach("next_wave", "wave_cash")
                for machine, rates in data["deal_odds"]["cores"].items():
                    if key in rates:
                        attach("deals_"+machine, "deal_odds", "cores", machine, key)
                attach("machines", "core_filters", key)
                attach("modifiers", "core_spins", key)
                for machine, group in data["echo_usage"].items():
                    if key in group:
                        attach("echo_"+machine, "echo_usage", machine, key)
                if key in {"04", "12", "13", "22", "45"}:
                    attach("spore", "spore_weights", "blast")
                if key in {"33", "35", "36", "37", "39"}:
                    attach("preview", "nudge_preview")
                if key in {"41", "42", "43", "44", "45", "46"}:
                    attach("preview", "mirror_fill")
                if key in {"41", "45"}:
                    attach("rows", "hot_rows")
                if key == "30":
                    attach("cells", "clover_cells")
                if key in data["respin_actions"]:
                    attach("action", "respin_actions", key)
                for test, result in data["trial_rates"]["setup_trials"].items():
                    if key in result["ids"]:
                        attach("scenario_"+test, "trial_rates", "setup_trials", test)
                for test, result in data["funded_rates"].items():
                    if key in result["ids"]:
                        attach("funded_"+test, "funded_rates", test)
                for test, result in data["session_rates"].items():
                    if key in result["ids"]:
                        attach("session_"+test, "session_rates", test)
                        if test in data["set_odds"]:
                            attach("set_"+test, "set_odds", test)
                            for suffix in ("empty", "swap"):
                                attach("path_"+suffix+"_"+test, "core_paths", test+"/"+suffix)
                if key in {"04", "07", "10", "12", "21", "25", "26", "37", "41"}:
                    attach("gates", "assist_gates")
                if key in {"11", "16"}:
                    attach("history", "leaf_history")
                    attach("admission", "leaf_admission")
                    attach("prices", "spin_discounts", key)
                if key == "16":
                    attach("loss", "clock_settlement", "clock")
                if key == "07":
                    attach("sequence", "paid_steps")
                    attach("budget", "spin_budget")
                    for name in ("W9", "W@1", "JJJJJJJJJ", "prior50"):
                        attach("delivery_"+name, "payout_delivery", name)
                if key in {"07", "20", "22", "30"}:
                    for ids in ("07 20 22", "07 20 22 30"):
                        attach("bonus_"+ids, "payout_delivery", ids+"/WJWWWWWWW")
                if key in {"27", "39"}:
                    attach("followup", "payout_followups", "W/"+("torch" if key == "27" else "nudge"))
                if key == "45":
                    attach("carry", "spore_carry")
            elif kind == "item":
                attach("deals", "deal_odds", "items", key)
                attach("levels", "item_levels", key)
                attach("trades", "item_transactions", key)
                for j in data["item_transactions"][key]["samples"]:
                    attach("shop_"+str(j+1), "shop_actions", j)
                attach("bonuses", "gear_levels", key)
                attach("combat", "equipment_observations", "item", key)
                for sym, group in data["item_opening"].items():
                    if key in group["items"]:
                        attach("opening_"+sym, "item_opening", sym, "items", key)
                    else:
                        attach("opening_"+sym, "peddler_samples", sym+"/"+key)
            elif kind == "quest":
                attach("conditions", "quest_matrix", key)
                attach("conflicts", "quest_pairs", key)
                attach("roster_limit", "quest_room", key)
                for machine in ("nudge", "blast"):
                    attach("windows_"+machine, "quest_windows", machine, key)
                if key in data["quest_events"]["quests"]:
                    attach("events", "quest_events", "quests", key)
                for group in ("quest_roster", "quest_battles"):
                    if key in data[group]:
                        attach(group, group, key)
                if key == "C19":
                    attach("balance", "quest_balance")
                    attach("spin", "poor_wins")
                for name, i in by_name.items():
                    if key in catalog["stones"][i]["questRequirements"]["questNumbers"]:
                        link("stone", i)
            elif kind == "stone":
                for i in entry["questRequirements"]["questNumbers"]:
                    link("quest", i)
                attach("rules", "stone_rules", "stones", key)
                attach("summary", "stone_summary", key)
                attach("stand", "stand_receipts", key)
                for tag in data["stone_summary"][key]["cases"]:
                    attach("redeem_"+tag.split("/")[1], "stone_receipts", tag)
                for group in ("stone_locks", "stone_draws", "stone_spins"):
                    attach(group, group, key)
            elif kind == "elite":
                attach("effect", "elite_effects", "single", key)
                if key == "shade":
                    attach("rates", "shade_trials")
                    attach("hits", "shade_hits")
            elif kind == "wave":
                title = "Wave "+key
                attach("panel", "panel_counts", key)
                if entry["door"]:
                    depth = (int(key)-30)//10
                    attach("doors", "door_availability", str(depth))
                    attach("panels", "door_seeds", depth-1)
                    for i, row in enumerate(data["door_fate"]):
                        if row["d"] == depth:
                            attach("panel_"+row["case"], "door_fate", i)
                for group, label in (("formation_rates", "battle"), ("formation_pairs", "comparison"),
                                     ("poison_rules", "poison")):
                    for j, case in data[group].items():
                        if case["wave"] == int(key):
                            attach(label+"_"+j, group, j)
                for i, row in enumerate(data["wave_income"]):
                    if row["config"]["wave"] == int(key):
                        attach("payment_"+str(i+1), "wave_income", i)
                attach("sample", "wave_samples", key)
                attach("threat", "sudden_death", int(key)-1)
                for kind_of_test in ("wave_entry", "wave_ledger", "wave_results", "overtime", "overtime_hits"):
                    if key in data[kind_of_test]:
                        attach(kind_of_test, kind_of_test, key)
                if int(key) <= len(data["empty_roster"]):
                    attach("empty_roster", "empty_roster", int(key)-1)
                for host in entry.get("tribes", []):
                    link("host", host)
            records[kind+":"+key] = dict(kind=kind, id=key, name=title, aliases=sorted(set(alias)-{key}),
                                          links=sorted(links), evidence=ref)
    return records


def resolve(location, lookup):
    address, frag = location.split("#", 1)
    source, file = address.split("/")
    if source not in ("catalog", "lab") or not re.fullmatch(r"[a-z0-9_]+\.json", file):
        raise ValueError("Invalid evidence address")
    obj = lookup(source, file[:-5])
    for raw in frag.split("/")[1:]:
        token = raw.replace("~1", "/").replace("~0", "~")
        obj = obj[int(token)] if isinstance(obj, list) else obj[token]
    return obj


def check(c, refs, data, catalog):
    """Verify all relations and paths, including sampled rows."""
    namespaces = {"catalog": catalog, "lab": data}
    for identifier, card in refs.items():
        unknown = set(card["links"])-refs.keys()
        c.check("reference", identifier+"/links", sorted(unknown), [])
        for k, path in card["evidence"].items():
            try:
                match = resolve(path, lambda group, file: namespaces[group][file]) is not None
            except (IndexError, KeyError, ValueError, TypeError):
                match = False
            c.check("reference", identifier+"/"+k, match, True)


def newest(root=HERE/"output"):
    """Pick the most recent complete audited pair. Skip rejected or legacy captures."""
    for m in sorted(root.glob("mechanics-*/manifest.json"), key=lambda p: p.stat().st_mtime_ns, reverse=True):
        meta = analyze.read(m)
        if "reference" in meta["files"] and analyze.read(m.parent/"audit.json")["failed"] == 0:
            return m.parent
    raise ValueError("No accepted reference found. Supply --snapshot or run Capture.ps1 -WithMechanics.")


class Library:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.meta = analyze.read(self.folder/"manifest.json")
        if self.meta["app_id"] != 4459590 or self.meta["stage"] != 1:
            raise ValueError("Unexpected app or stage")
        name = self.meta["catalog"]
        if not re.fullmatch(r"build-\d+-[0-9a-f]{12}", name):
            raise ValueError("Invalid catalog path")
        self.catalog = self.folder.parent/name
        companion = analyze.read(self.catalog/"manifest.json")
        if (companion["sha256"] != self.meta["catalog_sha256"]
                or any(companion[k] != self.meta[k] for k in ("stage", "app_id", "steam_build", "version"))
                or name != f"build-{self.meta['steam_build']}-{self.meta['catalog_sha256'][:12]}"):
            raise ValueError("Catalog mismatch")
        self.companion = companion
        if self.load("lab", "audit")["failed"]:
            raise ValueError("Capture failed checks. Review audit.json.")
        self.index = self.load("lab", "reference")

    def verify(self):
        """Check raw streams and all derived file fingerprints before bulk exports."""
        for src, root, items in (("catalog", self.catalog, "catalog_outputs"), ("lab", self.folder, "files")):
            for key, digest in self.meta[items].items():
                if not re.fullmatch(r"[a-z0-9_]+", key) or analyze.digest(root/(key+".json")) != digest:
                    raise ValueError(f"Input changed {src}/{key}")
        with gzip.open(self.folder/"raw"/"results.jsonl.gz", "rb") as stream:
            raw = stream.read(256_000_000)
        if not 0 < len(raw) < 256_000_000 or sha256(raw).hexdigest() != self.meta["raw_sha256"]:
            raise ValueError("Measurement stream changed")
        if analyze.digest(self.catalog/"raw"/"tables.tsv") != self.meta["catalog_sha256"]:
            raise ValueError("Catalog stream changed")
        return self

    @lru_cache(maxsize=32)
    def load(self, source, file):
        if source not in {"catalog", "lab"} or not re.fullmatch(r"[a-z0-9_]+", file):
            raise ValueError("Invalid source or dataset")
        root = self.folder if source == "lab" else self.catalog
        path = root/(file+".json")
        if source == "lab":
            expected = self.meta["files"][file]
        else:
            expected = self.meta["catalog_outputs"][file]
        if analyze.digest(path) != expected:
            raise ValueError(f"Changed evidence file {path}")
        return analyze.read(path)

    def search(self, term="", kind=None, exact=False):
        def hit(card):
            options = [card["name"], card["id"], *card["aliases"]]
            text = term.casefold()
            return any(text == x.casefold() if exact else text in x.casefold() for x in options)
        return [r for r in self.index.values() if (kind is None or r["kind"] == kind) and hit(r)]

    def get(self, kind, identity, details=False):
        matches = self.search(identity, kind, True)
        if not matches and kind == "form":
            matches = [r for r in self.search(identity, "form") if identity.casefold() == r["id"].casefold()]
        if len(matches) != 1:
            raise ValueError(f"{len(matches)} matches for {kind} {identity!r}. Use search, then a unique ID.")
        rec = matches[0]
        fields = {k: resolve(path, self.load) for k, path in rec["evidence"].items()
                  if details or k == "definition"}
        return {**rec, "data": fields, "build": self.meta["steam_build"]}


def deal_request(lib, args):
    import offers
    wanted = list(dict.fromkeys(k for k in args.term.split(",") if k))
    if not wanted:
        raise ValueError("Specify one or more comma-separated IDs such as 15,27")
    ids = args.held or []
    rate_up = args.rate_up or []
    shop = args.kind == "shop"
    if shop:
        if rate_up or args.guarantees or args.mercenary or args.order is not None or args.locked or args.base_pool:
            raise ValueError("Only core offers use selection order, rate-ups and the first-pick upgrades")
        items = lib.load("catalog", "items_stage1")
        dist = offers.shop_odds(items, wanted, args.wave, ids)
        cfg = dict(wave=args.wave, capped=ids)
    else:
        cores = lib.load("catalog", "cores")
        echo = lib.load("lab", "echo_targets")[args.machine]
        order = args.order if args.order is not None else len(set(ids))+1
        locked = [k for k,c in cores.items() if c.get("unlock_node")] if args.base_pool else args.locked or []
        cfg = dict(order=order, held=ids, boosted=rate_up, guarantees=args.guarantees,
                   mercenary=args.mercenary, locked=locked)
        dist = offers.core_odds(cores, echo, wanted, **cfg)
        cfg.update(machine=args.machine, spin_wait=offers.wait(order))
    return dict(wanted=wanted, inputs=cfg, essence=args.essence, free=args.free, price=args.price,
                **offers.describe(dist, args.essence, args.free, args.price, shop))


def trait_request(lib, args):
    import traits
    owner, sep, term = args.term.upper().partition("/")
    mode = "base" if args.base_pool else "full"
    if not owner:
        return sorted(lib.load("lab", "trait_chances"))
    cards = lib.load("catalog", "traits")
    forms = lib.load("lab", "forms")
    tables = lib.load("lab", "trait_pools")
    goals = term.split(",") if sep else []
    route = traits.owner_chance(cards, forms, tables, owner, mode, not args.no_room, goals, args.highest)
    out = {k: v for k, v in route.items() if k not in traits.METRICS}
    out.update(name=forms[route["forms"][-1]]["name_en"],
               condition="Fixed grade and class route, both promotions reached. Take one card at final promotion.",
               columns="all is the chance of being able to take that single ID. allMax requires its last value.")
    out["by_id"] = {key: dict(name=cards[key]["name_en"], last_value=cards[key]["variants"][-1].get("value"),
                              **{m: route[m].get(key, 0) for m in traits.METRICS}) for key in goals or sorted(cards)}
    if args.details:
        out["before_exclusions"] = {
            code: dict(tables[mode][code], ids=[k for k in tables[mode][code]["ids"]
                       if not args.no_room or not cards[k].get("requiresDeploymentRoom")])
            for code in route["forms"]}
        out["trials_with_room"] = [r for r in lib.load("lab", "trait_trials").values()
                                   if r["code"] == route["forms"][-1] and r["mode"] == mode]
        out["examples_with_room"] = [r for r in lib.load("lab", "trait_deals").values()
                                     if r["endState"]["owner"] == owner and r["mode"] == mode]
    return out


def lever_request(lib, term="", details=False):
    """W41 pending vs ordinary, or placement sensitivity for a specified 3 by 3 grid."""
    import comeback
    rates = lib.load("lab", "lever_rates")
    if not term:
        return rates
    key = term.split("/")[0].lower()
    if key in comeback.ACTIONS:
        options = [key+"/"+status for status in ("pending", "ordinary")] if "/" not in term else [term.lower()]
        chosen = {k: rates[k] for k in options}
        out = dict(condition="W41 full research, assigned pending flag, seeds 1 to 512, no assist.", scenarios=chosen)
        if details:
            rows = lib.load("lab", "lever_test")
            out["first_erased"] = {k: rows[r["first_erased"]] for k, r in chosen.items()
                                   if r["first_erased"] is not None}
        return out
    code, _, target = term.upper().partition("/")
    return dict(generated=code, target=target or "W",
                condition="Each distinct placement counted once, independent of its probability in play.",
                bloodline=comeback.survival(code, target or "W"),
                with_black_note=comeback.survival(code, target or "W", True))


def rarity_request(lib, term="", details=False):
    """Find a counterfactual fifth slot at fixed branch, receiver history and wave."""
    plans, rates = [lib.load("lab", k) for k in ("grade_inputs", "grade_rates")]
    if not term:
        return dict(branches=sorted(set(v["branch"] for v in plans.values())),
                    arms=sorted(set(v["arm"] for v in plans.values())),
                    conditions=sorted({(plans[t["plan"]]["level"], t["wave"]) for t in rates.values()}),
                    example="W1/majesty/31/40")
    parts = term.split("/")
    if len(parts)>4 or any(not part for part in parts):
        raise ValueError("Use branch/arm/level/wave or owner, for example W1/majesty/31/40 or W09")
    chosen, *rest = parts
    def matches(k):
        plan = plans[rates[k]["plan"]]
        return (chosen.upper() in (plan["owner"], plan["branch"]) and
                all(s.lower()==v for s, v in zip(rest, k.split("/")[1:])))
    found = {k: v for k, v in rates.items() if matches(k)}
    if not found:
        raise ValueError("No such rarity comparison. Use rarity for the list of branches, arms and levels.")
    result = dict(inputs={v["plan"]: plans[v["plan"]] for v in found.values()}, outcomes=found,
                  baseline="Prism with four imprints on the same branch and level")
    if details:
        trials = lib.load("lab", "grade_trials")
        pairs = lib.load("lab", "grade_pairs")
        result["pairs"] = {k: pairs[k] for k in found}
        result["battles"] = {k: trials["cases"][k] for k in found}
        result["transfers"] = {k: trials["plans"][k]["path"] for k in result["inputs"]}
    return result


def group_request(lib, term="", details=False):
    """Inspect shared signature budgets for all Prisms received in the same slot action."""
    options = lib.load("lab", "prism_groups")
    selected = {}
    for run, rows in options.items():
        for label, row in rows.items():
            key = run+"/"+label
            if term and not (key.casefold()+"/").startswith(term.casefold()+"/"):
                continue
            selected[key] = row if details else {k:v for k,v in row.items() if k not in ("supply", "fields")}
    if term and not selected and not any((k.casefold()+"/").startswith(term.casefold()+"/") for k in options):
        raise ValueError("Use groups with an optional policy/seed/wave/draw.")
    return dict(condition="All recipients must remain in the roster. Their shared donor budget stops at "
                "the first retirement or end of observation. It can include bodies needed for survival.",
                draws=len(selected), groups=selected)


def growth_request(lib, term="", details=False):
    """Track a recruited Prism by policy, seed and local body number."""
    options = lib.load("lab", "prism_growth")
    found = {}
    for run, records in options.items():
        for actor, v in records.items():
            key = run+"/"+actor
            if term and not (key.casefold()+"/").startswith(term.casefold()+"/"):
                continue
            found[key] = v if details else {k: x for k, x in v.items() if k not in (
                "trail", "fields", "supply", "fed")}
    if not found and term and not any((k.casefold()+"/").startswith(term.casefold()+"/") for k in options):
        raise ValueError("No such path. Use growth, optionally followed by policy/seed/actor.")
    return dict(condition="Individual supply and transfer ceilings on a recorded path. A ceiling of 25 "
                "allows five copies of five signatures but can require sacrificing other actors.",
                recruited=len(found), actors=found)


def journey_request(lib, term="", details=False):
    """Index by policy, optional nominal seed and actual wave (not relative row)."""
    import road
    load = lambda k: lib.load("lab", k)
    rates = load("road_rates")
    if not term:
        return {k: {field: v[field] for field in (
            "fixture", "machine", "n", "horizon", "terminal", "survived_mean", "survived_median")}
            for k, v in rates.items()}
    policy, _, rest = term.partition("/")
    seed, _, wave = rest.partition("/")
    names = [k for k in rates if k.casefold() == policy.casefold()]
    if len(names) != 1 or wave and not seed or term.endswith("/"):
        raise ValueError("Use a policy name with an optional seed and wave, such as mixed/137/4")
    policy = names[0]
    config = load("road_config")[policy]
    samples = load("road_samples")
    condition = ("Detached Stage 1, synthetic research, fixed map, declared purchases and choices. "
                 "A seed labels one sequence. Survival at the horizon is right-censored.")
    if not seed:
        result = dict(policy=policy, condition=condition, configuration=config, summary=rates[policy],
                      seeds=sorted(v["seed"] for v in samples.values() if v["policy"]==policy))
        if "target_counts" in lib.meta["files"]:
            result["target_draws"] = load("target_counts").get(policy)
        if details:
            result["sequences"] = [samples[f"{policy}/{s}"] for s in result["seeds"]]
            result["vs_mixed"] = load("road_pairs").get(policy)
        return result
    key = policy+"/"+str(int(seed))
    s = samples[key]
    result = dict(condition=condition, summary=s, source=pointer("lab", "road", key))
    raw = load("road")[key]
    windows = load("target_windows")[key] if "target_windows" in lib.meta["files"] else []
    if windows:
        result["target_draws"] = road.target_counts(windows)
    if wave:
        n = int(wave.upper().removeprefix("W"))
        if not s["first"] <= n <= s["last"]:
            raise ValueError(f'{key} has observations from W{s["first"]} through W{s["last"]}')
        i = n-s["first"]
        datum = raw["rows"][i]
        result["wave"] = road.wave_view(datum, raw["opts"])
        if windows:
            result["planned"] = windows[i]
        result["source"] = pointer("lab", "road", key, "rows", i)
        if details:
            result["record"] = datum
    else:
        result["timeline"] = [road.wave_view(r, raw["opts"]) for r in raw["rows"]]
        if details:
            result["record"] = raw
    return result


def carry_request(lib, term="", details=False):
    """Wave-to-wave donor controls and previously absorbed imprint value."""
    rows = lib.load("lab", "carry")
    values = lib.load("lab", "carry_value")
    if not term:
        return dict(controls=sorted(rows), imprints=sorted(values["chains"]),
                    series=["sets", "swaps"])
    key = term.lower()
    if key in ("swaps", "sets"):
        return values[key]
    if key in values["chains"]:
        rows = values["chains"][key]
        return rows if details else [dict(held=r["held"][0], bonus=r["bonus"],
                donor_level=r["donor"]["absorbLV"], preview=r["preview"], received=r["received"])
                for r in rows]
    label = next((k for k in rows if k.lower()==key), None)
    if not label:
        raise ValueError("Choose a carry scenario or a directly obtainable imprint ID")
    row = rows[label]
    if details:
        return row
    return dict(condition="Granted X2 and Bloodline Seal. Fixed W1 jackpot. W2 draw is unforced except for modifiers.",
                grid=row["line"]["code"], paid=550-row["paid"], actors=row["team"], slots=row["battleSlots"],
                joined=len(row["units"]), blocked_next=row.get("nextAttempt") is False,
                forced_prism=sum(bool(u.get("forcedStep")) for u in row["line"]["members"]),
                held=row["donor"], joker=row.get("joker"), fixed=row["mods"].get("forced", []),
                follow_price=row["price"], follow_grid=row["result"]["code"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["search", "counts", "rarity", "growth", "groups", "journey", "carry", "lever", "traits", "panel", "redeem", "response", "rain", "door", "route", "research", "formation", "poison", "session", "funded", "scenario", "recovery", "offer", "shop", "bundle",
                                         *CATEGORIES], nargs="?", default="counts")
    parser.add_argument("term", nargs="?", default="")
    parser.add_argument("--snapshot", type=Path, help="Path to a mechanics-* folder")
    parser.add_argument("--details", action="store_true", help="Expand linked evidence for the selected record")
    parser.add_argument("--fixed", nargs="+", help="Keep up to two quest IDs in a panel calculation")
    parser.add_argument("--seen", nargs="+", help="IDs already seen when dealing a panel")
    parser.add_argument("--highest", action="store_true", help="Require the final variant on every target trait")
    parser.add_argument("--no-room", action="store_true", help="Exclude Heavyweight on both promotions")
    group = parser.add_argument_group("offer and shop probabilities")
    group.add_argument("--machine", choices=["nudge","blast"], default="nudge")
    group.add_argument("--order", type=int, help="Next core choice, starting at 1. Defaults to held count + 1")
    group.add_argument("--held", nargs="+", help="Held core, capped item or required quest IDs, space separated")
    gates = group.add_mutually_exclusive_group()
    gates.add_argument("--locked", nargs="+", help="Core IDs whose unlocks are absent")
    gates.add_argument("--base-pool", action="store_true", help="Use the base core pool or the base trait profile")
    group.add_argument("--rate-up", nargs="+", help="One or two preselected core IDs")
    group.add_argument("--guarantees", type=int, choices=[0,1,2], default=0)
    group.add_argument("--mercenary", action="store_true", help="Enable Merc Contract")
    group.add_argument("--wave", type=int, default=41, help="Index given to the item offer function")
    group.add_argument("--essence", type=int, default=0, help="Reroll budget")
    group.add_argument("--retries", type=int, default=2, help="Total redraw tokens for bundle completion")
    group.add_argument("--windows", type=int, help="Bundle horizons permitting skips and replacements at capacity")
    group.add_argument("--price", type=int, default=1, help="Initial paid reroll price")
    group.add_argument("--free", type=int, default=0, help="Remaining free rerolls")
    args = parser.parse_args()
    try:
        if (args.highest or args.no_room) and args.kind != "traits":
            raise ValueError("--highest and --no-room apply only to traits")
        if (args.fixed or args.seen) and args.kind != "panel":
            raise ValueError("--fixed and --seen apply only to panel")
        if args.windows is not None and args.kind != "bundle":
            raise ValueError("--windows applies to bundle")
        lib = Library(args.snapshot or newest())
        if args.kind == "search":
            result = [{k: card[k] for k in ("kind", "id", "name", "aliases")} for card in lib.search(args.term)]
        elif args.kind == "counts":
            result = dict(Counter(r["kind"] for r in lib.index.values()))
        elif args.kind == "groups":
            result = group_request(lib, args.term, args.details)
        elif args.kind == "growth":
            result = growth_request(lib, args.term, args.details)
        elif args.kind == "rarity":
            result = rarity_request(lib, args.term, args.details)
        elif args.kind == "lever":
            result = lever_request(lib, args.term, args.details)
        elif args.kind == "journey":
            result = journey_request(lib, args.term, args.details)
        elif args.kind == "carry":
            result = carry_request(lib, args.term, args.details)
        elif args.kind == "traits":
            result = trait_request(lib, args)
        elif args.kind == "panel":
            import stones
            wave, _, grade = (args.term or "41").upper().partition("/")
            result = stones.quest_report(lib, int(wave), grade or "S", args.machine,
                                         [x.upper() for x in args.held or []], args.details,
                                         [x.upper() for x in args.fixed or []], [x.upper() for x in args.seen or []])
        elif args.kind == "redeem":
            key, _, case = args.term.partition("/")
            choices = lib.load("lab", "stone_summary")
            result = choices[key] if key else choices
            if case or args.details:
                if not key:
                    raise ValueError("Use a stone ID and optional action, such as 21/fate")
                table = lib.load("lab", "stone_receipts")
                selected = [key+"/"+case] if case else result["cases"]
                result = dict(summary=result, receipts={k: table[k] for k in selected})
                if args.details:
                    result["transactions"] = lib.load("lab", "stand_receipts")[key]
        elif args.kind == "response":
            records = lib.load("lab", "awakening_deltas")
            if not args.term:
                result = [{k: v[k] for k in ("candidate", "name", "pairs", "changed", "channels")}
                          for v in records.values()]
            else:
                owner, _, key = args.term.upper().rpartition("/")
                entry = records[key]
                chosen = {owner: entry["owners"][owner]} if owner else entry["owners"]
                result = dict(entry, owners=chosen)
                if args.details:
                    result["inputs"] = {o: {dataset: lib.load("lab", dataset)[o][key] for dataset in
                                              ("awakening_responses", "awakening_effects", "awakening_parameters")}
                                        for o in chosen}
                    delivery = lib.load("lab", "awakening_delivery")
                    if key in delivery:
                        result["delivery"] = delivery[key]
                    if key == "A20":
                        result["rain"] = lib.load("lab", "arrow_conditions")
        elif args.kind == "rain":
            label = args.term.lower()
            source = lib.load("lab", "arrow_conditions")
            result = source[label] if label else source
            if args.details:
                raw = lib.load("lab", "arrow_rain")
                result = dict(summary=result, observations=raw[label] if label else raw)
        elif args.kind == "research":
            profiles = lib.load("lab", "research_profiles")
            term = args.term or "full"
            if term in profiles["tiers"]:
                result = profiles["tiers"][term]
            elif term in profiles["only"]:
                result = {k: profiles[k][term] for k in ("only", "allExcept")}
            elif term in ("base", "full"):
                result = profiles[term]
            else:
                raise ValueError("Use base, full, a node ID, or advanced/rare/legendary/prism tiers such as 3/3/3/3")
        elif args.kind == "door":
            wave = int(args.term or 40)
            if not 40 <= wave <= 1000 or wave % 10:
                raise ValueError("Choose a door after W40, W50, ... W1000")
            depth = (wave-30)//10
            result = dict(summary=lib.load("lab", "door_availability")[str(depth)])
            if args.details:
                result["seeds"] = lib.load("lab", "door_seeds")[depth-1]
                result["panels"] = [r for r in lib.load("lab", "door_fate") if r["d"] == depth]
                result["grants"] = [r for r in lib.load("lab", "door_rewards") if r["config"]["depth"] == depth]
        elif args.kind == "route":
            owner, _, mode = (args.term or "W09").partition("/")
            rows = {key: row for key, row in lib.load("lab", "promotion_costs").items()
                    if row["owner"] == owner.upper() and (not mode or row["mode"] == mode)}
            if not rows:
                raise ValueError("Use a Prism owner ID and optional donor mode such as W09/rare")
            result = {row["mode"]: dict(row, source=pointer("lab", "prism_routes", k)) for k, row in rows.items()}
            if args.details:
                for key, row in rows.items():
                    result[row["mode"]]["path"] = lib.load("lab", "prism_routes")[key]
        elif args.kind == "formation":
            rates = lib.load("lab", "formation_rates")
            if not args.term:
                result = sorted(rates)
            elif args.term in rates:
                record = rates[args.term]
                result = dict(summary=record, inputs=lib.load("lab", "formation_costs")[record["team"]])
                if args.details:
                    result["battles"] = lib.load("lab", "formations")["cases"][args.term]
                    key = args.term.split("/", 1)[1]
                    pair = lib.load("lab", "formation_pairs").get(key)
                    if pair and record["team"] in pair["order"]:
                        result["comparison"] = pair
            else:
                result = dict(inputs=lib.load("lab", "formation_costs")[args.term],
                              cases={k: v for k, v in rates.items() if v["team"] == args.term})
        elif args.kind == "poison":
            cases = lib.load("lab", "poison_rules")
            result = cases[args.term] if args.term else sorted(cases)
            if args.term and args.details:
                result = dict(summary=result, attempts=lib.load("lab", "poison_pulses")[args.term])
        elif args.kind == "bundle" and args.windows is not None:
            import core_path
            if args.free or args.essence or args.price != 1:
                raise ValueError("Supply total redraw tokens with --retries")
            targets = args.term.split(",")
            cores = lib.load("catalog", "cores")
            echo = lib.load("lab", "echo_targets")[args.machine]
            locked = [k for k,c in cores.items() if c.get("unlock_node")] if args.base_pool else args.locked or []
            cfg = dict(held=args.held or [], order=args.order if args.order is not None else len(args.held or [])+1,
                       windows=args.windows, boosted=args.rate_up or [], guarantees=args.guarantees,
                       retries=args.retries, mercenary=args.mercenary, locked=locked)
            result = dict(targets=targets, machine=args.machine, inputs=cfg,
                          horizon=core_path.chances(cores, echo, targets, **cfg),
                          assumption="Probability by total redraw budget starting at zero. Skip or pick a target. "
                                     "Remove a non-target at capacity. Standard countdowns. No door or survival costs.")
        elif args.kind == "bundle":
            import assembled
            targets = args.term.split(",")
            if (args.held or args.order or args.free or args.essence or args.base_pool or args.locked
                    or len(targets) != len(set(targets))):
                raise ValueError("Use unique targets, start empty and specify --retries for the whole bundle")
            p = assembled.completion(lib.load("catalog", "cores"), lib.load("lab", "echo_targets")[args.machine],
                                     targets, boosted=args.rate_up or (), guarantees=args.guarantees,
                                     retries=args.retries, mercenary=args.mercenary)
            result = dict(targets=targets, machine=args.machine, upgrades=args.guarantees, rate_up=args.rate_up or [],
                          chance_by_redraw_budget=dict(enumerate(p)),
                          assumption="Each selection must add a missing target. No filler, skipping, replacing or survival cost.")
        elif args.kind in ("offer","shop"):
            result = deal_request(lib, args)
        elif args.kind in ("scenario", "recovery", "session", "funded"):
            tables = dict(session="session_rates", funded="funded_rates", recovery="recovery_profiles")
            cases = (lib.load("lab", "trial_rates")["setup_trials"] if args.kind == "scenario" else
                     lib.load("lab", tables[args.kind]))
            result = cases[args.term] if args.term else list(cases)
            if args.term and args.details and args.kind in ("funded", "session"):
                result = dict(summary=result, observations=lib.load("lab", args.kind+"_trials")[args.term])
        elif not args.term:
            result = {r["id"]: r["name"] for r in lib.search(kind=args.kind)}
        else:
            result = lib.get(args.kind, args.term, args.details)
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
