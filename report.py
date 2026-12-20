"""Render the English quick reference from one accepted local pair of snapshots."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import compare
import query


def pct(rate, decimals=2):
    return f"{100*rate:.{decimals}f}%"


def span(rate):
    return f"{pct(rate['low'])} to {pct(rate['high'])}"


def row(*fields):
    return "| "+" | ".join(str(x).replace("|", "\\|").replace("\n", " ") for x in fields)+" |"


def table(headers, rows):
    return "\n".join([row(*headers), row(*["---"]*len(headers)), *(row(*v) for v in rows)])


def headings(contents):
    return "\n\n".join(str(x).strip() for x in contents)+"\n"


def trait_odds(lab):
    chances = lab("trait_chances")
    rows = []
    for code, form in sorted(lab("forms").items()):
        if form["grade"] != "prism" or not form.get("owner"):
            continue
        owner = form["owner"]
        base, full = (chances[owner][k] for k in ("base", "full"))
        rows.append((owner, form["name_en"], pct(base["all"].get("22", 0)),
                     pct(full["all"].get("22", 0)), pct(full["allMax"].get("22", 0), 3),
                     pct(full["all"].get("32", 0))))
    return [
        "## Traits on the way to rank 3",
        "Choose the final class route in advance. Start with a given grade and room for Heavyweight. "
        "Complete both promotions. The base pool uses no research, the full pool includes Growth Branch. "
        "Each percentage asks whether you can obtain one specific trait if you take it when offered. "
        "The first two percentage columns compare Skill Acceleration (22) under both profiles.",
        table(["ID", "Class", "22 base", "22 full", "22 at −16% full", "Heavyweight full"], rows),
        "Two class cards at rank 2 have different traits. At rank 3 the chosen branch has one final class "
        "with one or three distinct trait offers. An unchosen rank 2 trait can reappear. "
        "Use `query.py traits W10/22,32` for the two traits together. Use `--no-room` to "
        "remove Heavyweight or `--highest` for the last listed variant of each requested trait. "
        "See `trait_path` for synthetic donor or stone promotions and `trait_sample` for native draws.",
    ]


def stone_market(lab):
    rows = lab("stone_summary")
    cases = lab("stone_receipts")
    wins = sum(r["used"] for r in cases.values())
    n = len(lab("stand_catalog")["full"]["offers"])
    conflicts = sum(k < j for k, v in lab("quest_pairs").items() for j in v["conflicts"])
    panels = lab("panel_counts")
    return [
        "## Stones and quest panels",
        f"Full research. The stand column counts visible offers in {n} numbered rolls. The price is in Originite. "
        "A dash marks a stone absent from that menu. Prism is the chance per grade draw. Omen allows a choice "
        "from three, with one grant. Mastery and Galaxy raise their recipient to the threshold for the target rank.",
        table(["ID", "Name", "Tier", "Stand", "Price", "Units", "Choices", "Rank", "Prism per draw"],
              [(k, r["name"], r["grade"], r["displayed"], r["price"] if r["displayed"] else "—",
                r["grants"], r["pick"] or "—", r["rank"], pct(r["prism"], 2)) for k, r in rows.items()]),
        f"{wins} of {len(cases)} controlled card uses succeeded. Pending, failed and previously used quests "
        "provide the negative controls. The stone consumed its own credit. With zero gold and no ordinary spins "
        "left each stone still paid out, and the following normal request was refused.",
        f"Quest compatibility excludes {conflicts} different unordered pairs. A hand allows at most one of "
        "C07, C08, B06, B07 and A07. The final card has a separate A/S draw before selecting a compatible "
        "combination. A larger count in one branch gives it no extra weight in that draw.",
        table(["Wave", "Available quests", "C/B/A hands", "C/B/S hands"],
              [(k, panels[k]["available"], panels[k]["A"], panels[k]["S"])
               for k in ("1", "10", "11", "40", "41", "120", "121", "150", "151", "1000")]),
        "The table assumes fresh quest history, an empty roster, 1,000 gold, all flags open and explicit Endless "
        "context. Use `query.py panel 41/S --held S04` to count matching hands. See `card_cycle` for the "
        "separate reroll and reopening cases. A completed reward carried past a boss can refill its slot on use.",
    ]


def progression(lab):
    profiles = lab("research_profiles")
    doors = lab("door_availability")
    n = sum(row["n"] for row in doors.values())
    absent = sum(row["absent"].get("core", 0) for row in doors.values())
    matching = sum(row["hosts_same"] for row in doors.values())
    costs = {v["mode"]: v for v in lab("promotion_costs").values() if v["owner"] == "W09"}
    return [
        "## Starting resources and roster development",
        "Each profile uses fresh upgrade flags. The private initializer stops after the resource assignments. "
        "Starting gold, starting Essence, available spins and free credits have separate fields.",
        table(["Profile", "Gold", "Essence", "Spin slots", "Free credits", "Redraws", "Ordinary Prism rate"],
              [(k, *(profiles[k]["start"][f] for f in ("coins", "jungsu", "spinsLeft", "freeSpinCredits",
                                                      "coreFreeRerollsRemaining")),
                pct(profiles[k]["probabilities"]["odds"]["prism"])) for k in ("base", "full")]),
        "An ordinary Prism draw needs both Rare and Prism research in the cumulative tier tests. "
        "With those gates closed, the stone pack builder moves Prism probability to Legendary. "
        "The Eclipse Stone enters the S pool when Prism is open. Use `grade_research` and `unlock_probe`.",
        "### One Phantom from rank 1",
        "Supply five each of A, W, S, M and D in Normal grade. The first 25 donors fill five imprints. "
        "The later donors in a grade row convert a different signature. The default and convert controls "
        "repeat a capped signature. Each Lunchbox row forces its stated variant on every donor. "
        "The milestone columns count donor transfers. The final state requires both the fifth maxed imprint "
        "and the third awakening.",
        table(["Donor plan", "Rank 2", "Rank 3", "First", "Second", "Third", "Total", "Final level", "HP"],
              [(k, *v["milestones"], v["donors"], v["last_level"], v["hp"]) for k, v in costs.items()]),
        "The 12 final Prism forms share these counts. This fixture omits promotion traits. "
        "Choices come from real hands with fixed draw indices. The experiment supplies the donors. "
        "Use `prism_progress`, `prism_intake` and `prism_decision` to inspect any path.",
        "## Doors and pending quests",
        f"Each of {len(doors)} depths has 128 paired seeds. With an empty quest panel all {n:,} offers "
        f"included a core. With unfinished A and B cards, {absent:,} offers ({pct(absent/n)}) omitted it. "
        f"In {matching:,} pairs the three host combinations stayed the same. Within each pair only the "
        "quest panel changed. This fixed seed panel describes availability under the two conditions.",
        table(["After wave", "Gold", "Essence", "Core picks", "Empty panel at seed 42", "Unfinished at seed 42",
               "Fate completions"],
              [(r["after_wave"], r["gold"], r["essence"], r["picks"], ", ".join(r["empty"]),
                ", ".join(r["live"]), r["completed"]) for k, r in doors.items()
               if int(k) in (1, 2, 3, 4, 5, 6, 7, 8, 11, 97)]),
        "Each row lists alternatives. A bonus hand adds one to the selection counter even after Skip. "
        "A positive previous wait resumes after the bonus. A ready ordinary hand survives the bonus. "
        "Fate completes eligible slots 3 then 2, with up to two completions from depth 5. "
        "Use `door_pool`, `door_grant` and `door_fate`.",
    ]


def funded(lab):
    d = lab("funded_rates")
    n = sum(v["trials"] for v in d.values())
    paid = sum(v["step"]["count"] for v in d.values())
    verified = sum(v["guaranteed"] for v in d.values())
    others = sum(v["incidental_on_hit"] for v in d.values())
    cases = []
    for k, r in sorted(d.items(), key=lambda p: (p[1]["target"] != "W", p[1]["target"],
                                                p[1]["offset"], p[1]["second"], p[0])):
        s = r["step"]
        cases.append((k, r["target"], " ".join(r["ids"]), 1+r["second"], r["offset"], int(r["bet"]),
                      r["blast_uses"], r["rotation_uses"], r["followup_uses"],
                      f"{s['count']:,}/{s['trials']:,}", pct(s["rate"]), span(s),
                      f"{100*r['guaranteed']/s['trials']:.2f}", f"{r['w41_after']:.2f}",
                      f"{r['guaranteed_per_1000g']:.3f}"))
    contrasts = [
        ("reference", "torchCandle"), ("reference", "torchReverse"), ("torchCandle", "torchReverse"),
        ("torchCandle", "cube"), ("torchCandle", "rebound"), ("torchReverse", "cubeReverse"),
        ("torchReverse", "reverseRebound"), ("reference", "hotSecond"),
        ("torchReverse", "hotSecond"), ("blastSecond", "hotSecond"), ("hotSecond", "hotTooth"),
        ("tornOff", "tornCandle"), ("tornHotOff", "tornHot"), ("tornCandle", "tornHot"),
        ("tornCandle", "tornReverse"), ("tornCandle", "tornRebound"),
        *((f"reference{k}", f"hot{k}") for k in "ASMHD"),
        *((f"reverse{k}", f"hot{k}") for k in "ASMHD")
    ]
    changes = []
    for a, b in contrasts:
        c = compare.contrast(d[a]["step"], d[b]["step"], len(contrasts))
        changes.append((a, b, f"{100*c['difference']:+.2f}",
                        f"{c['low']*100:+.2f} to {c['high']*100:+.2f}",
                        f"{d[b]['w41_after']-d[a]['w41_after']:+.2f}"))
    costs = []
    for k in ("reference", "torchReverse", "hotSecond", "hotTooth", "leafCandle", "leafHot",
              "clockCandle", "hotClock", "reverseSingle", "hotSingle"):
        for p in d[k]["charges"]:
            costs.append((k, p["before"], p["price"], p["bet"], p["left"], p["remaining"],
                          p["paid"], p["next_price"], p["trials"]))
    return [
        "## Paid attempts with a 500-gold opening",
        f"All {n:,} attempts count, including failures to arm a Blast. For each of the {paid:,} target "
        f"jackpots the reward callback ran on the detached roster. It added {verified:,} guaranteed target "
        f"Prisms. Another {others:,} rolled in those same payouts. No ordinary rolls on other spins "
        "are credited here. Compare cases individually since they use different core sets and spin numbers.",
        "**Fixed inputs.** A W40 victory event at 20 seconds with three deaths, zero retained gold, no free "
        "credits and no extra loot supplies 500 for W41. For spin 1, a W40 setup draw cost 200 from "
        "a separate initial 200. For spin 2, W41 pays 100 for the setup spin first. A matching donor "
        "is supplied to the absorption callback immediately before the attempt. The eight cores, prior "
        "visibility of the target for Old Crown and W40 victory are supplied. This test does not earn them.",
        "**Reading the table.** Offset 4 places the target draw at Torn Note's sixth preparation. It carries "
        "an unmeasured setup cost. X2 is an additional payment. Blast, Cube and Follow are counts of "
        "actions taken. The policy uses at most one Cube rotation, a single Nudge and a legal same-reel "
        "Rebound follow-up where equipped. The last three columns give guaranteed target units per 100 "
        "attempts, mean remaining W41 gold and guaranteed units per 1,000 W41 gold spent. They exclude "
        "the earlier W40 draw, incidental rolls and all deployment, acquisition and later-wave costs.",
        table(["Case", "Symbol", "Cores", "Spin", "Offset", "X2", "Blast", "Cube", "Follow",
               "Target hits", "Rate", "Wilson 95%", "Forced / 100", "Gold left", "Forced / 1k"], cases),
        "### Paid contrasts",
        "Differences are second minus first in percentage points. The intervals use independent binomial "
        f"samples with Newcombe score limits adjusted for these {len(contrasts)} comparisons by Bonferroni. "
        "Draws can share internal state within a launch. A target hit measures occurrence, separate from "
        "the number of guaranteed summons or gold left. Machine changes also change the timing.",
        table(["First", "Second", "Difference", "Adjusted interval", "Gold left change"], changes),
        "### Paid spin receipts",
        table(["Case", "Before target", "Base paid", "X2", "Left", "Spins left", "Paid count",
               "Next base", "Trials"], costs),
        "In this fixture, a Blast win after a losing setup removed the Rewind Clock discount. It did "
        "not trigger Gold Tooth's free draw. A winning setup itself did make the next Gold Tooth draw free "
        "while leaving the X2 charge. See `funded_price` and `funded_grant` for split counts and "
        "`python -B -X utf8 query.py funded hotClock --details` for traces.",
    ]


def sessions(lab):
    d = lab("session_rates")
    count = sum(x["trials"] for x in d.values())
    rows = []
    for name, x in sorted(d.items(), key=lambda p: (p[1]["target"] != "W", p[1]["target"],
                                                   p[1]["offset"], p[1]["second"], p[0])):
        t = x["step"]
        rows.append((name, x["target"], " ".join(x["ids"]), 1+int(x["second"]), x["offset"],
                     int(x["bet"]), x["blast_uses"], x["first"], x["torch"], x["nudge"],
                     f"{t['count']:,}/{t['trials']:,}", pct(t["rate"]), span(t), f"{100*x['weighted_step_rate']:.2f}"))
    contrasts = [
        ("reference", "torchCandle", "Replace Joker Seed with Torch"),
        ("reference", "torchReverse", "Replace Seed and Wildcard with Torch and Reverse"),
        ("torchCandle", "torchReverse", "Trade Wildcard for Reverse"),
        ("blastFirst", "blastSecond", "Move the attempt to spin 2"),
        ("blastSecond", "hotSecond", "Trade Black Note for Hot Chili"),
        ("hotBlack", "hotSecond", "Trade Black Note for Wildcard"),
        ("reference", "hotSecond", "Switch machines and attempt spin 2"),
        ("tornOff", "tornCandle", "Align Torn Note, Nudge"),
        ("tornHotOff", "tornHot", "Align Torn Note, Blast"),
        ("tornCandle", "tornHot", "Aligned, Nudge versus Blast"),
        ("tornCandle", "tornReverse", "Trade Candle for Reverse, aligned"),
        ("referenceM", "hotM", "M target, change machine and spin"),
        ("referenceD", "hotD", "D target, change machine and spin"),
    ]
    changes = []
    for a, b, note in contrasts:
        c = compare.contrast(d[a]["step"], d[b]["step"], len(contrasts))
        changes.append((a, b, note, f"{100*c['difference']:+.2f}",
                        f"{c['low']*100:+.2f} to {c['high']*100:+.2f}"))
    return [
        "## What can actually be prepared",
        f"The {count:,} trials below use the installed start, win, settlement and assist callbacks on private "
        "objects. A test starts with the listed cores, a donor of the selected class, an initial board with "
        "all ordinary symbols visible, 200 gold and preloaded free credits. These conditions are supplied "
        "for comparison. No player unlocks, battle results or past runs enter the draw.",
        "**The first spin cannot use a fresh Blast.** The game returns `need_spin` on a carried board. "
        "Spore Shroom prepared on W40 also failed to change W41 weights. In the spin 2 cases, "
        "the opening spin of W41 supplies the grid. This can spend Black Note and Torch before the attempt. "
        "Every attempt stays in the denominator, including those with no legal Blast.",
        "A success requires a target Prism step on the chosen spin, its Torch reroll or a single eligible "
        "edge Nudge. Setup and Blast awards are excluded. The step is identified before reward animation. "
        "The last column multiplies each successful step by its observed reward multiplier per 100 attempts. "
        "It excludes ordinary rarity rolls, roster limits, cost of obtaining a donor and alternative uses of gold.",
        "* Spin 1 follows a W40 draw and a simulated wave transition. Spin 2 follows a W41 draw. "
        "Offset 4 supplies four prior preparations so the target spin is Torn Note's sixth. Maintaining that "
        "cadence and paying for spins carry costs beyond this test.\n"
        "* The example uses both Joker chance cores to fill eight slots. The two rows with suffixes "
        "`M` and `D` for a given family are separate target classes. Ban chooses the first eligible other "
        "symbol in W, A, S, M, H, D order. Nudge can remove one remaining mismatch at the bottom or, "
        "with Reverse, at the top. The policy uses neither an exhaustive sequence of moves nor live input.\n"
        "* Intervals assume independent Bernoulli draws. Wilson limits describe individual samples. "
        "Comparisons use Newcombe intervals with Bonferroni adjustment over the displayed family. "
        "These are exploratory comparisons, conditional on supplied inputs.",
        table(["Case", "Target", "Cores", "Spin", "Offset", "Bet", "Blast", "Direct", "Torch", "Nudge",
               "Steps / attempts", "Rate", "95% interval", "Weighted / 100"], rows),
        "### Changes in percentage points",
        table(["From", "To", "Change", "Difference", "Adjusted interval"], changes),
        "The callbacks restore the original weights when settling the spin. In `paid_steps` a separate "
        "test passes a flagged winning step to the summon callback. WJJ/JJJ/JJJ selects step 6. "
        "This yields one forced Warrior Prism record, or two after X2. An all-Joker result selects no "
        "Prism step. See `spin_session`, `session_core` and `spin_charge` in SQLite.",
        "### Spin budget",
        "With three credits explicitly supplied, the first three spins used those credits. The next three cost 100, 150 and 200 "
        "gold, for 450 total or 400 with the tested 50-gold last-spin discount. X2 adds 200 even on a free "
        "spin. A declined start retained its credit, cash and price. Nutrient Leaf halves the base price "
        "before flat discounts. Rewind Clock reduced the next tested price by 25 after a loss.",
    ]


def acquisition(lab, catalog):
    d = lab("deal_odds")
    windows = []
    for j in range(1,10):
        r = d["windows"][str(j)]
        windows.append((j if j < 9 else "9–14", r["spins"], r["cumulative"] if j < 9 else "varies",
                        *(pct(r["per_thousand"][t]/1000,1) for t in "CURL")))
    core_rows = []
    for k in ("04","07","12","14","15","19","22","27","39"):
        entry = d["cores"]["nudge"][k]
        a, b = entry["1"], entry["8"]
        core_rows.append((k, catalog("cores")[k]["name_en"], pct(a["base"]), pct(a["both"]),
                          pct(b["base"]), pct(b["boosted"])))
    bundles = [(k, x["machine"], pct(x["baseline"][0],5), pct(x["guarantees"][2],5),
                " / ".join(x["best_pairs"]), pct(x["best"],5)) for k,x in sorted(lab("set_odds").items())]
    return [
        "## Getting the cores",
        "The rarity input is the **selection number**. The installed callback passed one plus the number "
        "of prior selections on both early and late waves. The base waits sum to 110 spins through the "
        "eighth selection, or 109 with Early Pick. The isolated countdown reset keeps the selection index. "
        "In the separate decision tests, confirming Skip advances the index once.",
        table(["Choice","Wait","Cumulative","Common","Uncommon","Rare","Legendary"], windows),
        "The weights describe a single card before a Legendary appears. The deal excludes held cores, "
        "earlier offers in the same hand and incompatible machine cores. A Legendary moves subsequent "
        "Legendary weight to Rare. First-pick upgrades draw the first card conditionally from U/R/L for "
        "the first one or two selections. The other two cards retain the ordinary rules.",
        "Each remaining rate-up within the chosen tier gets 30% direct probability. The residual draw "
        "is uniform over **all** remaining candidates in that tier, including the rate-ups. Both the tier "
        "and the candidate set matter. The examples below give the chance of seeing a single core among "
        "the three cards, with an empty Nudge inventory and Merc Contract disabled. Choice 8 with empty "
        "inventory isolates the selection effect. It does not represent a full path.",
        table(["ID","Core","First","First + upgrade and rate-up","Eighth","Eighth + rate-up"],core_rows),
        "The offer checks compare the model with 160,000 sampled hands. The separate eligibility tests "
        "supply their own unlock and discovery responses. With every upgrade gate open and all cores seen, "
        "46 IDs qualify for the pre-run favorite list across both machines. With nothing seen, none "
        "qualified. `query.py offer 15 --base-pool` excludes cores with an unlock node. "
        "Use `offer_sample` and `core_eligibility` to inspect both experiments.",
        "### Acquisition pressure on fixed lists",
        "This deliberately strict model requires one missing core from the named list at each of the "
        "first eight selections. No fillers, skipped windows or replacements are allowed. A redraw "
        "uses one token across the entire sequence. The calculation maximizes completion probability "
        "over offered picks and redraw timing. It assumes independent fresh deals, eligibility for the "
        "named boosts, no Merc Contract, and survival to all eight picks. Every two-core boost pair "
        "from each list was compared. See `bundle_odds` for the complete grid.",
        table(["Case","Machine","No upgrades or redraws","First two guarantees, two redraws",
               "Best in-list rate-ups","With those rate-ups"],bundles),
        "The result quantifies the cost of insisting on exact lists. It does not estimate survival, "
        "a ranking or the chance of completing the same list over a longer run. The reference is a "
        "reconstruction. Substitutions, paid rerolls, later picks and alternative goals change the problem.",
        "### Shop availability and reroll prices",
        "Shop draws allow three Legendary items. If an entire grade is capped, its probability goes to "
        "the first nonempty tier in C, U, R, L order. With every tier capped the offer is empty. "
        "The tests exercise all 16 saturation patterns at 12 wave indices. See `shop_pool` and `shop_offer`.",
        "Starting at a paid price of one essence, two free core rerolls led to charges of 0, 0, 3, 4. "
        "A pending free shop refresh led to 0, 1, 2, 3. A refused draw spent nothing. These probes enter "
        "after price initialization. Query a specific condition with `query.py offer 15,27 --rate-up 15 27 "
        "--guarantees 2` or `query.py shop 01 --wave 41`.",
    ]


def longer_paths(lab):
    rows = []
    for r in sorted(lab("core_paths").values(), key=lambda v:(v["machine"],v["source"] or "",v["scenario"])):
        if r["scenario"] == r["source"]:
            continue
        p = {i["last"]:pct(i["probability"][2],3) for i in r["horizon"]}
        rows.append((r["machine"],r["source"] or "empty",r["scenario"],"+".join(r["rate_up"]),
                     *(p.get(j,"—") for j in (8,9,10,12,14))))
    return [
        "### Later selection windows and full inventories",
        "The next table allows skipping. With eight cores, a non-target can be discarded after seeing "
        "a useful hand. The model keeps targets, takes no new filler and optimizes only list completion. "
        "An empty start uses the first tied boost pair above and two first-card upgrades. A full start "
        "assumes the indicated list is already owned at selection eight and retains that list's boosts. "
        "Each row gets two total redraw tokens from its stated start. Full-start results are conditional.",
        table(["Machine","From","Goal","Boosts","By 8","By 9","By 10","By 12","By 14"], rows),
        "Each column is a separate horizon. Standard countdowns total 110 through choice eight and "
        "260 through choice fourteen. A bonus hand or a different countdown can change the wave at "
        "which that choice occurs. No value is assigned to a retained effect, discard income, survival "
        "or time. See `core_path` or `query.py bundle 04,07,12,15 --windows 12 --rate-up 04 15`.",
    ]


def market(lab, catalog):
    market = lab("item_transactions")
    outcomes = lab("core_actions")
    swaps = [v for v in outcomes if v["config"]["action"] == "replace"]
    kept = sum(x["steps"][0]["offers"] == x["steps"][-2]["offers"] for x in swaps)
    reruns = lab("shop_actions")
    rows = []
    for k in ("01", "31", "11", "23", "44"):
        d = market[k]
        rows.append((catalog("items_stage1")[k]["name_en"], " + ".join(map(str, d["prices"])),
                     d["full"], d["initial_discount"], d["at_half"][-1], d["at_upgraded"][-1]))
    return [
        "### Keeping an offer while making room",
        f"The core hand stayed the same in **{kept}/{len(swaps)}** replacement tests across Nudge and Blast. "
        "At eight, direct selection was refused. Back deferred the hand and kept the choice pending. "
        "Confirming removal of an equipped core made room. Returning to the hand and selecting added one "
        "core and advanced the countdown once. Removal alone gave 0, 1, 2 or 3 Essence for Common, Uncommon, "
        "Rare or Legendary. Skipping advanced the selection count. The test supplies the initial hand "
        "and the inventory detail card. See `core_transaction`, `core_step` and `removal`.",
        f"The {len(reruns):,} shop cases cover {len(market)} items and "
        f"{sum(len(r['steps']) for r in reruns):,} individual steps. At capacity an existing item can still be "
        "upgraded. A fresh discount costs one less Essence and survives a refusal. The same sold card "
        "cannot be used twice. Deleting refunds the floor of the nominal cumulative price times the "
        "refund rate. The discount has no effect on this basis.",
        table(["Example", "Levels", "Total", "With discount", "Refund 50%", "Refund 80%"], rows),
        f"The item capacity was 6, 7 or 8 for the three supplied upgrades. In {len(lab('slot_limits'))} "
        "separate roster cases the slot allowance was 5 through 8. Heavyweight counted twice toward "
        "occupied slots. A body count alone can overstate remaining space. See `roster_capacity` and `item_trade`.",
        f"In {len(lab('admitted_cash'))} entries with one deployed unit, Tactical Interest paid "
        "10 per complete 100 Gold held, capped at the supplied limit (0 or 50). At 250 Gold and 300 in "
        "Chalice of Greed, the maximum upgrade paid 20 first and the bank paid 300 next, for 570. "
        "Coin Sack recorded 20 per remaining spin as a pending balance. See `admission`.",
    ]


def budgets(lab):
    rows = []
    for x in lab("wave_cash"):
        cfg = x["config"]
        if cfg["start"] not in (0, 1500):
            continue
        draws = [v for v in x["attempts"] if v["ok"]]
        rows.append((cfg["start"], cfg["credits"], int(x["x2"]), len(draws),
                     " + ".join(str(r["before"] - r["coins"]) for r in draws),
                     x["attempts"][-1]["coins"]))
    return [
        "## Cash at the next wave",
        f"The {len(lab('wave_income'))} wave-end fixtures separate the 400 gold grant from victory, "
        "time, deaths, loot and upgrade effects. With a 20-second victory and three ally deaths, no loot, "
        "no upgrades and no carried gold, the new balance was **500 gold**. Six spin slots reopened. "
        "The previous free credit count survived the reset. This callback alone gave no new free credits.",
        table(["Carry", "Credits", "X2 first", "Spins", "Charges", "Gold left"], rows),
        "These sequences call the installed start logic through the first refusal. Six ordinary paid spins "
        "cost 1,350. With X2 on spin 1, 500 gold buys two spins. With no X2 it buys three. "
        "Do not use the count of unfilled slots as a forecast of affordable spins.",
        f"In {len(lab('wave_donors'))} transfer sequences, the first ordinary donor after the boundary "
        "armed Bloodline Seal. A Joker donor left it available for the next ordinary class. A prior-wave "
        "transfer did not carry its three symbols into the next preparation. Nutrient Leaf still halved "
        "the base price on a Joker transfer. It left the extra 200 for X2 intact.",
        "All 24 tests through the installed battle admission handler preserved the new Leaf discount. "
        "A pending paid-spin failure was settled at entry. After a W40 paid loss, W41 cost 50 or 25 "
        "with Rewind Clock. In 48 controls that skipped admission or stayed in one wave, six skipped "
        "entry cases instead charged 100 or 75. All kept the three fixed cells. Use `admitted=1` in "
        "`leaf_charge` for the tested transition.",
        "Quest C19 used a winning spin with at most 200 gold **after** charges. See `wave_payment`, "
        "`next_spin`, `donor_order` and `low_balance_quest` in SQLite.",
    ]


def payouts(lab):
    all_rows = lab("delivery_totals")
    rows = []
    for label in ("W9", "W@1", "JJJJJJJJJ", "WWWWWWAWW", "07 20 22/WJWWWWWWW",
                  "07 20 22 30/WJWWWWWWW", "prior50"):
        for n in (1, 2):
            x = all_rows[f"board/{label}/{n}/draw"]
            rows.append((x["grid"], " ".join(x["ids"]), x["prior"], n, x["base"], x["extra"],
                         x["members"], x["essence"], x["step"] or "–", x["forced"]))
    return [
        "## Delivery to the roster",
        f"The reward update ran on {len(all_rows):,} recorded phases. The direct tests use 91 prescribed "
        "boards or loadouts, each with and without X2. Another 216 one-cell misses each have a first "
        "payment and one follow-up. The incoming Nudge or Witch's Torch symbol remains random.",
        table(["Grid", "Cores", "Prior", "Multiplier", "Base", "Extra", "Added", "Essence", "Prism step",
               "Guaranteed"], rows),
        "All-Joker lines pay Special. An all-Joker board can earn the jackpot and receive the special "
        "flag on its last line while delivering zero guaranteed Prisms. The other examples distinguish "
        "a forced grant from an ordinary high roll by tracking the instruction on the paying line and "
        "the metadata of each new unit. The marker on a roster member alone is ambiguous.",
        "X2 doubles each base line, including the guaranteed step. Additional Wildcard, Resonant Anvil "
        "and Four-Leaf Clover summons kept their own counts. On these bottom-edge misses, Torch paid "
        "new lines only. A downward Nudge paid winning lines 1–5 and the moved column. These examples "
        "measure additions to the roster. They do not settle which units can deploy in the next battle. "
        "See `payout`, `payout_line`, `payout_extra` and `payout_member` in SQLite.",
    ]


def choices(lab):
    graph = lab("awakening_odds")
    methods, references = lab("callback_links"), lab("identifier_index")
    tagged = sum(bool(r["references"]) for r in methods.values())
    forms = {v["owner"]: v for v in lab("forms").values() if v.get("owner")}
    offenders = {k: v for k, v in references.items() if v.get("no_lookups")}
    changed = {k: sum(bool(x) for x in v["changes"].values()) for k, v in references.items()
               if v.get("changes") and any(v["changes"].values())}
    extra = [
        f"In the post-admission probe alone, {sum(changed.values()):,} pairs across {len(changed)} candidates showed a difference "
        "from its control. These are isolated stage-one responses to specific stimuli. The control clears "
        "the selection after setup. Some outcomes use random draws or changing positions. A difference "
        "alone does not establish the chance of a trigger or a benefit to the entire team.",
        "Close Shot applied its 16% bonus through 45 units of ground distance. The long-range bonus of 5% "
        "started at 100. Display positions differ from the ground points used by the damage query. "
        "Use `awakening_metric` for the actual inputs and differences. The `sent` and `shields` fields "
        "are outgoing requests at the dispatch point, before downstream processing.",
    ] if changed else []
    rows = []
    for size, dist in sorted(graph["by_size"].items(), key=lambda v: int(v[0])):
        owners = [x for x, r in graph["owners"].items() if r["size"] == int(size)]
        prisms = [forms[x]["name_en"] for x in owners if forms[x]["grade"] == "prism"]
        rows.append((size, len(owners), pct(dist["1"]["at_least"][0]), pct(dist["2"]["at_least"][1]),
                     pct(dist["3"]["at_least"][1]), pct(dist["3"]["at_least"][2]), ", ".join(prisms) or "—"))
    return [
        "## Awakening hands and paths",
        f"The offer and selection callbacks accepted **{graph['ordered_triples']:,} ordered paths** or "
        f"{graph['distinct_sets']:,} owner-specific sets across {len(graph['owners'])} owners. "
        "A path means at least one sequence of hands allows all three selections. It does not establish "
        "the damage or trigger order of that combination.",
        "For the measured three offers, the first shows three unseen abilities. The next two each show "
        "two unseen abilities and one previously offered but unselected ability. An open offer remained "
        "unchanged on a second request. The selected abilities all reached the current stage.",
        "The probabilities assume independent uniform bounded draws, equal priority within a named set, "
        "accepting one wanted choice whenever possible and no external reroll. A column such as **2 of 3** "
        "means at least two of three specified abilities in the final selection. These are exact model "
        "probabilities rounded for display. The collector enumerates every bounded draw tuple for a "
        "representative history per pool size and stage.",
        table(["Pool", "Owners", "1 of 1", "2 of 2", "2 of 3", "3 of 3", "Prism owners"], rows),
        "Use `awakening_path`, `awakening_sets` and `awakening_targets` in SQLite. "
        "The `awakening_hands` file preserves the actual frequencies of three-card sets.",
        "### Mapping an identifier to a test",
        f"Of {len(methods):,} indexed Lua methods, {tagged:,} contain at least one known ID or "
        "runtime name. See `method_reference` for direct matches. Shared labels can refer to several "
        "entities. Local helper functions and computed IDs may be absent.",
        "In the original screens, range tests and post-admission probes, no owner lookup was observed in "
        f"{sum(len(v['no_lookups']) for v in offenders.values())} pairs across {len(offenders)} candidates. "
        "A lookup counts a query about a selected effect. It gives no direct evidence that the effect "
        "changed a stat, prevented damage or led to a win. See `awakening_lookups` and `awakening_range`.",
        *extra,
    ]


def responses(lab):
    records = lab("awakening_deltas")
    owners = {v["owner"]: v["name_en"] for v in lab("forms").values() if v.get("owner")}
    total = sum(v["pairs"] for v in records.values())
    changed = sum(v["changed"] for v in records.values())
    other = sum(bool(r["changes"].keys()-{"prepared"}) for v in records.values() for r in v["owners"].values())
    rows = []
    preferred = {
        "A01": "ground_100", "A02": "ground_45", "A07": "aimRange", "A20": "hits",
        "A21": "fall", "A23": "strikes", "D01": "series2", "D06": "sum500", "D14": "squared45",
        "H14": "wings6", "H16": "targets", "H18": "charge", "H21": "flurry", "H23": "healing",
        "J08": "redirectPower", "J15": "originalShield", "M33": "copies", "M34": "beganOnFirstUpdate",
        "M35": "refilledBy123", "S16": "block3", "W04": "hitAt40", "W11": "guardAt40",
        "W13": "protection", "W19": "shared",
    }

    def fmt(x):
        if x is None:
            return "absent"
        if type(x) is float:
            return f"{x:.6g}"
        return str(x)

    for code, rec in sorted(records.items()):
        owner = next((k for k, r in sorted(rec["owners"].items()) if r["changed"]), None)
        metrics = rec["owners"][owner]["changes"] if owner else {}
        channels = ["delivery", "native", "diagonal", "contact", "probe", "prepared"]
        fields = [preferred.get(code), "firstRequest", "firstDamage", "projectile", "shieldEnd", "markDamage",
                  "eventSpell", "summonHit", "relayHP", "basic_100", "releaseHit", "firstBurst"]
        flat = [(s, f, metrics[s][f]) for s in channels if s in metrics for f in sorted(metrics[s])]
        s, metric, obs = min(flat, key=lambda t: (fields.index(t[1]) if t[1] in fields else len(fields),
                                                  channels.index(t[0])), default=("—", "—", {}))
        rows.append((code, rec["name"], f"{rec['changed']}/{rec['pairs']}",
                     f"{owner} · {owners[owner]}" if owner else "—", s, metric,
                     fmt(obs.get("control")), fmt(obs.get("selected")), rec["first"]))
    casts = lab("arrow_conditions")
    rain = []
    for name, x in sorted(casts.items(), key=lambda p: tuple(p[1][k] for k in ("near", "immune", "spacing", "released"))):
        a, b = x["control"], x["selected"]
        rain.append((name, a["connection"], b["connection"], a["damage"], b["damage"], x["difference"]))
    return [
        "## First awakening by candidate",
        f"Across {len(records)} candidates, **{changed}/{total}** owner and choice pairs changed at least "
        f"one field. {other} pairs had a difference outside skill configuration. The last column gives "
        "the level 1 game description. Each row highlights one measured contrast for one owner. "
        "An effect can raise one value and lower another. Use `query.py response A07/A20 --details` "
        "or the `awakening_change` table for all changes and each arm of a pair.",
        "The probe removes the choice after setup. For the other comparisons, the control clears it on "
        "a bound actor before skill preparation or its first tracked lookup. Prepared fields come from "
        "the skill configuration. Contact fields come from controlled conditions, including constructed "
        "skill states and outgoing requests. Native and diagonal record attacks under two placements. "
        "Delivery tests follow 22 skills through targeting, timing or execution using supplied readiness, "
        "vacant slots or stored damage where stated. These tests do not estimate trigger rates or win rates.",
        "### Focused Barrage (A07 / A20)",
        "The scene key gives nearby enemies, knockback immunity, spacing and movement. The shooter has "
        "100 ATK. Enemy actions are held until the projectile starts updating. Fixed tests reapply positions "
        "and HP on every tick. Released tests allow nearby enemies to move after launch. Each + is a "
        "registered strike and each - is a miss. The table totals damage callbacks on one cast per arm. "
        "Use `query.py rain 3/false/6/released --details` for the initial and final targets, aim ticks and landing ticks.",
        table(["Scene", "Control hits", "A20 hits", "Control", "A20", "Difference"], rain),
        "### Representative contrasts",
        table(["ID", "Name", "Pairs", "Example owner", "Test", "Metric", "Control", "Selected",
               "Level 1 description"], rows),
    ]


def returns(lab):
    observed = lab("aura_rules")
    owners = {x.get("owner"): x["name_en"] for x in lab("forms").values()}
    rows = []
    for key, tests in sorted(observed["revival"].items()):
        own = tests["revival"]["0"][0]
        ally = tests["bare"]["1"][0]
        soul = tests["both"]["1"][0]
        rows.append((key, owners[key], own["delay"], own["hp"], own["attack"], ally["delay"], ally["hp"],
                     soul["hp"], soul["attack"]))
    maj = observed["pairs"]["majesty"]["100"]["3/5"]
    ruin = observed["pairs"]["ruin"]["100"]["3/5"]["credited"]
    return [
        "## Team effects and revival order",
        f"With two different owners of Majesty at levels 3 and 5, the W100 enemy had {maj['cap']:,} max HP "
        f"and {maj['attack']} ATK. Level 5 alone gave the same result. Ruin at the same levels produced "
        f"separate pulses of {ruin[0]} and {ruin[1]}. The two effects require different stacking rules.",
        "When the strongest Majesty holder fell, the surviving holder's level took effect and the enemy's "
        "current HP fraction was preserved. Revival restored the stronger aura. Undying Soul restored Ruin "
        "damage but did not reapply Majesty in this test. The two owners were Phantom and Grail Knight, "
        "tested in both orders. See `aura_pair` and `aura_falls.json`.",
        "Each delay counts 1/60-second updates between a fall and the first positive HP observation. "
        "Columns compare a level-5 Revival imprint alone, one additional Seraph alone, and level-5 "
        "Undying Soul with Revival and a Seraph. These are fresh rank-3 units in a W100 test. The enemy "
        "is moved away between hits. The readings do not predict survival in a full wave.",
        table(["Owner", "Form", "Revival ticks", "HP", "ATK", "Seraph ticks", "HP", "Both imprints HP", "ATK"], rows),
        "With both imprints, Undying Soul took precedence in either insertion order tested. With Revival "
        "alone, an additional Seraph could still bring the same unit back on a later fall. Adding a second "
        "Seraph did not extend that chain on one repeated victim. With different victims, additional "
        "Seraphs allowed additional returns. See `revival_chain` and `seraph_teams.json`.",
    ]


def openers(lab, catalog):
    trials = lab("trial_rates")["setup_trials"]
    configs = lab("setup_trials")
    by_id = catalog("cores")
    used = sorted({k for x in trials.values() for k in x["ids"]})
    s = lab("slot_distribution")
    rows = []
    for name, x in trials.items():
        cfg = configs[name]["config"]
        t = x["overall"]
        a = t["total"]
        rows.append((name, x["target"], x["machine"], " ".join(x["ids"]), x["selected_spin"],
                     cfg["offset"], "early" if x["release_before_reroll"] else "late",
                     x["first_bet"], pct(x["blast_started"]["rate"]) if cfg["spore"] else "—",
                     t["direct"]["count"], t["reroll"]["count"], t["assisted"]["count"],
                     f"{a['count']:,}/{a['trials']:,}", pct(a["rate"]), span(a)))
    contrasts = [
        ("reference", "nudge", "Torch and Reverse Axis for Seed and Wildcard"),
        ("reference", "retained", "Switch to Blast with Torch and Spore"),
        ("nudge", "nudgeReleased", "Release before Torch, Nudge"),
        ("retained", "retainedReleased", "Release before Torch, Blast"),
        ("retained", "second", "Spend the first spin of W41 on setup"),
        ("retained", "single", "Use Joker Seed in place of X2"),
        ("retained", "hotW", "Use Hot Chili in place of Wildcard"),
        ("retainedM", "hotM", "Same swap, M target"),
        ("retainedD", "hotD", "Same swap, D target"),
        ("retainedReleased", "hotReleasedW", "Same swap, W with early release"),
        ("retained", "retainedAligned", "Use Torn Note in place of Wildcard and align it"),
    ]
    changes = []
    for a, b, note in contrasts:
        x, y = (trials[k]["overall"]["total"] for k in (a, b))
        c = compare.contrast(x, y, len(contrasts))
        changes.append((a, b, note, f"{100*c['difference']:+.2f}",
                        f"{c['low']*100:+.2f} to {c['high']*100:+.2f}"))
    first = trials["reference"]["overall"]["total"]
    blast = trials["retained"]["overall"]["total"]
    released = trials["retainedReleased"]["overall"]["total"]
    strata = []
    for name in ("retained", "retainedReleased", "retainedM", "retainedD", "hotW", "hotM", "hotD",
                 "freeHotW", "single", "retainedAligned"):
        x = trials[name]
        def within(branch):
            v = x[branch]
            if v is None:
                return "—"
            r = v["total"]
            return f"{pct(r['rate'])} ({r['count']:,}/{r['trials']:,})"
        strata.append((name, pct(x["prior_target_pair"]["rate"]), pct(x["row_blasts"]["rate"]),
                       within("when_blast_started"), within("when_no_blast"), pct(x["overall"]["total"]["rate"])))
    return [
        "## Component experiments with explicit handoffs",
        "These experiments isolate component behavior. In particular, they can request Blast on a "
        "retained board before a first spin. Treat that case as a hypothetical upper-level input to the "
        "slot module. Use the settlement callback table above to evaluate action availability.",
        f"The reconstructed Nudge example produced a target Prism step on **{pct(first['rate'])}** of attempts. "
        f"With Blast, Witch's Torch and Spore Shroom the W target reached **{pct(blast['rate'])}** "
        f"when spin modifiers remained through the reroll, and **{pct(released['rate'])}** "
        "when they ended before it. The comparison changes multiple rules at once. "
        "The original example is a hypothesis reconstructed from a description.",
        "A success means the fresh payout sequence on the selected spin, Torch reroll or Nudge contained "
        "a Prism step assigned to the target. A trial contributes at most one success. "
        "Actual units summoned by the main reward handler, gold efficiency and survival remain separate endpoints.",
        f"The complete bare board calculation represents {s['represented_boards']:,} boards. With independent "
        f"base symbols, zero Joker chance and no correction, P(any line) is {pct(s['any_win'], 5)} and "
        f"P(jackpot) is {pct(s['jackpot'], 8)}. These probabilities do not describe the prepared spins below.",
        "### Preconditions and measurement",
        "* Every trial gets a fresh synthetic machine, all eight listed cores, the matching absorption donor, "
        "Old Crown on the target, and enough gold for an armed X2. The field begins with a fixed grid. "
        "One real draw supplies the retained board. No trial is discarded for a poor setup.\n"
        "* Ordinarily, the third spin of W40 supplies the board for the first spin of W41. W40 Torch is treated "
        "as spent. For spin 2 the first spin of W41 supplies the board and may consume Torch. The number in "
        "Offset counts additional spin preparations before either draw. Offset 4 puts the target on spin 6.\n"
        "* Blast is attempted before the target spin when the retained board permits it. Hot Chili can use a "
        "row with a single target when its leftmost ordinary symbol is the target and another ordinary symbol exists. "
        "With no Blast the same attempt continues. Setup and Blast awards do not count toward success.\n"
        "* Ban selects the first visible legal alternative in W, A, S, M, H, D order. Seal is then supplied "
        "with the target donor. Torch and a single eligible edge Nudge are attempted by the scripted policy. "
        "Early and late label the two explicit modifier cleanup orders.\n"
        "* Bet is the extra X2 cost in gold. This fixture marks the spin as free. Direct, Torch and Nudge are "
        "disjoint counts. Intervals are marginal 95% Wilson intervals under independent Bernoulli sampling. "
        "They omit uncertainty about the handoff, resources, and live board availability.",
        table(["Case", "Target", "Machine", "Core IDs", "Spin", "Offset", "Release", "Bet", "Blast used",
               "Direct", "Torch", "Nudge", "Successes", "Rate", "95% interval"], rows),
        "### Sensitivity to the retained board",
        "Having a usable board changes the population. Use the all-attempt column to compare policies. "
        "The other two rates show how much of a result depends on setting up Spore.",
        table(["Case", "Target pair", "Row Blast", "With Blast", "Without Blast", "All attempts"], strata),
        "### Selected differences in percentage points",
        f"Each difference is the second case minus the first. Newcombe score intervals use a Bonferroni adjustment "
        f"over these {len(contrasts)} contrasts for an approximate 95% family confidence level. The comparisons are "
        "exploratory and were chosen during development. A difference can reflect several changes.",
        table(["From", "To", "Change", "Difference", "Adjusted interval"], changes),
        "### IDs used in these tests",
        table(["ID", "Name", "Machine", "Effect from the installed catalog"],
              [(k, by_id[k]["name_en"], by_id[k].get("machine") or "either", by_id[k]["description_en"]) for k in used]),
        "Sources include `Lab/87_setup_trials.lua`, `setup_trials.json` and `trial_rates.json`. "
        "The SQLite tables `setup` and `setup_core` contain these samples. "
        "The separate `opening_model` table uses independent draws, a fixed A ban where available, "
        "and an approximate Nudge term. It cannot establish the best complete build."
    ]


def characters(lab, catalog):
    forms = lab("forms")
    pr = lab("prism_five")
    actors = {v["owner"]: v for v in forms.values() if v.get("owner")}
    labels = catalog("imprints")
    skills = catalog("skills")
    grades = ["normal", "advanced", "rare", "legendary", "prism", "special"]
    ranks = catalog("constants")["evolution"]["rankThresholds"]
    grade_rows, prism_rows, sources = [], [], []
    for rarity in grades:
        xs = [x for x in forms.values() if x["grade"] == rarity]
        capacities = sorted({v["maxImprintSlots"] for v in xs})
        grade_rows.append((rarity, len(xs), "/".join(map(str, capacities)), ranks[rarity]["2"], ranks[rarity]["3"]))
    for owner, result in pr.items():
        unit = actors[owner]
        actor = result["actor"]
        prism_rows.append((owner, unit["name_en"], unit["faction"], unit["maxhp"], f"{unit['dmg']:g}",
                           f"{unit['atkPeriod']:.3f}", skills[unit["primary"]]["name_en"],
                           labels[unit["signature"]]["name_en"], actor["absorbLV"], actor["maxhp"],
                           f"{actor['dmg']:.2f}", len(catalog("awakening_owners")[owner]["candidates"])))
    paths = lab("imprint_paths")
    for k, imprint in sorted(labels.items(), key=lambda p: p[1]["name_en"]):
        source = paths.get(k, {})
        effects = imprint["effects_en"]
        sources.append((k, imprint["name_en"], source.get("sym", "—"), source.get("grade", "—"),
                        effects.get("1", "—"), effects.get("5", "—")))
    five = ", ".join(labels[x["id"]]["name_en"] for x in pr["W09"]["actor"]["imprints"])
    return [
        "## Units and absorption",
        "The form table includes each base unit and both promotion paths. The 148 stat keys are a different "
        "index from the 155 forms. Search by form code, for example `W/prism/3.1.1`, or by owner alias "
        "such as `W09`. An awakening candidate can share an owner ID string.",
        table(["Grade", "Forms", "Slots", "Rank 2 level", "Rank 3 level"], grade_rows),
        "### Prism recipients",
        f"Each promotion branch was tested separately. The five imprints were {five}. Each reached level 5 "
        "from five copies of its ordinary base donor. The 25 donors take the recipient from absorption level "
        "1 to 26. The recipient already had rank 3 in this test. A natural Prism needs level 28 for rank 3 "
        "and level 30 for the first awakening. These are independent requirements.",
        table(["Owner", "Form", "Faction", "Base HP", "Base ATK", "Period (s)", "Skill", "As a donor",
               "Final level", "Final HP", "Final ATK", "Awakening pool"], prism_rows),
        "### Donor map and imprint endpoints",
        "A dash in both source columns means there was no direct match in the signature and transfer tests. "
        "Other routes may exist. Level text comes from the installed game. Full level 1–5 stats are in "
        "`imprint_level`. The signature describes what a donor transfers, not an already filled recipient slot.",
        table(["Key", "Imprint", "Symbol", "Grade", "Level 1", "Level 5"], sources),
        "A full recipient can still increase matching imprints. Protect useful donors before bulk absorption. "
        "In the mixed-grade ordering tests, the lowest priority grade was consumed first even when another "
        "unit was selected. Use `mass_order.json` and `mass_sequence.json` to inspect ties and conversion.",
    ]


def toxins(lab):
    cases = lab("poison_rules")
    rows = []
    for w in (1, 100, 150, 200, 250, 300, 500):
        case = cases[f"{w}/5/0/0"]
        rows.append((w, f"{case['cap']:,}", f"{case['scale']:.7g}", f"{case['first_amount']:,}",
                     f"{100*case['first_amount']/case['cap']:.8g}%"))
    samples = lab("poison_pulses")["100/5/1/37"]
    example = next((x for x in samples if x.get("second", {}).get("owner") == 2), None)
    amounts = " → ".join(f"{v['amount']:,}" for v in example["pulses"]) if example else "no replacement observed"
    total = sum(x["trials"] for x in cases.values())
    used = sum(x["observed_pulses"] for x in cases.values())
    changed = sum(x["replaced"] for x in cases.values())
    return [
        "## Poison timing and replacement",
        f"The {len(cases)} controlled groups contain {total:,} attempts, {changed} observed replacements "
        f"and {used:,} timed damage pulses. W1 uses a Goblin with 100,000 test HP. Later targets are "
        "gatekeepers. Two Warriors are moved into contact separately and given high HP. The experiment "
        "continues sampling to observe a replacement, so the replacement fraction cannot estimate proc odds.",
        "One target held a single stack. A successful new application changed the source, remaining duration "
        "and HP fraction, including when the new level was lower. The time already accumulated toward the next "
        "pulse survived the change. A failed contact left the existing status running. For W100 with level 5 "
        f"followed by level 1 and a minimum 37-tick delay, a recorded sequence was **{amounts}**.",
        "The measured pulse was `floor(cap × (0.010 + 0.002 × level) × 1.036^(-max(wave-150,0)) + 0.5)`. "
        "This uses the target's current maximum HP. Host mitigation and changes to the HP cap require "
        "separate checks. The wave factor can make the damage fraction tiny against a late boss.",
        table(["Wave", "Target max HP", "Scale", "Lv5 pulse", "Share of HP"], rows),
        "Use `poison_case`, `poison_trial` and `poison_pulse` for replicated applications, contacts and HP changes. "
        "Run `python query.py poison 100/5/1/37 --details` for all attempts in the example.",
    ]


def battlefield(lab):
    rates = lab("formation_rates")
    costs, pairs = lab("formation_costs"), lab("formation_pairs")
    total = sum(s["wins"]["trials"] for s in rates.values())
    outcomes = sum((Counter(s["outcomes"]) for s in rates.values()), Counter())
    paired = []
    for key, v in sorted(pairs.items(), key=lambda kv: kv[1]["wave"]):
        matched = v["equal_spawns"]
        wins = []
        for name in v["order"]:
            p = rates[name+"/"+key]["wins"]
            wins.append(f"{p['count']}/{p['trials']}")
        paired.append((v["wave"], *wins, matched["n"] if matched else 0,
                       f"{matched['poison']:+.2f}" if matched else "—",
                       f"{matched['majesty']:+.2f}" if matched else "—",
                       f"{matched['interaction']:+.2f}" if matched else "—"))
    rows = []
    for k, c in sorted(costs.items(), key=lambda kv: (kv[1]["size"], kv[0])):
        grade = c["grades"]
        rows.append((k, " ".join(c["owners"]), c["layout"], len(c["gear"]), c["essence"],
                     c["donor_count"], grade.get("legendary", 0), grade.get("prism", 0)))
    main = []
    for k, case in sorted(rates.items(), key=lambda kv: (kv[1]["wave"], kv[1]["level"], kv[1]["team"])):
        p = case["wins"]
        main.append((case["wave"], case["level"], case["team"], f"{p['count']}/{p['trials']}",
                     span(p), case["leaked"], case["overtime"], f"{case['duration']:.2f}",
                     f"{case['deaths']:.2f}", f"{case['final_hp']:.2f}", case["peak"]))
    return [
        "## Single-wave formation tests",
        f"**{len(costs)} teams, {len(rates)} conditions and {total:,} battles.** "
        f"Victories {outcomes['victory']:,}, base losses {outcomes['base_lost']:,}, other defeats "
        f"{outcomes['defeat']:,}, time limits {outcomes['limit']:,}. An exhausted base is counted even "
        "if the wave-end callback never fired. Results are conditional on a supplied team, gear and level. "
        "The Stage 1 layout, seed, actors and ability choices are recorded for every battle.",
        "### Paired changes on the same trio",
        "W09, A09 and M09 at absorption level 100 each hold Ruin, Lifesteal and Revival. The base team adds "
        "Brace and Overdrive. Majesty replaces Brace. Poison replaces Overdrive. Joint makes both changes. "
        "All four arms use the same seed list and no gear. Win counts include every attempt. The last "
        "three columns use only seeds with equal observed enemy types, timing, hosts, elites and base "
        "attributes across all four arms. Effective HP and damage can change with the treatment.",
        table(["Wave", "Base", "Majesty", "Poison", "Joint", "Matched", "Joint − M", "Joint − P", "Interaction"],
              paired),
        "The last column is joint − poison − majesty + base on the matched win indicators. Equal seeds "
        "alone cannot guarantee identical spawn streams. Filtering by the realized stream can select for "
        "survival. Small differences on these seeds need replication.",
        "### Inputs and acquisition costs",
        "Each actor starts at rank 3 with a supplied level, three accepted deterministic awakening picks "
        "and five level-5 signatures. The test uses bulk absorption to set the level and copies observed "
        "imprint records. Donor counts price five ordinary transfers per imprint. They exclude actor recruitment, "
        "extra levels, special rewards and rerolls. Listed gear is at its purchase cap. Its Essence is the "
        "sum of nominal prices. These costs show why a strong isolated outcome can be expensive to assemble.",
        table(["Team", "Owners", "Layout", "Items", "Essence", "Donors", "Legendary donors", "Prism donors"], rows),
        "### All conditions",
        "Intervals are descriptive Wilson intervals for the listed seeds. Leaks and overtime count battles. "
        "Seconds are the median recorded game time. Deaths average the original actors' event counters. "
        "Repeated deaths are possible. Peak includes summons after the initial deployment. "
        "The independent battle callback total, when present, is in `field_trial.all_deaths`.",
        table(["Wave", "Lv", "Team", "Wins", "95% span", "Leaks", "Over 60s", "Seconds", "Deaths", "Base HP", "Peak"], main),
        "Inspect `formation_donor`, `formation_imprint`, `formation_gear`, `field_case`, `field_trial`, "
        "`field_actor`, `field_enemy` and `field_pair`. Run `python query.py formation joint/100/100 --details` "
        "for the observed actors, enemy history and four-arm comparison.",
    ]


def encounters(lab):
    waves = {w["wave"]: w for w in lab("waves")}
    milestones = []
    for n in (1, 5, 10, 30, 40, 41, 50, 61, 91, 100, 130, 131, 150, 200, 250, 300, 500, 1000):
        w = waves[n]
        milestones.append((n, w["source"], w["depth"], "yes" if w["door"] else "—",
                           "yes" if w["gatekeeper"] else "—", w["eliteCount"], w["bossStep"],
                           f"{w['enemyHp']:.6g}", f"{w['enemyAttack']:.6g}", f"{w['poison']:.6g}"))
    bosses = []
    for name, group in sorted(lab("boss_combat").items(), key=lambda p: p[1]["none"]["wave"]):
        if not name.startswith("wave"):
            continue
        x, y = group["none"]["start"], group["majesty"]["start"]
        bosses.append((name, x["kind"], x["_baseMaxHP"], x["maxhp"], y["maxhp"],
                       x["_baseDmg"], x["dmg"], y["dmg"]))
    tests = lab("awakening_observations")
    pairs = [v for g in tests.values() for v in g["choices"].values()]
    reads = sum(any(t["queries"] for t in cases.values()) for cases in pairs)
    values = sum(any(t["value_queries"] for t in cases.values()) for cases in pairs)
    fights = sum(len(group["boundary"]) for group in tests.values()) + sum(map(len, pairs))
    imprints = sum(len(group) for owner in lab("imprint_observations").values() for group in owner.values())
    return [
        "## Stage 1 Endless checkpoints",
        "These are controlled wave inputs. The preview lineup, the spawned wave and the single-boss trial "
        "are separate observations. Do not infer a live score from the table.",
        table(["Wave", "Source", "Depth", "Door", "Keeper", "Elites", "Boss step", "HP factor",
               "ATK factor", "Poison scale"], milestones),
        "### Majesty test against wave bosses",
        "Each row compares separate detached battle starts for a control and the Majesty treatment. "
        "Elite combinations and the residual HP after combat are in `boss_screen`.",
        table(["Case", "Enemy in control", "Base HP", "Control max HP", "Majesty max HP", "Base ATK",
               "Control ATK", "Majesty ATK"], bosses),
        "### Limits of the combat samples",
        f"Across {fights:,} awakening trials, {reads} of {len(pairs)} owner and first-choice pairs produced "
        f"a direct lookup of the first choice in at least one tested scenario. {values} included a value "
        "or parameter lookup. A lookup can be a prerequisite check. Missing calls may indicate an untested "
        "event or a different path. Level 29 boundary tests are at a different level from the level 30 "
        "single-choice tests. Triple-choice trials at level 100 also include two other effects.",
        f"The {imprints:,} imprint screens record damage, skill damage, net enemy HP loss, maximum HP "
        "reduction, healing, shield absorption, kills, team size and time. A short fight may end on a wipe. "
        "Equipment and trait controls are separate 720-tick tests. RNG and targeting can diverge, so a "
        "single measured difference cannot determine the best combination.",
    ]


def render(lib):
    lib.verify()
    def lab(name):
        return lib.load("lab", name)
    def catalog(name):
        return lib.load("catalog", name)
    counts = Counter(v["kind"] for v in lib.index.values())
    meta = lib.meta
    audit = lab("audit")
    return headings([
        "# AutoBound · Stage 1 Endless field guide",
        f"Slotbound {meta['version']} · Steam build {meta['steam_build']} · LÖVE {meta['love']} · "
        f"{meta['luajit']}. This guide describes local synthetic fixtures, with no player history or public run.",
        f"**{audit['checks']:,} comparisons across {len(audit['totals'])} groups, {audit['failed']} failed.** "
        "These counts measure consistency with the tested cases. They do not prove full coverage of the game.",
        f"Catalog `{meta['catalog']}` · Lab `{lib.folder.name}`. "
        "Each file can be recovered from the matching raw streams and pinned source versions.",
        *(progression(lab) if "research_profiles" in meta["files"] else []),
        *(trait_odds(lab) if "trait_chances" in meta["files"] else []),
        *(stone_market(lab) if "stone_summary" in meta["files"] else []),
        *(acquisition(lab,catalog) if "set_odds" in meta["files"] else []),
        *(longer_paths(lab) if "core_paths" in meta["files"] else []),
        *(market(lab,catalog) if "item_transactions" in meta["files"] else []),
        *(funded(lab) if "funded_rates" in meta["files"] else []),
        *(sessions(lab) if "session_rates" in meta["files"] else []),
        *(budgets(lab) if "wave_income" in meta["files"] else []),
        *(payouts(lab) if "delivery_totals" in meta["files"] else []),
        *characters(lab, catalog),
        *(choices(lab) if "awakening_odds" in meta["files"] else []),
        *(responses(lab) if "awakening_deltas" in meta["files"] else []),
        *(returns(lab) if "aura_rules" in meta["files"] else []),
        *(toxins(lab) if "poison_rules" in meta["files"] else []),
        *(battlefield(lab) if "formation_rates" in meta["files"] else []),
        *encounters(lab), *openers(lab, catalog),
        "## Lookup index",
        table(["Category", "Entities"], sorted(counts.items())),
        "Run `python -B -X utf8 query.py form W09` in the repository. Add `--details` to expand the linked "
        "evidence. Use `query.py session hotSecond` for a sample breakdown or `query.py core 15` for "
        "Bloodline Seal. SQL readers can start with `SELECT * FROM prism ORDER BY owner`.",
    ])


def publish(folder, target):
    result = render(query.Library(folder)).encode("utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        with target.open("xb") as f:
            f.write(result)
    elif result != target.read_bytes():
        raise FileExistsError(f"Choose a new path to preserve {target}")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    folder = args.snapshot or query.newest()
    target = args.out or folder.parent/("guide-"+folder.name.removeprefix("mechanics-")+".md")
    print(publish(folder, target))
