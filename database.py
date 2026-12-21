"""Build a queryable Stage 1 SQLite index from one validated catalog and lab pair."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3
import tempfile

import analyze
import query
import screens

HERE = Path(__file__).resolve().parent


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def insert(db, table, *values):
    # Table names are literals in this module. All source values are parameters.
    db.execute(f"INSERT INTO {table} VALUES ({','.join('?' for _ in values)})", values)


def sources(db, lib):
    meta = lib.meta
    for name, value in {
        "schema": db.execute("PRAGMA user_version").fetchone()[0],
        "stage": 1, "mode": "Endless", "steam_build": meta["steam_build"],
        "app_id": meta["app_id"], "game": meta["version"], "snapshot": lib.folder.name,
        "catalog": meta["catalog"], "catalog_sha256": meta["catalog_sha256"],
        "measurement_sha256": meta["raw_sha256"], "generator": analyze.digest(HERE/"database.py"),
        "schema_sha256": analyze.digest(HERE/"schema.sql"),
        "checks": lib.load("lab", "audit")["checks"],
    }.items():
        insert(db, "metadata", name, str(value))
    sampled = set(meta["observations"])
    for source, datasets in (("catalog", meta["catalog_outputs"]), ("lab", meta["files"])):
        for name, digest in sorted(datasets.items()):
            insert(db, "dataset", source, name, digest, source == "lab" and name in sampled)
    for key, item in sorted(lib.index.items()):
        kind, ident = item["kind"], item["id"]
        if key != kind+":"+ident:
            raise ValueError("Invalid identifier "+key)
        base = query.resolve(item["evidence"]["definition"], lib.load)
        insert(db, "entity", kind, ident, item["name"], encode(base))
        seen = set()
        for term in item["aliases"]:
            if term.casefold() not in seen:
                insert(db, "alias", kind, ident, term)
                seen.add(term.casefold())
        for label, value in sorted(item["evidence"].items()):
            file = value.split("#", 1)[0]
            name = file.split("/", 1)[1].removesuffix(".json")
            insert(db, "evidence", kind, ident, label, value, file.startswith("lab/") and name in sampled)
    for key, item in sorted(lib.index.items()):
        for other in item["links"]:
            insert(db, "link", item["kind"], item["id"], *other.split(":", 1))


def roster(db, lab, cat):
    for key, x in lab("forms").items():
        insert(db, "form", key, x["name_en"], x["sym"], x["grade"], x["rank"], x.get("parent"),
               x.get("owner"), x.get("faction"), x["signature"], x["maxImprintSlots"],
               x["maxhp"], x["dmg"], x["atkPeriod"], x.get("distance"), x.get("speed"),
               x.get("power"), x.get("primary"))
        for skill in x["skills"]:
            insert(db, "form_skill", key, skill)
    for key, x in cat("skills").items():
        insert(db, "skill", key, x["name_en"], x["activationType"], x["category"], x["target"],
               x["cooldown"], x.get("maxTargets"), x.get("duration"), x.get("description_en"))
    for key, x in cat("imprints").items():
        donor = lab("imprint_paths").get(key, {})
        insert(db, "imprint", key, x["name_en"], donor.get("sym"), donor.get("grade"), x.get("tag"))
        for i, t in enumerate(x["levels"], 1):
            insert(db, "imprint_level", key, i, x["effects_en"].get(str(i)), encode(t.get("stats", {})))
    for key, x in cat("traits").items():
        for i, t in enumerate(x["variants"], 1):
            insert(db, "trait_variant", key, i, t.get("chance"), encode(t.get("value")))
    for key, x in cat("factions").items():
        for count, value in zip(x["thresholds"], x["values"], strict=True):
            insert(db, "faction_tier", key, count, encode(value))
    for owner, xs in lab("awakening_parameters").items():
        for choice, stages in xs.items():
            insert(db, "awakening_pool", owner, choice, cat("awakenings")[choice]["weight"])
            sequence = []
            for t in stages:
                sequence.append(t["added"])
                insert(db, "awakening_stage", owner, choice, t["stage"], encode(t.get("params", {})),
                       encode(t.get("value")), encode(sequence))


def trait_rows(db, lab, cat):
    import traits
    for mode, table in lab("trait_pools").items():
        for code, row in table.items():
            for k in row["ids"]:
                insert(db, "trait_pool", mode, code, k, query.pointer("lab", "trait_pools", mode, code))
    for owner, profiles in lab("trait_chances").items():
        for mode, row in profiles.items():
            for k in cat("traits"):
                insert(db, "trait_chance", mode, owner, k, row["branch"], row["hand"],
                       *(row[m].get(k, 0.0) for m in traits.METRICS),
                       query.pointer("lab", "trait_chances", owner, mode))
    for key, row in lab("trait_trials").items():
        owner = lab("forms")[row["code"]]["owner"]
        for k in cat("traits"):
            insert(db, "trait_sample", row["mode"], owner, k, row["n"],
                   *(row[m].get(k, 0) for m in traits.METRICS),
                   query.pointer("lab", "trait_trials", key))
    for key, row in lab("trait_deals").items():
        end = row["endState"]
        insert(db, "trait_path", end["owner"], row["mode"], row["source"], row["final"],
               *end["traits"], end["absorbLV"], query.pointer("lab", "trait_deals", key))


def economy(db, lab, cat):
    for key, x in cat("cores").items():
        f = lab("core_filters")[key]
        def echo(machine):
            return lab("echo_targets")[machine].get(key, {}).get("eligible")
        insert(db, "core", key, x["name_en"], x["rarity"], x["trigger_en"], f["nudge"], f["blast"],
               echo("nudge"), echo("blast"), x["description_en"], x.get("unlock_node"))
    for key, x in cat("items_stage1").items():
        cap = x["maxLevel"]
        insert(db, "item", key, x["name_en"], x["type"], x["rarity"], cap,
               x.get("currency"), x.get("unlock_node"))
        for t in lab("item_levels")[key]["levels"]:
            level = t["input"]
            insert(db, "item_level", key, level, t.get("price"), x["effects_en"].get(str(level)),
                   encode(t.get("values", {})), t["effective"], 1 <= level <= cap)
    for key, group in lab("upgrade_tree")["requirements"].items():
        for node in group["nodes"]:
            insert(db, "upgrade_section", key, node, group.get("need"), len(group["nodes"]))
    for key, x in cat("quests").items():
        insert(db, "quest", key, x["name_en"], x["grade"], x.get("event"), x.get("target"),
               x.get("within"), x.get("description_en"))
        for machine, by_id in lab("quest_windows").items():
            for first, last in by_id[key]:
                insert(db, "quest_window", key, machine, first, last)
    for key, x in cat("stones").items():
        insert(db, "stone", key, x["name_en"], x["grade"], x.get("special"), encode(x.get("effect", {})))
        for grade, probability in x.get("probs", {}).items():
            insert(db, "stone_grade", key, grade, probability)
        for ident in x["questRequirements"]["questNumbers"]:
            insert(db, "stone_quest", key, ident)


def core_paths(db, lab):
    for key, row in lab("core_paths").items():
        for j, trial in enumerate(row["horizon"]):
            insert(db, "core_path", row["scenario"], row["machine"], row["source"] or "empty",
                   " ".join(row["held"]), " ".join(row["targets"]), " ".join(row["rate_up"]),
                   trial["windows"], trial["last"], trial["countdown"], *trial["probability"],
                   query.pointer("lab", "core_paths", key, "horizon", j))


def offers(db, lab):
    from offers import TIERS, core_odds
    cores = {k:dict(rarity=v) for k,v in db.execute("SELECT id,rarity FROM core")}
    for machine, rows in lab("core_eligibility").items():
        for key,r in rows.items():
            label = "no upgrades" if key == "base" else "only "+key
            insert(db, "core_eligibility", machine, key, label, *(r["sizes"].get(t,0) for t in TIERS),
                   *(r["dist"].get(t,0)/1000 for t in TIERS), len(r["seen"]),
                   query.pointer("lab","core_eligibility",machine,key))
    for machine, groups in lab("core_counts").items():
        echo = lab("echo_targets")[machine]
        for key, s in groups.items():
            n = s["trials"]
            hits = n-s["counts"].get("0",0)
            p = core_odds(cores,echo,s["wanted"],s["order"],held=s["held"],boosted=s["boost"],
                          guarantees=s["guarantee"])
            insert(db, "offer_sample", machine, key, s["order"], " ".join(s["wanted"]), " ".join(s["boost"]),
                   " ".join(s["held"]), s["guarantee"], n, hits, hits/n, 1-p[0],
                   query.pointer("lab","core_counts",machine,key))
    all_odds = lab("deal_odds")
    for order, r in all_odds["windows"].items():
        insert(db, "core_window", int(order), r["spins"], r["cumulative"], r["early"],
               *(r["per_thousand"][t]/1000 for t in TIERS))
    for machine, groups in all_odds["cores"].items():
        for key, rows in groups.items():
            for j, row in rows.items():
                insert(db, "core_offer", machine, key, int(j), row["base"], row["boosted"],
                       row["upgraded"], row["both"])
    for key, rows in all_odds["items"].items():
        for w, p in rows.items():
            insert(db, "shop_offer", key, int(w), p)
    for key, x in lab("set_odds").items():
        prefix = (key, x["machine"], " ".join(x["ids"]))
        insert(db, "bundle_odds", *prefix, 0, "", *x["baseline"], False)
        insert(db, "bundle_odds", *prefix, 2, "", *x["guarantees"], False)
        for name, values in x["pairs"].items():
            insert(db, "bundle_odds", *prefix, 2, name, *values, name in x["best_pairs"])
    for j, r in enumerate(lab("shop_bands")):
        insert(db, "shop_pool", r["wave"], r["sold"], r["capped"],
               *(r["frequency"].get(k, 0)/1000 for k in (*TIERS,"none")),
               query.pointer("lab", "shop_bands", j))
    for i, r in enumerate(lab("reroll_prices")):
        cfg = r["config"]
        shop = cfg["shop"]
        free = int(cfg["pending"]) if shop else cfg["free"]
        before = cfg["cash"]
        for j, step in enumerate(r["steps"]):
            left = int(step["pending"]) if shop else step["rerolls"]
            paid = before-step["balance"]
            insert(db, "reroll", i+1, j+1, shop, cfg["cash"], free,
                   cfg["wave"]-1 if shop else cfg["count"]+1, j < len(r["requests"]), paid,
                   step["balance"], left, step["item"] if shop else step["cost"],
                   query.pointer("lab", "reroll_prices", i, "steps", j))
            before = step["balance"]


def waves(db, lab):
    for x, t in zip(lab("waves"), lab("sudden_death"), strict=True):
        w = x["wave"]
        if w != t["waveId"]:
            raise ValueError("Wave identifiers disagree")
        insert(db, "wave", w, x["source"], x["depth"], x["door"], x["gatekeeper"],
               x["eliteCount"], x["bossStep"], x["enemyHp"], x["enemyAttack"], x["originite"],
               t["kind"], t["nextJ"], t["nextS"], t["hpSum"], t["dpsSum"], t["totalPwr"], t["skillMul"])
        for i, enemy in enumerate(t["enemies"], 1):
            insert(db, "preview_enemy", w, i, enemy)
        for tribe in x.get("tribes", []):
            insert(db, "wave_tribe", w, tribe)
    for x in lab("growth"):
        insert(db, "growth", x["input"], x["hp"], x["atk"], x["aspd"])


def slots(db, lab):
    for key, v in lab("trial_rates")["setup_trials"].items():
        t = v["overall"]
        s = t["total"]
        offset = lab("setup_trials")[key]["config"]["offset"]
        insert(db, "setup", key, v["machine"], v["target"], v["selected_spin"],
               v["release_before_reroll"], offset, v["first_bet"], s["trials"],
               v["prior_target_pair"]["count"], v["extra_rows"]["count"], v["blast_started"]["count"],
               t["direct"]["count"], t["reroll"]["count"], t["assisted"]["count"],
               s["count"], s["rate"], s["low"], s["high"], v["assumed_units_per_trial"])
        for ident in v["ids"]:
            insert(db, "setup_core", key, ident)
    for key, cases in lab("conditioned_openers").items():
        machine, symbol = key.split("_")
        for cores, case in cases.items():
            for condition, t in case.items():
                if isinstance(t, dict):
                    insert(db, "opening_model", machine, symbol, cores, condition, case["bet"],
                           case["prior_pair"], case["extra_row"], case["spore_available"],
                           t["direct"], t["torch"], t["steps"], t["nudge_estimate"], t["units_if_doubled"])


def sessions(db, lab):
    for key, v in lab("session_rates").items():
        step = v["step"]
        insert(db, "spin_session", key, v["machine"], v["target"], 1+v["second"], v["offset"],
               v["bet"], step["trials"], v["blast_uses"], v["row_uses"], v["first"],
               v["torch"], v["nudge"], step["count"], step["rate"], step["low"], step["high"],
               v["multiplier_sum"], v["weighted_step_rate"], (v["when_applied"] or {}).get("count", 0),
               (v["otherwise"] or {}).get("count", 0), v["torch_uses"], v["nudge_uses"],
               encode(v["pre_blast"]), encode(v["rejected"]), query.pointer("lab", "session_rates", key))
        for ident in v["ids"]:
            insert(db, "session_core", key, ident)
    for x in lab("spin_budget")["start"]:
        for case in x["cases"]:
            insert(db, "spin_charge", x["remaining"], x["free"], x["double"], x["discount"],
                   case["gold"], case["price"], case["began"], case["coins"], case["credits"],
                   case["remaining"], case["nextPrice"], case.get("multiplier"), case["estimate"])


def funded(db, lab):
    for key, v in lab("funded_rates").items():
        s = v["step"]
        insert(db, "funded_session", key, v["machine"], v["target"], 1+v["second"], v["offset"],
               v["bet"], s["trials"], v["setup_wins"], v["blast_uses"], v["row_uses"],
               v["first"], v["torch"], v["nudge"], v["rotation"], v["followup"],
               s["count"], s["rate"], s["low"], s["high"], v["guaranteed"], v["incidental_on_hit"],
               v["w41_spend"], v["w41_after"], v["guaranteed_per_1000g"], v["rotation_uses"],
               v["followup_uses"], query.pointer("lab", "funded_rates", key))
        for ident in v["ids"]:
            insert(db, "funded_core", key, ident)
        for p in v["charges"]:
            insert(db, "funded_charge", key, p["opening"], p["before"], p["price"], p["bet"], p["left"],
                   p["remaining"], p["paid"], p["next_price"], p["trials"])
        for r in v["pricing"]:
            insert(db, "funded_price", key, r["setup"], r["blast"], r["price"], r["trials"])
        for r in v["receipts"]:
            insert(db, "funded_grant", key, r["phase"], r["guaranteed"], r["targets"], r["grants"], r["trials"])


def trades(db, lab, cat):
    import transactions

    for i, r in enumerate(lab("admitted_cash")):
        insert(db, "admission", i+1, r["wave"], r["cash"], r["maximum"], r["at"]-r["cash"],
               r["chalice"], r["at"], r["final"], r["remaining"], r["sackAfter"],
               query.pointer("lab", "admitted_cash", i))
    for i, r in enumerate(lab("slot_limits")):
        insert(db, "roster_capacity", r["bonus"], r["bodies"], r["heavy"], r["slots"], r["without"],
               r["allowed"], r["first"], r["room"], query.pointer("lab", "slot_limits", i))
    items = cat("items_stage1")
    for i, entry in enumerate(lab("shop_actions")):
        cfg, prior = entry["config"], entry["before"]
        prices = items[cfg["item"]]["prices"]
        operations = transactions.actions(entry, len(prices))
        for j, (s, step) in enumerate(zip(entry["steps"], operations, strict=True)):
            state = dict(prior, picked=prior["picked"] and step == "duplicate")
            discount, rate = cfg.get("discount", False), cfg.get("rate", .5)
            expected, result = transactions.trade(prices, state, entry["cap"], discount=discount,
                                                  delete=step == "delete", rate=rate)
            if s != expected:
                raise ValueError(f"Shop step {i}/{j} does not match the receipt")
            insert(db, "item_trade", i+1, j+1, cfg["item"], cfg["action"], step, result, prior["cash"],
                   prior["cash"]-s["cash"], s["cash"], prior["level"], s["level"], prior["stock"], s["stock"],
                   entry["cap"], discount and not prior["used"], s["used"], rate,
                   query.pointer("lab", "shop_actions", i, "steps", j))
            prior = s
    for i, entry in enumerate(lab("core_actions")):
        cfg, end = entry["config"], entry["steps"][-1]
        added = set(end["owned"])-set(cfg["ids"])
        if len(added) > 1:
            raise ValueError("Unexpected simultaneous grants")
        insert(db, "core_transaction", i+1, cfg["machine"], cfg["action"], cfg["count"], end["count"],
               len(cfg["ids"]), len(end["owned"]), cfg.get("old"),
               cfg["new"] if cfg["action"] != "discard" else None, next(iter(added), None),
               end["balance"]-cfg["cash"], end["wait"], end["pending"], query.pointer("lab", "core_actions", i))
        for j, s in enumerate(entry["steps"]):
            insert(db, "core_step", i+1, j+1, s["action"], s["balance"], s["wait"], s["count"],
                   s["active"], s["pending"], s["deferred"], s["resume"], s["confirm"], s.get("denied"),
                   s.get("type"), encode(s.get("offers", {})), encode(s["owned"]),
                   query.pointer("lab", "core_actions", i, "steps", j))


def budgets(db, lab):
    sample = 0
    for source in ("leaf_history", "leaf_admission"):
        try:
            records = lab(source)
        except KeyError:
            if source != "leaf_admission":
                raise
            continue
        for i, r in enumerate(records):
            sample += 1
            x = r["config"]
            insert(db, "leaf_charge", sample, not x["same"], x.get("admitted", False), x["paid"], x["win"],
                   x["ids"][-1], x["x2"], r["basis"], r["quote"], r["before"]-r["final"]-200*x["x2"],
                   r["final"], bool(r["mod"]["priceDiscount"]), r["mod"]["fixed"],
                   query.pointer("lab", source, i))
    for i, r in enumerate(lab("wave_income")):
        x, post = r["config"], r["post"]
        insert(db, "wave_payment", i+1, x["wave"], x["win"], x.get("gameOver", False), x["t"], x["dead"],
               x.get("loot", 0), x.get("bonus", 0), x.get("refund", 0), post["freeSpinCredits"], *r["pops"],
               post["coins"], post["jungsu"], post["spinsLeft"], post["spinCost"],
               query.pointer("lab", "wave_income", i))
    for i, r in enumerate(lab("wave_cash")):
        for j, v in enumerate(r["attempts"], 1):
            insert(db, "next_spin", i+1, j, r["x2"], r["config"]["credits"], r["config"]["start"],
                   v["before"], v["credits"], v["remaining"], v["price"], v["ok"], v["coins"], v["paid"],
                   v["after"], v.get("multiplier"))
    for i, r in enumerate(lab("wave_donors")):
        mods = r["mods"]
        insert(db, "donor_order", r["calls"][0]["wave"], r["first"], r["second"], r["leaf"],
               mods.get("forced", [None])[0], mods["fixed"], mods["jokers"], r["price"],
               r["coins"], query.pointer("lab", "wave_donors", i))
    for r in lab("poor_wins"):
        insert(db, "low_balance_quest", r["coins"], r["paid"], r["bet"], r["win"], r["started"],
               r["after"], r.get("signal"), r["done"])


def payouts(db, lab):
    for key, r in lab("delivery_totals").items():
        source, name, i, phase = (r[k] for k in ("file", "name", "index", "phase"))
        v = lab(source)[name][i][phase]
        insert(db, "payout", key, name, i+1, phase, r["grid"], r["multiplier"], r["prior"],
               encode(r["ids"]), r["jackpot"], r["calls"], r["base"], r["extra"], r["members"],
               r["essence"], r["special_step"], r["step"], r["symbol"], r["forced"], r["ordinary_prism"],
               query.pointer("lab", source, name, i, phase))
        for x in v["calls"]:
            insert(db, "payout_line", key, x["step"], x["line"], x["sym"], x["n"], x["special"])
        for j, x in enumerate(v["members"], 1):
            insert(db, "payout_member", key, j, x["symbol"], x["grade"], x["chance"], x["marker"],
                   x.get("forcedStep"))
        for j, x in enumerate(v.get("extras", ()), 1):
            insert(db, "payout_extra", key, j, x["sourceKey"], x["sym"], x["count"])


def fields(db, lab):
    import formations
    import poison

    for key, p in lab("poison_rules").items():
        insert(db, "poison_case", key, p["wave"], p["level"], p["next_level"], p["delay"], p["cap"],
               p["scale"], p["trials"], p["applications"], p["replaced"], p["retained"], p["observed_pulses"],
               p["first_amount"], p["next_amount"], query.pointer("lab", "poison_rules", key))
        for i, r in enumerate(lab("poison_pulses")[key]):
            after = r.get("second", {})
            insert(db, "poison_trial", key, r["seed"], r["enemy"], r["boss"], r["cap"], r["hits"],
                   r.get("at"), r.get("later"), after.get("owner"), after.get("dur"), after.get("timer"),
                   r.get("stop"), len(r["pulses"]), query.pointer("lab", "poison_pulses", key, i))
            for k, x in enumerate(r["pulses"]):
                changed = poison.replaced(r) and x["tick"] > r["later"]
                insert(db, "poison_pulse", key, r["seed"], k+1, x["tick"], x["tick"]-r["at"],
                       r["other"] if changed else r["lv"], x["amount"], x["loss"],
                       query.pointer("lab", "poison_pulses", key, i, "pulses", k))
    for name, s in lab("formation_costs").items():
        insert(db, "formation", name, s["size"], s["layout"], s["donor_count"], len(s["gear"]),
               s["essence"], query.pointer("lab", "formation_costs", name))
        for k, slot in s["donors"].items():
            insert(db, "formation_donor", name, k, slot["sym"], slot["grade"], slot["copies"])
        for k, amount in s["gear"].items():
            insert(db, "formation_gear", name, k, amount)
        for j, owner in enumerate(s["owners"]):
            insert(db, "formation_member", name, j+1, owner)
            for n, key in enumerate(s["loadouts"][j], 1):
                insert(db, "formation_imprint", name, j+1, n, key, 5)
    for key, s in lab("formation_rates").items():
        p = s["wins"]
        insert(db, "field_case", key, s["team"], s["wave"], s["level"], s["poison_scale"], p["trials"],
               p["count"], p["rate"], p["low"], p["high"], s["leaked"], s["overtime"], s["duration"],
               s["final_hp"], s["deaths"], s["kills"], s["lineups"], s["peak"],
               query.pointer("lab", "formation_rates", key))
        for i, r in enumerate(lab("formations")["cases"][key]):
            seed = r["seed"]
            end = r.get("ended", {})
            ptr = ("lab", "formations", "cases", key, i)
            insert(db, "field_trial", key, seed, r["source"], encode(r["hosts"]), r["slotCost"], r["capacity"],
                   r["inventory"], r["peak"], r["initial"], r["final"], r["leaked"], r["total"],
                   r["entered"], r["ticks"], end.get("duration", r["elapsed"]), formations.result(r),
                   "ended" in r, r["deaths"], end.get("allyDeaths"), r["kills"], r["damage"], r["taken"],
                   r.get("gold"), encode(r["itemReads"]), r["randomCalls"], query.pointer(*ptr))
            for j, a in enumerate(r["allies"]):
                final = a["final"]
                insert(db, "field_actor", key, seed, j+1, a["id"], a["x"], a["y"], a["maxhp"], a["dmg"],
                       *a["chosen"], final.get("alive"), final.get("hp"), final.get("_battleDeaths", 0),
                       final.get("_battleKills", 0), final.get("_battleDamageDealt", 0),
                       final.get("_battleSkillDamageDealt", 0), final.get("_battleTaken", 0),
                       final.get("_battleHealed", 0), query.pointer(*ptr, "allies", j))
            for j, v in enumerate(r["events"]):
                insert(db, "field_enemy", key, seed, j+1, v["id"], v["clock"], v["boss"],
                       encode(v["hosts"]), encode(v["elite"]), v.get("baseHp"), v.get("baseDmg"),
                       v["hp"], v["dmg"], v.get("poisonTick"), v.get("cap"), v.get("last"), v.get("low"),
                       query.pointer(*ptr, "events", j))
    for key, s in lab("formation_pairs").items():
        for i, trial in enumerate(s["trials"]):
            insert(db, "field_pair", s["wave"], s["level"], trial["seed"], trial["same"], *trial["wins"],
                   trial["poison"], trial["majesty"], trial["interaction"],
                   query.pointer("lab", "formation_pairs", key, "trials", i))


def team_effects(db, lab):
    for x in lab("aura_pairs"):
        insert(db, "aura_pair", x["wave"], x["id"], *x["owners"], *x["levels"], *x["attack"],
               *x["damage"], x["kind"], x["base"]["cap"], x["base"]["attack"],
               x["after"]["cap"], x["after"]["attack"], x["after"]["hp"])
    for i, x in enumerate(lab("revival_chains")):
        owner = x["owner"]
        treatment = "both" if x.get("soul") and x.get("revive") else (
            "undying_soul" if x.get("soul") else "revival" if x.get("revive") else "bare")
        t = x["trace"][0]
        events = lab("aura_rules")["revival"][owner][treatment][str(x["extra"])]
        if len(events) > 2:
            raise ValueError("Unexpected additional return")
        fields = [e.get(k) for e in (events + [{}, {}])[:2] for k in ("delay", "hp", "attack")]
        insert(db, "revival_chain", owner, treatment, x["extra"], x["final"]["_battleDeaths"],
               len(events), t["maxhp"], t["dmg"], *fields, query.pointer("lab", "revival_chains", i))


def skill_cases(db, lab):
    for key, record in lab("skill_observations").items():
        for i, t in enumerate(record["encounters"]):
            v = t["runtime"]
            insert(db, "skill_runtime", key, t["code"], t["mode"], t["ticks"], t["stop"],
                   v["kind"], v["cd"], v["dur"], v.get("maxTargets"), v.get("releaseFrame"),
                   v.get("range"), encode(v.get("dmgMul")), len(t["entered"]), len(t["cooldown_drops"]),
                   t["first_meter_tick"], t["skill"], t["heal"], t["peak_allies"], encode(t["entered"]),
                   encode(t["cooldown_drops"]), query.pointer("lab", "skill_observations", key, "encounters", i))
        if "conditional" in record:
            t = record["conditional"]
            insert(db, "skill_condition", key, t["mode"], t["ticks"], t["peaks"], t["skill"], t["heal"],
                   t["rising_hp_events"], t["cooldown_gains"], encode(t["calls"]),
                   query.pointer("lab", "conditional_samples", key))


def battles(db, lab):
    for code, data in lab("combat_samples").items():
        x = data["finish"]
        insert(db, "form_screen", code, data["ticks"], data["stop"], x["_battleDamageDealt"],
               x["_battleSkillDamageDealt"], x["hp"], x["_battleHealed"], x["_battleTakenShield"],
               x["_battleDeaths"], data["peakAllies"], encode(list(data["casts"])),
               encode(list(data["damageEvents"])))
    for owner, treatments in lab("imprint_observations").items():
        for treatment, modes in treatments.items():
            for mode, data in modes.items():
                s = data["absolute"]
                insert(db, "imprint_screen", owner, treatment, mode, s["ticks"], data["full_window"],
                       s["actor_damage"], s["skill_damage"], s["net_hp_lost"], s["max_hp_reduced"],
                       s["actor_hp"], s["healing"], s["shield"], s["kills"], s["team_peak"],
                       data["revived"], encode(data["effects"]), encode(data["delta"]))
                for n, key in enumerate(data["imprints"], 1):
                    insert(db, "imprint_member", owner, treatment, mode, n, key)
    for scenario, treatments in lab("boss_combat").items():
        for key, data in treatments.items():
            a, b, x = data["start"], data["after"], data["actor"]
            insert(db, "boss_screen", scenario, key, a["kind"], data["wave"], bool(a.get("isBoss")),
                   a["_baseMaxHP"], a["maxhp"], b["maxhp"], a["_baseDmg"], a["dmg"], b["dmg"],
                   data.get("firstTick"), data["stop"], x["_battleDamageDealt"],
                   x["_battleSkillDamageDealt"], x["hp"], encode(data.get("elite", {})),
                   encode(data.get("tribes", [])))
    for faction, bundle in lab("faction_teams").items():
        for arrangement in ("duplicate", "distinct"):
            for data in bundle[arrangement]:
                x = data["synergy"]
                insert(db, "faction_screen", faction, arrangement, data["total"], data["owner"],
                       data["count"], x.get("required"), x.get("tierIndex"), x.get("value"), encode(data))


def arena(db, lab):
    def one(kind, owner, mode, key, variant, raw, summary, path):
        # Equipment observations store a sparse delta. Retain the absolute totals as well.
        s = screens.summarize(raw)
        insert(db, "arena", kind, owner, mode, key, variant, raw.get("stage"), raw.get("level"),
               s["ticks"], s["first_hit"], s["damage"], s["skill"], s["item"], s["net_loss"],
               s["max_reduction"], s["hp"], s["healing"], s["shield"], s["kills"], s["died"],
               s["ally_change"], s["ally_damage"], s["peak"], encode(s["effects"]), encode(s),
               summary.get("queries", summary.get("requests")), summary.get("value_queries"),
               encode(summary.get("chosen", [])), encode(summary.get("delta", {})),
               query.pointer("lab", *path))

    for owner, group in lab("awakening_combat").items():
        bundle = lab("awakening_observations")[owner]
        for mode, raw in group["boundary"].items():
            one("boundary", owner, mode, "", 0, raw, bundle["boundary"][mode],
                ["awakening_combat", owner, "boundary", mode])
        for key, choices in group["choices"].items():
            for mode, raw in choices.items():
                one("awakening", owner, mode, key, 0, raw, bundle["choices"][key][mode],
                    ["awakening_combat", owner, "choices", key, mode])
    for owner, cases in lab("combat_controls").items():
        for mode, raw in cases.items():
            one("baseline", owner, mode, "", 0, raw, {}, ["combat_controls", owner, mode])
    for kind in ["item", "trait"]:
        for key, trials in lab(kind+"_combat").items():
            for i, cases in enumerate(trials):
                if cases.get("unavailable"):
                    continue
                for name, raw in cases.items():
                    owner, mode = name.split("/")
                    summary = lab("equipment_observations")[kind][key][i][name]
                    one(kind, owner, mode, key, i+1, raw, summary, [kind+"_combat", key, i, name])


def paths(db, lab):
    for owner, row in lab("awakening_orders").items():
        db.executemany("INSERT INTO awakening_path VALUES (?,?,?,?)", (
            (owner, a, b, c) for a, seconds in row["byFirst"].items()
            for b, choices in seconds.items() for c in choices.split()
        ))
    for size, totals in lab("awakening_odds")["by_size"].items():
        for count, row in totals.items():
            insert(db, "awakening_odds", int(size), int(count), row["expected"],
                   *row["probabilities"], encode(row["fractions"]))
    for name, fn in lab("callback_links").items():
        insert(db, "game_method", name, fn["arguments"], fn["vararg"])
        for text, keys in fn["references"].items():
            for key in keys:
                insert(db, "method_reference", *key.split(":", 1), name, text)


def ranges(db, lab):
    for owner, choices in lab("awakening_ranges").items():
        for candidate, rows in choices.items():
            for key, v in rows.items():
                insert(db, "awakening_range", owner, candidate, key, v["ticks"], v["maxAllies"],
                       v["attacks"], v["hurt"], v["endHP"], sum(v["calls"].values()), encode(v["calls"]),
                       encode(v["first"]), encode(v["other"]), encode(v["enemyTypes"]),
                       query.pointer("lab", "awakening_ranges", owner, candidate, key))


def response_rows(db, lab):
    def kind(x):
        return "missing" if x is None else "boolean" if type(x) is bool else "number"
    rows = lab("awakening_responses")
    dispatch = lab("awakening_delivery")
    for candidate, response in lab("awakening_deltas").items():
        for owner, result in response["owners"].items():
            active = rows[owner][candidate]["selected"]
            insert(db, "awakening_response", owner, candidate, result["skill"], result["measured"],
                   result["changed"], sum(active["reads"].values()), "native" in active or candidate in dispatch,
                   query.pointer("lab", "awakening_responses", owner, candidate),
                   query.pointer("lab", "awakening_effects", owner, candidate),
                   query.pointer("lab", "awakening_delivery", candidate) if candidate in dispatch else None)
            for channel, metrics in result["changes"].items():
                for key, x in metrics.items():
                    insert(db, "awakening_change", owner, candidate, channel, key,
                           x["control"], x["selected"], x.get("delta"), kind(x["control"]), kind(x["selected"]))

    for label, scene in lab("arrow_conditions").items():
        for arm, x in lab("arrow_rain")[label].items():
            row = scene[arm]
            insert(db, "rain_cast", label, arm, scene["near"], scene["immune"], scene["spacing"],
                   scene["released"], row["start"], row["cast"], row["launched"], row["landed"],
                   row["connection"], row["hits"], row["targets"], row["retargets"], row["damage"],
                   query.pointer("lab", "arrow_rain", label, arm))
            for arrow in x["arrows"]:
                insert(db, "rain_arrow", label, arm, arrow["index"], arrow["initial"], arrow.get("target"),
                       arrow.get("aim"), arrow.get("land"), arrow.get("knocked"), arrow.get("struck"),
                       arrow.get("lost"), arrow["startX"], arrow.get("endX"))


def effects(db, lab):
    for owner, choices in lab("awakening_effects").items():
        for key, pair in choices.items():
            a, b = pair["control"], pair["selected"]
            x, y = a["measurements"], b["measurements"]
            insert(db, "awakening_probe", owner, key, sum(b["reads"].values()), sum(a["reads"].values()),
                   sum(x[k] != v for k, v in y.items()), len(y), encode(b["reads"]),
                   query.pointer("lab", "awakening_effects", owner, key))
            db.executemany("INSERT INTO awakening_metric VALUES (?,?,?,?,?,?)",
                           ((owner, key, k, x[k], v, v-x[k]) for k, v in y.items()))


def verify(db, lib):
    bad = db.execute("PRAGMA foreign_key_check").fetchall()
    if bad or db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError(f"Failed database integrity checks {bad[:3]}")
    counts = Counter(x["kind"] for x in lib.index.values())
    imported = dict(db.execute("SELECT kind, count(*) FROM entity GROUP BY kind"))
    if counts != imported:
        raise ValueError("Entity counts disagree with the input")
    for table, key in (("form", "form"), ("imprint", "imprint"), ("quest", "quest"), ("wave", "wave"),
                       ("item", "item"), ("stone", "stone"), ("core", "core"), ("skill", "skill")):
        if db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] != counts[key]:
            raise ValueError("Wrong row count in "+table)
    if db.execute("SELECT * FROM form_skill WHERE skill NOT IN (SELECT id FROM skill)").fetchone():
        raise ValueError("Unlinked skill")
    if db.execute("SELECT * FROM setup_core GROUP BY scenario HAVING count(*)!=8").fetchone():
        raise ValueError("Wrong core count")
    if db.execute("SELECT * FROM spin_session LEFT JOIN session_core USING(scenario) "
                  "GROUP BY scenario HAVING count(core)!=8").fetchone():
        raise ValueError("Incomplete spin session")
    if db.execute("SELECT count(*) FROM prism").fetchone()[0] != len(lib.load("lab", "prism_five")):
        raise ValueError("Prism view is incomplete")
    return imported


def progression(db, lab):
    profile = lab("research_profiles")
    for name in profile["names"]:
        insert(db, "upgrade_effect", name, encode(profile["only"][name]), encode(profile["allExcept"][name]))
    for key, row in profile["tiers"].items():
        odds = row["odds"]
        insert(db, "grade_research", *map(int, key.split("/")), row["prism"],
               *(odds[k] for k in ("normal", "advanced", "rare", "legendary", "prism")),
               query.pointer("lab", "research_profiles", "tiers", key))
    for label, row in lab("unlock_effects").items():
        for group in ("traits", "stones"):
            for key, x in row[group].items():
                insert(db, "unlock_probe", label, group[:-1], key, x.get("unlocked", x.get("available")),
                       x.get("roll"), encode(x["pack"]) if "pack" in x else None,
                       query.pointer("lab", "unlock_effects", label, group, key))
    for name, cost in lab("promotion_costs").items():
        path = query.pointer("lab", "prism_routes", name)
        insert(db, "prism_progress", name, cost["owner"], cost["mode"], cost["donors"],
               encode(cost["grades"]), *cost["milestones"], cost["five_level"], cost["five_rank"],
               cost["last_level"], cost["hp"], cost["attack"], cost["period"], *cost["choices"], path)
        raw = lab("prism_routes")[name]
        for i, step in enumerate(raw["steps"]):
            insert(db, "prism_intake", name, i+1, step["donor"], step["grade"], step["action"],
                   step.get("request"), step["preview"], step["bonus"], step["lunch"], step["level"], path+f"/steps/{i}")
        for j, x in enumerate(raw["picks"]):
            insert(db, "prism_decision", name, j+1, x["at"], x["after"]["absorbLV"], x["before"]["rank"],
                   x["after"]["rank"], x["after"]["awake"], encode(x["offer"]), x["choice"], path+f"/picks/{j}")
    for d, row in lab("door_availability").items():
        insert(db, "door_pool", row["after_wave"], row["depth"], row["gold"], row["essence"], row["picks"],
               row["n"], row["hosts_same"], *(row["shown"].get(k, 0) for k in ("core", "gold", "essence", "fate")),
               encode(row["empty"]), encode(row["live"]), query.pointer("lab", "door_seeds", int(d)-1))
    for i, row in enumerate(lab("door_rewards")):
        cfg = row["config"]
        first, last = row["steps"][0], row["steps"][-1]
        insert(db, "door_grant", cfg["wave"]-1, cfg["reward"], cfg["action"], cfg["wait"],
               last["gold"]-first["gold"], last["essence"]-first["essence"], last["n"]-first["n"],
               last["held"], last["t"]["spinCountdown"], query.pointer("lab", "door_rewards", i))
    for i, row in enumerate(lab("door_fate")):
        before = row["before"]
        after = row.get("after", before)
        done = [k for k, v in after["quests"].items() if v["completed"] and not before["quests"][k]["completed"]]
        insert(db, "door_fate", 30+10*row["d"], row["case"], encode(list(before["hand"])),
               encode(row["roles"]), encode(row["hosts"]), encode(sorted(done)),
               after["ready"]-before["ready"], query.pointer("lab", "door_fate", i))
    for row in lab("wave_scores"):
        for line in row["lines"]:
            insert(db, "local_score", row["wave"], line["pct"], line["score"], row.get("medal"))


def stone_rows(db, lab):
    for profile, v in lab("stand_catalog").items():
        for j, row in enumerate(v["offers"]):
            path = query.pointer("lab", "stand_catalog", profile, "offers", j)
            for pos, card in enumerate(row["offer"], 1):
                insert(db, "stand_offer", profile, row["roll"], pos, v["slots"], v["show"], card or None, path)
    for k, tests in lab("stand_receipts").items():
        for mode, row in tests.items():
            wallet = row["wallet"]
            insert(db, "stand_payment", k, mode, row["price"], row["before"], wallet["balance"],
                   len(wallet["charges"]), row.get("bought", {}).get("index"), row.get("restored", {}).get("index"),
                   row["after"], row["gold"], query.pointer("lab", "stand_receipts", k, mode))
    for tag, r in lab("stone_receipts").items():
        k, mode = tag.split("/")
        start, end = r["before"], r.get("settled", r["active"])
        insert(db, "stone_use", k, mode, r["cfg"]["source"], r["index"], r["ready"], r["allow"], r["used"],
               r.get("tick"), start["coins"], end["coins"], start["spinsLeft"], end["spinsLeft"],
               r.get("postPrice"), r.get("follow"), r.get("after", {}).get("coins"), len(r.get("actors", [])),
               r.get("promoted", 0), query.pointer("lab", "stone_receipts", tag))
        for j, a in enumerate(r.get("actors", []), 1):
            insert(db, "stone_actor", k, mode, j, a["sym"], a["grade"], a["rank"], a["absorbLV"],
                   encode(list(a["traits"])), a.get("subclassKey"))
    for quest, record in lab("quest_pairs").items():
        for other in record["conflicts"]:
            insert(db, "quest_conflict", quest, other)
    for wave, counts in lab("panel_counts").items():
        insert(db, "quest_panel", int(wave), counts["available"], counts["A"], counts["S"],
               query.pointer("lab", "panel_counts", wave))
    for tag, r in lab("card_cycle").items():
        slot = r["slot"]
        card = r.get("afterUse", r["next"])["cards"][slot-1]
        insert(db, "quest_refresh", r["wave"], slot, r["mode"], r["before"]["cards"][slot-1]["can"],
               r["hit"], r["reopen"], r["next"]["ready"], r.get("late"), card.get("quest", {}).get("assignedWave"),
               query.pointer("lab", "card_cycle", tag))


def comeback_draws(db, lab):
    import rules
    for i, row in enumerate(lab("lever_test")):
        initial = len(rules.evaluate(row["generated"])[0]) if row["allowed"] else None
        insert(db, "comeback_draw", row["mode"], row["wave"], row["kind"], row["pending"],
               row["seed"], row["allowed"], row.get("paid"), row["remaining"], row.get("generated"),
               encode(list(row.get("fixed", []))), initial, row.get("prepared"), row.get("code"),
               row.get("lines"), row.get("count"), query.pointer("lab", "lever_test", i))
    for i, row in enumerate(lab("draw_income")):
        for j, t in enumerate(row["steps"]):
            insert(db, "reveal_credit", row["mode"], row["free"], row["echo"], row["code"], j+1,
                   t["lines"], t["jackpot"], t["revealed"]-t["before"], t["settled"]-t["revealed"],
                   query.pointer("lab", "draw_income", i, "steps", j))


def journey_controls(db, lab):
    from journey import arr
    for k, x in lab("carry").items():
        forced = [v["forcedStep"] for v in x["line"]["members"] if v.get("forcedStep")]
        insert(db, "donor_carry", k, x["line"]["code"], 550-x["paid"], len(x["units"]), forced[0],
               len(forced), x["battleSlots"], x["team"], x.get("nextAttempt") is False, x["donor"],
               x.get("joker"), x["price"], encode(arr(x["mods"].get("forced"))), query.pointer("lab", "carry", k))
    evidence = lab("carry_value")
    def inherit(family, key, i, r, path):
        insert(db, "inherit_test", family, key, i+1, r["signature"], r["donor"]["absorbLV"],
               encode(r["held"]), r["level"], r["bonus"], r["final"]-r["before"],
               query.pointer("lab", "carry_value", family, *path))
    for key, rows in evidence["chains"].items():
        for i, r in enumerate(rows):
            inherit("chains", key, i, r, (key, i))
    for family in ("swaps", "sets"):
        for i, r in enumerate(evidence[family]):
            inherit(family, r["held"][0]["id"], i, r, (i,))
    for profile, suites in lab("market_cycle").items():
        for group, rows in suites.items():
            for i, r in enumerate(rows):
                insert(db, "shop_refresh", profile, group, i+1, r["id"], r["before"].get("cycle"),
                       r["before"]["pending"], r.get("prev"), r.get("shown"), r["after"].get("cycle"),
                       bool(r.get("call")), r.get("call", {}).get("j"), r["after"]["price"],
                       query.pointer("lab", "market_cycle", profile, group, i))
    for i, r in enumerate(lab("bounty")):
        x = r["config"]
        end = r["attempts"][-1]
        insert(db, "bounty_receipt", i+1, x["wave"], x.get("flag") or None, x.get("hp", 0),
               x["meter"], x["bounty"], sum(a["amount"] for a in r["receipts"]), sum(end["meter"]),
               end["counted"], query.pointer("lab", "bounty", i))
    for i, r in enumerate(lab("bounty_hits")):
        x = r["config"]
        insert(db, "bounty_hit", i+1, x.get("flag") or None, x.get("parent") or None, x.get("effect"),
               encode(x), r["owner"], r["scorer"], r["bounty"], r["kill"], sum(r["payout"]),
               query.pointer("lab", "bounty_hits", i))


def rarity_cases(db, lab):
    import formations
    for k, v in lab("grade_inputs").items():
        insert(db, "grade_plan", k, v["branch"], v["arm"], v["owner"], v["form"], v["level"], v["grade"],
               v["contacts"], v["bodies"], v["stats"]["hp"], v["stats"]["atk"], v["fifth"], v["copies"],
               encode(v["imprints"]), encode(v["levels"]), query.pointer("lab", "grade_trials", "plans", k))
        for sig, n in v["donors"].items():
            insert(db, "grade_donor", k, sig, n)
    pairs = lab("grade_pairs")
    for k, rows in lab("grade_trials")["cases"].items():
        plan = k.rsplit("/", 1)[0]
        for i, v in enumerate(rows):
            u = v["allies"][0]
            ref = pairs[k]["trials"][i]
            insert(db, "grade_battle", plan, v["wave"], v["seed"], formations.result(v),
                   v.get("ended", {}).get("duration", v["elapsed"]), v["leaked"], v["final"], v.get("depleted"),
                   v["ticks"], v["kills"], v["damage"], v["deaths"], u["final"].get("alive", False),
                   encode(u["chosen"]), v["total"], ref["same_spawns"], ref["delta"],
                   query.pointer("lab", "grade_trials", "cases", k, i))


def echo_cases(db, lab):
    for i, r in enumerate(lab("echo_late")):
        s = r["first"]
        t = r.get("second", {})
        insert(db, "echo_test", r["col"], r["kind"], r["free"], r["ending"], r["code"], r["last"],
               r.get("used", False), r.get("reel", {}).get("code"), s["after"]-s["before"],
               t["admit"]-t["before"] if t else None, t["after"]-t["admit"] if t.get("start") else None,
               r["battle"]-r["final"] if "battle" in r else None, query.pointer("lab", "echo_late", i))


def journeys(db, lab):
    import road
    from journey import arr
    rates = lab("road_rates")
    for k, x in lab("road_config").items():
        opts = x["opts"]
        g = rates[k]
        insert(db, "journey_policy", k, g["fixture"], x["profile"], x["machine"], opts["target"],
               x["map"], encode(opts), g["n"], g["survived_mean"], g["survived_median"], g["terminal"],
               query.pointer("lab", "road_config", k))
        for i, target in enumerate(opts["targets"], 1):
            insert(db, "journey_target", k, i, target, target in opts["boost"])
    samples = lab("road_samples")
    for key, data in lab("road").items():
        v = samples[key]
        insert(db, "journey_run", key, v["policy"], v["seed"], v["fixture"], v["first"], v["last"],
               v["horizon"], v["terminal"], v["waves"], v["survived"], v["wins"], v["doors"],
               v["gold"], v["essence"], v["hp"], v["paid_gold"], v["spins"], v["jackpots"],
               v["guaranteed"], v["new_prism"], v["reached"]["new_prism"], v["reached"]["guaranteed"],
               v["reached"]["developed"], v["peak"]["prism"], v["peak"]["level"], v["peak"]["targets"],
               query.pointer("lab", "road", key))
        for index, row in enumerate(data["rows"]):
            def where(*path):
                return query.pointer("lab", "road", key, "rows", index, *path)
            t = road.wave_view(row, data["opts"])
            w = t["wave"]
            insert(db, "journey_wave", key, w, t["outcome"]=="win", t["terminal"], t["hp"], t["hp_left"],
                   t["elapsed"], t["deaths"], t["gold"], t["before_battle"], t["interest"], t["battle_income"],
                   t["gold_left"], t["essence"], t["essence_left"], t["shop_cost"], t["spins"], t["paid"],
                   t["declined"], t["jackpots"], t["guaranteed"], t["new_prism"], t["stone_prism"],
                   t["ready"], t["slots"], t["prism"], t["developed"], t["level"], t["reserved"], t["redeemed"],
                   t["door"], t["hands"], t["swaps"], t["rerolls"], encode(t["held"]),
                   encode(arr(row["equipment"])), where())

            def incoming(kind, member, *path):
                insert(db, "journey_source", key, w, member["id"], kind, member["symbol"], member["grade"],
                       member["rank"], member["level"], encode(arr(member["traits"])), where(*path))
            for i, stone in enumerate(row.get("stones", [])):
                for j, u in enumerate(stone.get("joined", [])):
                    incoming("stone", u, "stones", i, "joined", j)
            if "member" in row.get("contract", {}):
                incoming("hire", row["contract"]["member"], "contract", "member")
            for i, spin in enumerate(row["spins"]):
                mods = spin.get("mods", {})
                b = spin["before"]
                sequence = arr(spin["stages"])
                received = arr(spin.get("joined"))
                insert(db, "journey_draw", key, w, i+1, spin["ok"], spin.get("paid"),
                       b["coins"]-spin["balance"], mods.get("rewardMul")==2, b["slots"], b["pending"],
                       encode(arr(mods.get("forced"))), mods.get("jokers"),
                       "blast" if "blast" in spin else "nudge" if "reel" in spin else None,
                       spin["grid"], sequence[-1]["code"] if sequence else None,
                       sum(t["award"] for t in sequence), len(received), sum(u["grade"]=="prism" for u in received),
                       sum(bool(u.get("forcedStep")) for t in sequence for u in t["members"]), where("spins", i))
                if spin["ok"]:
                    v = road.draw_view(spin)
                    insert(db, "journey_board", key, w, i+1, v["generated"], encode(arr(spin["forced"])),
                           v["overlaid"], v["pending"], v["visible"], v["preparation"], v["reveal"],
                           v["source_lines"], v["fixed_lines"], v["pending_lines"], v["initial_lines"],
                           v["delayed"], v["initial"], where("spins", i))
                    for j, t0 in enumerate(sequence):
                        insert(db, "journey_stage", key, w, i+1, j+1, t0["phase"], t0["code"], len(t0["calls"]),
                               t0["award"], t0["essence"]-t0["initial"], len(t0["members"]),
                               sum(u["grade"] == "prism" for u in t0["members"]),
                               sum(bool(u.get("forcedStep")) for u in t0["members"]),
                               where("spins", i, "stages", j))
                for j, u in enumerate(received):
                    incoming("slot", u, "spins", i, "joined", j)
            for origin, path, batch in (("countdown", ("hands",), row["hands"]),
                                       ("door", ("door", "hands"), row.get("door", {}).get("hands", []))):
                for i, h in enumerate(batch):
                    insert(db, "journey_choice", key, w, h["order"], origin, encode(h["tries"]), h["initial"],
                           len(h["tries"])-1, h["cost"], h.get("grant"), h.get("replaced"), h["next"],
                           encode(arr(h["after"])), where(*path, i))
            for i, actor in enumerate(row["field"]):
                insert(db, "journey_body", key, w, actor["id"], i+1, actor["symbol"], actor["grade"],
                       actor["rank"], actor["level"], actor.get("owner"), actor["awakened"],
                       encode(arr(actor["traits"])), encode(arr(actor["imprints"])), encode(arr(actor["chosen"])),
                       road.completed(actor), encode(row["fighters"][i]), where("field", i))
            for i, step in enumerate(row["steps"]):
                if step["kind"] != "intake":
                    continue
                victim = step["victim"]
                net = step["after"]["level"] - step["before"]["level"]
                insert(db, "journey_transfer", key, w, i+1, step["phase"], step["before"]["id"], victim["id"],
                       victim["symbol"], victim["grade"], victim["level"], step["tag"], step["action"],
                       step.get("request"), step["fromDonorImprints"], net-step["preview"], net, step["gold"],
                       step["gain"], where("steps", i))


def target_rows(db, lab):
    for key, xs in lab("target_windows").items():
        for i, t in enumerate(xs):
            insert(db, "journey_window", key, t["wave"], t["position"], t["target"], t["status"],
                   encode(t["held"]), t["target_cores"], t["reserve"], t["consumed"], t["carried"],
                   t["seal"], t["bet_owned"], t["fixed"], t["doubled"], t["ready"], t["paid"],
                   t["jokers"], t["joker_chance"], t["named_ban"], t["assisted"], t["awarded"],
                   t["guaranteed"], t["aimed"], t["incidental"], query.pointer("lab", "target_windows", key, i))


def prism_growth(db, lab):
    for key, records in lab("prism_growth").items():
        for uid, p in records.items():
            ref = query.pointer("lab", "prism_growth", key, uid)
            insert(db, "prism_growth", key, p["actor"], p["wave"], p["origin"], p["symbol"], p["retired"],
                   p["deployments"], p["transfers"], p["excess"], p["displaced"], p["supply_bound"],
                   p["fed_bound"], p["peak"], p["last"]["total"], p["best_capped"], p["first_supply"],
                   p["first_fed"], p["first_complete"], p["first_field"], p["outcome"], ref)
            for sig, count in p["supply"].items():
                insert(db, "prism_material", key, p["actor"], sig, count, p["fed"].get(sig, 0))
            for t in p["fields"]:
                insert(db, "prism_deployment", key, p["actor"], t["wave"], t["level"], t["total"],
                       t["capped"], t["fed_bound"], t["supply_bound"])
            v = p.get("payout")
            if v:
                insert(db, "prism_payout", key, p["actor"], v["wave"], v["draw"], v["phase"], v["code"],
                       v["jackpot"], v["doubled"], v["guaranteed"],
                       query.pointer("lab", "prism_growth", key, uid, "payout"))
    for key, records in lab("prism_groups").items():
        for label, g in records.items():
            insert(db, "prism_group", key, g["wave"], g["draw"], g["size"], g["guaranteed"], encode(g["actors"]),
                   g["first_retirement"], len(g["fields"]), g["shared_bound"], g["peak_deployed"],
                   g["first_possible"], g["first_complete"], query.pointer("lab", "prism_groups", key, label))


def build(db, lib):
    db.executescript((HERE/"schema.sql").read_text(encoding="utf-8"))
    with db:
        sources(db, lib)
        def lab(name):
            return lib.load("lab", name)
        def cat(name):
            return lib.load("catalog", name)
        roster(db, lab, cat)
        if "skill_observations" in lib.meta["files"]:
            skill_cases(db, lab)
        if "trait_pools" in lib.meta["files"]:
            trait_rows(db, lab, cat)
        if "awakening_orders" in lib.meta["files"]:
            paths(db, lab)
        if "awakening_ranges" in lib.meta["files"]:
            ranges(db, lab)
        if "awakening_effects" in lib.meta["files"]:
            effects(db, lab)
        if "awakening_deltas" in lib.meta["files"]:
            response_rows(db, lab)
        economy(db, lab, cat)
        waves(db, lab)
        if "lever_test" in lib.meta["files"]:
            comeback_draws(db, lab)
        if "grade_trials" in lib.meta["files"]:
            rarity_cases(db, lab)
        if "echo_late" in lib.meta["files"]:
            echo_cases(db, lab)
        if "road" in lib.meta["files"]:
            journey_controls(db, lab)
            journeys(db, lab)
        if "prism_growth" in lib.meta["files"]:
            prism_growth(db, lab)
        if "target_windows" in lib.meta["files"]:
            target_rows(db, lab)
        if "stone_receipts" in lib.meta["files"]:
            stone_rows(db, lab)
        if "research_profiles" in lib.meta["files"]:
            progression(db, lab)
        slots(db, lab)
        if "session_rates" in lib.meta["files"]:
            sessions(db, lab)
        if "funded_rates" in lib.meta["files"]:
            funded(db, lab)
        if "delivery_totals" in lib.meta["files"]:
            payouts(db, lab)
        if "wave_income" in lib.meta["files"]:
            budgets(db, lab)
        if "deal_odds" in lib.meta["files"]:
            offers(db, lab)
        if "core_paths" in lib.meta["files"]:
            core_paths(db, lab)
        if "core_actions" in lib.meta["files"]:
            trades(db, lab, cat)
        if "aura_rules" in lib.meta["files"]:
            team_effects(db, lab)
        if "formation_rates" in lib.meta["files"]:
            fields(db, lab)
        battles(db, lab)
        arena(db, lab)
        verify(db, lib)


def export(folder, target):
    """Create a new derived file. Never overwrite an existing arbitrary database."""
    lib = query.Library(folder)
    target = Path(target)
    if target.suffix not in {".sqlite", ".sqlite3"}:
        raise ValueError("Use .sqlite or .sqlite3 for the offline index")
    lib.verify()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".building-") as tmp:
        draft = Path(tmp)/target.name
        db = sqlite3.connect(draft)
        try:
            build(db, lib)
        finally:
            db.close()
        if target.exists():
            if analyze.digest(target) != analyze.digest(draft):
                raise FileExistsError(f"Choose a new --out to preserve {target}")
        else:
            draft.rename(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    src = args.snapshot or query.newest()
    dest = args.out or src.parent/("stage1-"+src.name.removeprefix("mechanics-")+".sqlite3")
    print(export(src, dest))
