"""Render the English quick reference from one accepted local pair of snapshots."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from autobound.catalog import compare, query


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
        "Use `python -m autobound query traits W10/22,32` for the two traits together. Use `--no-room` to "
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
        "context. Use `python -m autobound query panel 41/S --held S04` to count matching hands. See `card_cycle` for the "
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
    if "tornSeed" in d:
        contrasts += [("reference","freshClover"), ("reference","goldOnly"), ("reference","tornSeedOff"),
                      ("tornSeedOff","tornSeed"), ("tornWildOff","tornWild"), ("tornSeed","tornWild"),
                      ("tornCandle","tornWild"), ("tornGoldNote","tornGold"), ("tornSeed","tornGold"),
                      ("tornClover","tornWild"), ("tornClover","tornGold")]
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
        "an unmeasured setup cost. Offset 3 primes Golden Lever, and offset 28 primes both counters. "
        "Each offset precedes the one setup spin. X2 is an additional payment. Blast, Cube and Follow are counts of "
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
        "`python -B -X utf8 -m autobound query funded hotClock --details` for traces.",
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
        "qualified. `python -m autobound query offer 15 --base-pool` excludes cores with an unlock node. "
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
        "after price initialization. Query a specific condition with `python -m autobound query offer 15,27 --rate-up 15 27 "
        "--guarantees 2` or `python -m autobound query shop 01 --wave 41`.",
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
        "or time. See `core_path` or `python -m autobound query bundle 04,07,12,15 --windows 12 --rate-up 04 15`.",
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
        "An effect can raise one value and lower another. Use `python -m autobound query response A07/A20 --details` "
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
        "Use `python -m autobound query rain 3/false/6/released --details` for the initial and final targets, aim ticks and landing ticks.",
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
        "Run `python -m autobound query poison 100/5/1/37 --details` for all attempts in the example.",
    ]


def scarce_inputs(lab):
    from autobound.mechanics.combat import trios
    rates = lab("trio_rates")
    def record(label,wave):
        r = rates[f"{label}/{wave}/100"]["wins"]
        return f'{r["count"]}/{r["trials"]}'
    yield "### Five Majesty transfers across three recipients"
    yield ("W09, A09 and M09 receive Poison, Lifesteal, Block and Relentless at level 5. Each digit is "
           "the level of Majesty assigned in that order. A zero leaves the slot empty. All actors are "
           "rank 3 at LV100 with no items. The rows totaling five use the same number of scarce donors. "
           "For each wave a new fight starts. A win on one row does not fund the next one.")
    yield table(["Split", "Prism donors", "W65", "W80", "W100", "W150"],
                [(f"`{code}`",sum(map(int,code)),*(record("share"+code,w) for w in (65,80,100,150)))
                 for code in trios.SHARES])
    yield "### Trading signature rarity against equipment costs"
    yield ("The separate gear screen gives each actor five fully leveled imprints. All six plans cost "
           "75 direct donors. For plain, major, revive and anchor, only the Warrior varies. "
           "Majesty replaces Brace and Revival replaces Lifesteal. The other slots stay fixed. "
           "Support also changes the Archer and Mage. Numbers below are W150 wins per six starts. "
           "The equipment columns list item IDs. Defense and offense each cost 60 Essence.")
    rows = []
    for name in trios.FRONT:
        r = rates[name+"-none/150/100"]
        rows.append((name,r["prism"],r["legendary"],r["rare"],*(record(name+"-"+g,150) for g in trios.GEAR)))
    yield table(["Plan","Prism","Leg.","Rare","Bare","02","06","14","44","02 + 06","Defense","Offense"], rows)
    yield ("See `trio_test` for exact inputs and `trio_pair` for opposite results under the same seed "
           "label. `trio_interaction` stores the four-way difference in wins. Check equal enemy streams "
           "before attributing an individual outcome. Small panels describe these cases only.")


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
        "`field_actor`, `field_enemy` and `field_pair`. Run `python -m autobound query formation joint/100/100 --details` "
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


def grade_panel(lab):
    from autobound.mechanics.roster import rarity
    plans = lab("grade_inputs")
    rates = lab("grade_rates")
    pairs = lab("grade_pairs")
    frames = sorted({(plans[r["plan"]]["level"], r["wave"]) for r in rates.values()})
    rows, deltas = [], []
    counts = Counter()
    for arm in rarity.TREATMENTS:
        keys = [k for k, r in rates.items() if plans[r["plan"]]["arm"] == arm]
        if not keys:
            continue
        trials = [t for k in keys for t in pairs[k]["trials"]]
        wins = []
        for level, w in frames:
            cells = [rates[k] for k in keys if rates[k]["wave"] == w and plans[rates[k]["plan"]]["level"] == level]
            wins.append(f'{sum(x["wins"] for x in cells)}/{sum(x["resolved"] for x in cells)}')
        sample = plans[rates[keys[0]]["plan"]]
        grades = sample["donor_grades"]
        costs = sorted(set(plans[rates[k]["plan"]]["bodies"] for k in keys))
        rows.append((arm, "/".join(map(str, costs)), grades.get("legendary", 0), grades.get("prism", 0), *wins))
        counts["trials"] += len(trials)
        counts["unfinished"] += sum(not t["observed"] for t in trials)
        if arm == "prism":
            continue
        def tally(records):
            return [sum(v["delta"] == delta for v in records) for delta in (1, 0, -1)]
        matched = [v for v in trials if v["same_spawns"]]
        deltas.append((arm, len(trials), *tally(trials), len(matched), *tally(matched)))
    return [
        "## Legendary, Prism and the fifth imprint",
        f"{counts['trials']:,} isolated fights across both rank-three endpoints of each ordinary symbol. "
        "The test grants the destination class, fixes placement at (351, 176), supplies no gear or random traits, "
        "then resolves each absorption through the native drop handler. The first offered awakening is taken at "
        "each eligible stage. Compare the same class and wave when attributing changes to an imprint.",
        "Poison, Lifesteal, Block and Relentless are level 5. The legend and prism rows leave the loadout "
        "there. Each other row changes the fifth slot on Prism. The suffix 1 denotes a level-1 copy. "
        "All other fifth slots are level 5. Each cell is victories over resolved fights across the twelve branches. "
        f"The update limit left {counts['unfinished']} fights unresolved.",
        table(["Setup", "Donors 31/100", "Legendary", "Prism", *[f"LV{lv} W{w}" for lv, w in frames]], rows),
        "The two grade columns count those donor grades in each training recipe, excluding the receiving class. "
        "Each of the first 20 donors gives +1. The next five transfers give +2. A fifth-slot donor is first "
        "given a Normal Archer to match the gain from converting a capped Normal imprint. The LV100 recipe "
        "adds 33 capped Normal transfers and one Advanced transfer. A five-copy Majesty thus costs five "
        "Warrior Prisms plus five extra Normal Archers in this experiment.",
        "### Paired change from four-slot Prism",
        table(["Setup", "Pairs", "Better", "Same", "Worse", "Same spawns", "Better", "Same", "Worse"], deltas),
        "Better and worse mean a change in binary victory at the same branch index, level, wave and seed. "
        "The last three counts restrict this to matching observed enemy streams. A fight ending early can truncate "
        "its stream, so this subset can select for similar durations. Legendary changes class and possible "
        "awakening choices. Counts across waves illustrate the test design and do not estimate full-run odds. "
        "Use `python -m autobound query rarity W1/majesty/31/40 --details` to inspect the transfers, picks, spawns and final actor.",
    ]


def cohort_results(lab):
    entries = lab("road_panels")
    sample = lab("road_samples")
    pairs = lab("road_training")
    panel = []
    for name, groups in sorted(entries.items()):
        cells = []
        for code in ("original", "fresh"):
            if code not in groups:
                cells.extend(["—"]*4)
                continue
            t = groups[code]
            cells.extend([t["n"], t["still_active"]["40"]["count"],
                          t["first_event"]["new_prism"]["count"], t["first_event"]["developed"]["count"]])
        panel.append((name,*cells))
    delta = []
    for name in sorted({k.split("/")[0] for k in pairs}):
        trials = [r for k, r in pairs.items() if k.startswith(name+"/")]
        aligned = [r for r in trials if r["matched"]]
        delta.append((name, trials[0]["baseline"].split("/")[0], len(trials), sum(r["both"] for r in trials),
                      len(aligned), sum(r["peak"]>r["peak_base"] for r in aligned),
                      sum(r["peak"]<r["peak_base"] for r in aligned),
                      sum(r["survived"]>r["survived_base"] for r in aligned),
                      sum(r["survived"]<r["survived_base"] for r in aligned)))
    labels = {group: sorted({s["seed"] for s in sample.values() if s["panel"] == group})
              for group in ("original", "fresh")}
    return [
        "### Results on the two sets of starting conditions",
        "Original labels were used during development. The second set was selected before reviewing results "
        "for those labels in this experiment. Each capture repeats both panels. Counts refer to sequences "
        "starting from W1. Each block shows starts, survival through W40, any Prism receipt and a full deployment.",
        f"Original labels {', '.join(map(str,labels['original']))}. Fresh labels {', '.join(map(str,labels['fresh']))}.",
        table(["Policy", "Original", "W40", "Prism", "5 × Lv5", "Fresh", "W40", "Prism", "5 × Lv5"], panel),
        "### Training choices after a Prism arrives",
        "Grow favors Brace, Volley, Pierce, Relentless and Transfer in order. Rotate also chooses the next "
        "symbol by a remaining slot, visible donors and the previous grid. Frequency uses offers already "
        "seen by the team's Prisms, giving an increment priority over conversion and minimizing displaced "
        "levels. Training variants keep feeding a Prism past Lv31. W and A use the indicated initial target.",
        table(["Variant", "Base", "N", "Both got one", "Matched", "Higher", "Lower", "Longer", "Shorter"], delta),
        "A match requires identical recorded waves before the first receipt, allowing an explicit target label, "
        "and the same actor and intake sequence through that receipt. For slot receipts it also checks the "
        "incoming draw and earlier draw records. This cannot certify equal hidden state. The last four columns "
        "use only matches and compare the peak retained levels of one deployed Prism and waves survived. "
        "Ties contribute to neither direction. See journey_training and road_training.json.",
    ]


def assignments(lab):
    from autobound.mechanics.roster import allocation
    cases = lab("prism_allocation")
    stats = []
    for kind in ("unit", "group"):
        selected = [e for k,e in cases.items() if k.split("/")[2] == kind]
        for method in allocation.METHODS:
            terms = [r["outcomes"][method] for r in selected]
            stats.append((kind, method, len(terms), sum(e["start"] is not None for e in selected),
                          sum(e["bodies"] for e in selected), sum(t["converted"] for t in terms),
                          sum(t["bonus"] for t in terms), sum(t["displaced"] for t in terms),
                          sum(t["final"] for t in terms), sum(t["completed"] is not None for t in terms)))
    labels = sorted(cases, key=lambda k: (-(cases[k]["limit"]-cases[k]["outcomes"]["recorded"]["final"]),k))
    examples = []
    for k in labels[:8]:
        r = cases[k]
        examples.append((k, len(r["actors"]), r["bodies"], r["end"] or "—",
                         *(r["outcomes"][m]["final"] for m in allocation.METHODS)))
    return [
        "### What can change with the same sequence of donations?",
        "Freeze the actual donor order through the last deployment. A group pools transfers to any of its "
        "members until their last common battle. Only recorded follows the observed choices. Each replay "
        "leaves the rest of the timeline fixed, including later donors. These are conditional comparisons.",
        table(["Scope", "Method", "N", "Deployed", "Transfers", "Converted", "LV bonus", "Displaced",
               "Retained", "Completed"], stats),
        "Keep never replaces. Normal prioritizes the five signatures used by Grow. Frequency counts each "
        "observed offer through the current one. Hindsight assigns the best available five slots per recipient "
        "using later knowledge. Conversion gives absorb levels. Displaced counts prior imprint levels lost. "
        "Completed means all recipients have five level-5 imprints together on at least one recorded field. "
        "The same bodies can occur in both scopes. Do not add their totals.",
        table(["Example", "Bodies", "Donors", "Through", "Recorded", "Keep", "Normal", "Frequency", "Hindsight"],
              examples) if examples else "No recruited Prism in this sample.",
        "The examples show the largest differences in retained levels on the final common field. Inspect the "
        "exact assignment with `python -m autobound query allocation EXAMPLE --details`. A better slot total can sacrifice "
        "conversion LV, an important effect or survival. Replaying donations alone cannot predict that cost.",
    ]


def material_effects(lab):
    maps = lab("field_map")
    layout = maps["variants"]["field"]
    r, b = layout["rect"], layout["bounds"]
    forms = lab("gear_forms")
    towers = sum(bool(v["tower"]["default"]["start"]["mounted"]) for v in forms.values())
    skills = {v["bloom"][1]["skill"] for v in forms.values() if v["bloom"][1]["ratio"]}
    effects = lab("bloom_hits")
    measures = []
    for skill in sorted({t["skill"] for t in effects.values()}):
        rows = [v for v in effects.values() if v["skill"] == skill and v["lv"]]
        hits = [r for r in rows if r["meter"]]
        measures.append((skill, len(rows), len(hits), sum(x["layout"]=="close" for x in hits),
                         sum(x["layout"]=="far" for x in hits), sum(len(x["meter"]) for x in rows),
                         sum(h["to"]-h["from"] for x in hits for h in x["meter"])))
    support = lab("support")
    cast = []
    for skill in sorted({t["skill"] for t in support.values()}):
        xs = [t for t in support.values() if t["skill"]==skill]
        cast.append((skill, len(xs), sum(len(r["launch"]) for r in xs), sum(len(r["delivery"]) for r in xs),
                     sum(len(r["heals"]) for r in xs), round(sum(r["healed"] for r in xs), 2)))
    manuals = lab("manuals")
    trained = manuals["A/prism/3.1.1/444444/fwd/2632"]["actor"]
    return [
        "## Field, equipment and support",
        "### Placement and first contact",
        f"The game computed a {r['w']} × {r['h']} rectangle starting at ({r['x']}, {r['y']}). "
        f"Roster centers are clamped to x {b[0]}–{b[1]}, y {b[2]}–{b[3]}. The connected sequences, "
        "formation and grade battles use this field. See field_layout for the scale controls. Many single-effect "
        "tests use 1,000 × 400 as a controlled space. Compare entry ticks only within the indicated setup.",
        "### Training and placement effects",
        f"Across {len(manuals):,} manual assignments, Versatile enabled the six class categories together. "
        f"On Seraph with Versatile and Heavyweight, all six at the gear tier gave {trained['hp']}/{trained['maxhp']} "
        f"HP, {trained['dmg']:.4f} attack and a {trained['atkPeriod']:.6f} s period. These assignments are "
        "controlled inputs. See `python -m autobound query training A09/444444/2632 --details` for the trace.",
        f"Wooden Watchtower admitted {towers} of {len(forms)} forms when placed on the structure. "
        f"Branching Bloom returned a positive ratio for {len(skills)} primary skills. The following "
        "experiments use 160 updates with two or seven available enemies in each layout. "
        "Rows count item credit events separately from the skill's own damage.",
        table(["Skill", "Equipped", "With credit", "Close", "Far", "Events", "Item credit"], measures),
        f"Guardian Golem used the three highest values separately for HP and attack across {len(lab('golem_stats'))} "
        "rosters and phases. Healing and shield tests follow missing HP, actual healing, overflow and the "
        f"recipient of a broken shield in {len(lab('shield_chain'))} cases. See golem and shield_step.",
        "### Support timing",
        table(["Skill", "Cases", "Launches", "Deliveries", "Heal events", "HP restored"], cast),
        "A courier can start without reducing its target's cooldown in the window. The delivered examples use "
        "held recipient clocks. Healing pulses choose new targets. The other support experiment crosses lost "
        f"summon slots and caster stats in {len(lab('legion'))} cases. Up to two missing allies returned per "
        "release. See support_cast, support_event and undead_reinforcement for exact tick and target IDs.",
    ]


def direct_payouts(lab):
    from autobound.mechanics.slots import jackpot
    by_case = lab("jackpot_model")
    average = lab("jackpot_cycle")
    leaders = lab("jackpot_frontier")
    plans = jackpot.examples()
    shortlist = []
    sensitivity = []
    for name,key in plans.items():
        r = average[key]
        sensitivity.append((name, " ".join(r["ids"]),
                            *(pct(by_case[key+"/"+p]["direct"], 3) for p in jackpot.PHASES),
                            f'{r["mean_prisms"]*100:.3f}', f'{r["mean_levels"]*100:.3f}',
                            "yes" if key in leaders["cycle"] else ""))
        for phase in ("fresh","both"):
            v = by_case[key+"/"+phase]
            p = v["paid"]
            shortlist.append((name,phase,pct(v["direct"],3),f'{p["bodies"]:.2f}',f'{p["prism"]:.3f}',
                              pct(p["any_extra_prism"],3),f'{p["one"]:.2f}',f'{p["joint"]:.2f}'))
    return [
        "## Which cores help before the first assist?",
        f"The comparison holds X2 and Bloodline Seal and varies six of twelve other cores. "
        f"{len(average):,} lists × four counter positions produced {len(by_case):,} preparation controls. "
        "The game provided the draw weights, forced cells and visible outcome of each preparation. "
        "The probability model enumerates the possible Joker layouts and carries the rarity counters "
        "through the grants. It keeps every Prism, including incidental ones.",
        jackpot.CONDITIONS,
        "Warrior is the target and Archer the ban. Fresh, Note, Gold and Both represent 0, 5, 4 and 29 "
        "earlier preparations. The last three columns weight offsets 0–29 equally, a sensitivity check "
        "without any claim that real runs visit these offsets equally. A frontier entry survives comparison "
        "on direct hit rate, Prisms, joint levels and the rate of obtaining at least three Prisms. "
        "Nudge and Torch can change this ordering in the paid comparison.",
        table(["List","Core IDs","Fresh","Note","Gold","Both","Prisms / 100","Levels / 100","Frontier"], sensitivity),
        "### Donors from a single direct jackpot",
        "The direct percentage uses all prepared spins. All remaining columns condition on the target jackpot. "
        "The last two show how many additional imprint levels could be retained by one or both recipients, "
        "using only those same non-Prism donors. At most five copies per receiver count for a signature. "
        "With one target and Joker the non-Prism pool contains at most five signatures. A second copy of a "
        "Prism does not duplicate the donor pool. These are ceilings before any need to keep teammates.",
        table(["List","Prior","Direct","Bodies","Prisms","At least 3","One / 25","Shared / 50"], shortlist),
        "See direct_jackpot, jackpot_cycle and jackpot_grant. "
        "Use `python -m autobound query jackpot tornGold/both --details` for one list and `python -m autobound query jackpot` for the full frontier.",
    ]


def settled_effects(lab):
    from autobound.mechanics.slots import settlement
    code = "WJWWWWWWW"
    values = []
    for cell in (None,1,5):
        r = settlement.forecast(code, cell)
        values.append((cell or "None", r["guaranteed"], f'{r["mean"]:.5f}', pct(r["beyond_guaranteed"], 4)))
    hammer = lab("hammer_summary")
    reserved = []
    for label in ("early", "aligned", "late"):
        row = hammer["assisted/"+label]
        reserved.append((label, "/".join(map(str, settlement.SPLIT[label])),
                         *(row[k] for k in ("trials","fixed","visible","aligned","coincident","equal"))))
    return [
        "## Golden Lever and Hammer of Fate",
        f"The {len(lab('golden_grants'))} settlement cases distinguish the guaranteed line, incidental "
        "rolls, Joker's Grin and upgrades from the actual golden cell after any relocation. "
        f"The comparison below conditions on `{code}`, two copies, full research, fresh counters and Grin.",
        table(["Gold cell", "Guaranteed", "Expected Prisms", "P(more than two)"], values),
        "These predictions start after the board is known. A Joker can move the golden cell. "
        "An all-Joker board has no ordinary grade to upgrade. "
        "See `python -m autobound query golden WJWWWWWWW/5/2/0/0/1 --details`, golden_draw and golden_unit.",
        "### Manual stops at fixed 1/60 s updates",
        table(["Timing", "Ticks", "Draws", "Reserved", "Visible", "Same position", "Same symbol",
               "Same grid"], reserved),
        "A reserved strip index can move to another cell. A coincidental symbol at the intended cell need "
        "not come from the reserved index. Even preserving all reserved indices can change the other cells. "
        "These tick numbers refer only to the supplied test clock and starting phase.",
    ]


def connected(lab):
    samples = lab("road_samples")
    configs = lab("road_config")
    rates = lab("road_rates")
    pairs = lab("road_pairs")
    normal = {name: g for name, g in rates.items() if g["fixture"]=="from_start"}
    trials = [s for s in samples.values() if s["fixture"]=="from_start"]
    seeds = sorted({s["seed"] for s in trials})
    horizons = {g["horizon"] for g in normal.values()}
    if len(horizons) != 1:
        raise ValueError("Incompatible horizons")
    horizon = next(iter(horizons))
    times = [w for w in (10,30,40,50,70) if w < horizon]+[horizon]
    survival, acquisition, target, matched = [], [], [], []
    for name, g in sorted(normal.items()):
        t, n = g["totals"], g["n"]
        survive = g["still_active"]
        e = g["first_event"]
        opt = configs[name]["opts"]
        survival.append((name, n, f'{g["survived_mean"]:.2f}', f'{g["survived_median"]:.1f}',
                         *(survive[str(w)]["count"] for w in times),
                         g["full_set"]["count"], e["new_prism"]["count"], e["developed"]["count"]))
        acquisition.append((name, t["spins"], t["paid_gold"], t["doubled"], t["redeemed"], t["target_fixed"],
                            t["jackpots"], t["guaranteed"], t["guaranteed_pairs"], t["new_prism"],
                            t["stone_prism"], t["absorbed_prism"], t["multi"]))
        target.append((name, g["machine"], opt["target"], " ".join(opt["targets"]), t["hires"],
                       t["shop_cost"], t["stones"], t["hands"], t["redraw_cost"], t["swaps"], t["deferred"]))
        if name in pairs:
            p = pairs[name]
            matched.append((name, p["longer"], p["equal"], p["shorter"], f'{p["mean_delta"]:+.2f}'))
    total = lambda k: sum(s[k] for s in trials)
    return [
        "## Continuous Stage 1 sequences",
        f"These experiments track {len(trials)} sequences from W1 using {len(normal)} policy variants, "
        f"{total('waves'):,} observed waves and {total('spins'):,} accepted ordinary draws. "
        f"The seed labels were {', '.join(map(str, seeds))}. A separate granted team and an empty team "
        "exercise specific boundaries. Neither contributes to the tables below.",
        "Full synthetic research, Stage 1, map 44, 550 Gold, 2 Essence, 7 base HP, 6 draws per wave and the "
        "initial Merc Contract. Core offers, missing components, charges, recruitment, imprints, promotions, "
        "quests, shop inventory, combat, outcomes and door decisions carry forward. No starting Prism, "
        "preassembled set or preselected donor is provided on these paths.",
        "### Survival through the observation window",
        table(["Policy", "N", "Mean waves", "Median", *(f"W{w}" for w in times),
               "All 8", "Any Prism", "5 × Lv5"], survival),
        "W columns count sequences still alive after that wave. A nonterminal loss contributes to survival. "
        f"A terminal defeat is excluded from waves survived. A survivor after W{horizon} is right-censored there. "
        "All 8 counts a simultaneous target set at a recorded wave boundary. The final two columns count "
        "sequences receiving any Prism or deploying a Prism with all five imprints at level 5.",
        "### Acquisition and expenditure",
        table(["Policy", "Draws", "Gold", "X2", "Redeemed", "Fixed 3", "Jackpots", "Forced", "Pairs",
               "Prisms", "Stones", "Absorbed", "Multi"], acquisition),
        "Each cell is a total over sequences of different observed lengths. Gold includes the X2 charge on "
        "regular slot attempts. Redeemed counts reserved donors absorbed on the next wave. Fixed 3 counts "
        "draws with at least three forced target symbols. Other absorptions can also trigger Bloodline. "
        "Forced counts guaranteed Prism bodies. Pairs counts draws with at least two such bodies across "
        "their settlements. Multi includes incidental rolls. Prisms includes separate stone grants, "
        "which are also shown in Stones. Absorbed counts Prisms used as donors.",
        f"Across all W1 starts there were {total('jackpots')} jackpots, {total('guaranteed')} guaranteed "
        f"Prism grants, {total('new_prism')} Prism grants in total and {total('guaranteed_pairs')} "
        "ordinary draws with a pair of guaranteed Prisms. Longer sequences can generate more opportunities.",
        "### Policy inputs and realized choices",
        table(["Policy", "Machine", "Target", "Desired cores in order", "Hires", "Shop Essence", "Stones used",
               "Hands", "Redraw Essence", "Swaps", "Delayed"], target),
        "Each priority list is a preference. The first two are boosted. A redraw can use the two free tokens "
        "and a budget of 3 Essence per hand. Keep four occupied slots for combat by default. Redirect gains "
        "from a developed receiver once it reaches Lv31 when another receiver is eligible. Use the first "
        "class branch, favor selected promotion traits and take the first awakening card. Follow the shop "
        "list and take a core door before gold. The setup is fully specified in road_config.json and the "
        "selection rules in Lab/98_series.lua and Lab/98_journey.lua.",
        "The reference list reconstructs one recollection. The mixed baseline combines Torch, Bloodline and "
        "Nudge. Focus removes the Lv31 split. Spread also keeps up to eight occupied slots. The three target "
        "variants change the requested symbol. The no-prefixed variants remove one decision. Value favors "
        "extra bodies. DeferLever delays a planned absorption and bet when the next win is armed and a "
        "held donor would meet Bloodline. A delay can leave too little gold for a second draw.",
        "### Differences from mixed on the nominal seed panel",
        table(["Policy", "Longer", "Equal", "Shorter", "Mean waves Δ"], matched),
        "These are descriptive small-panel comparisons. Differences in draw counts, choices, AI movement "
        "and Lua iteration order can change later observations. Even the same seed can give another result "
        "on the next launch. Use both captures, inspect the controls and check the underlying policy "
        f"before drawing a conclusion. No extrapolation beyond W{horizon} is supported.",
        "The deliberately granted control starts at W39 with three Lv100 Prisms, seven extra cores and a "
        "supplied eighth selection. It exercises replacement and the W40 door. Each receiver takes 25 "
        "signature donors and a final level-216 donor. The empty control tests defeat. Inspect the complete "
        "timeline with `python -m autobound query journey mixed/137` or one observed wave with "
        "`python -m autobound query journey control/611/40 --details`.",
    ]


def target_windows(lab):
    rows = []
    counts = lab("target_counts")
    for name, c in sorted(counts.items()):
        rows.append((name, c["waves"], c["accepted"], c["seal"], c["carried_and_seal"], c["ready"], c["bet"],
                     c["note"], c["bet_set"], c["pairs"], c["all_pairs"]))
    return [
        "### Saving a donor for the next target draw",
        "Follow one planned position per wave from W1. The default is the first spin. Blast setup policies "
        "target spin two. DeferLever can also postpone to spin two. Missed and refused positions remain "
        "in Waves. Each of the first six counts requires the previous condition.",
        table(["Policy", "Waves", "Started", "Seal", "Used reserve", "Fixed 3", "X2", "With J", "With all 8",
               "Pairs", "All pairs"], rows),
        "Seal means Bloodline was held before that spin. Used reserve means the actor marked on the "
        "previous wave was actually consumed. Fixed 3 requires three matching placements for the requested "
        "symbol. X2 requires payment on top of those conditions. With J and With all 8 are separate "
        "subsets of X2 with a guaranteed Joker or the full desired list. Pairs counts those X2 setups "
        "that delivered at least two guaranteed target Prisms, including follow-ups. All pairs removes "
        "the setup requirements but still uses the designated position and target symbol.",
        "A core awarded after settlement cannot contribute to the preceding draw. A reserved donor may "
        "exist without the Seal and another absorption can provide fixed positions. The counts above "
        "describe this one route through the recorded waves. They do not estimate independent probabilities. "
        "See journey_window for every position and journey_opportunity for the totals.",
    ]


def attribution(lab):
    rows = []
    summary = lab("target_counts")
    for name, t in sorted(summary.items()):
        rows.append((name, t["fixed"], t["delivered"], t["attributed"], t["other_source"],
                     t["attributed_bet"], t["attributed_pairs"]))
    yield "### Which transfer produced the fixed cells?"
    yield table(["Policy", "Fixed 3", "Seal spent", "Reserved donor", "Other", "Reserved X2", "Two or more"],
                rows)
    yield ("Seal spent follows a pending request to a successful spin with three matching placements. "
           "Reserved donor requires the exact actor carried over from the preceding wave, an observed "
           "transition on that transfer and an unbroken pending request. Other includes all remaining "
           "deliveries, including any whose origin cannot be traced. Two or more counts paid X2 positions "
           "from that donor which delivered at least two guaranteed target Prisms. See `journey_seal`.")


def prism_groups(lab):
    rows = [(f"{k}/{label}", g) for k, groups in lab("prism_groups").items() for label, g in groups.items()]
    common = sorted(rows, key=lambda item: (-item[1]["peak_deployed"], item[0]))
    paired = sum(g["guaranteed"] >= 2 for _,g in rows)
    can_fund = sum(g["first_possible"] is not None for _,g in rows)
    deployed = sum(g["first_complete"] is not None for _,g in rows)
    return [
        "### Multiple Prisms from the same spin",
        f"Of {len(rows)} draws delivering at least two Prisms, {paired} carried at least two explicit "
        f"guarantees. On {can_fund} draws the group had enough compatible donors by a shared deployment. "
        f"On {deployed} draws every member actually reached the field together with all five imprints "
        "at 5. One draw can include a follow-up or an assisted result.",
        "Each donor counts once for the entire group. Exclude all members from the donor pool and stop "
        "at the first retirement. Split each signature into slots worth up to five levels. Keep at most "
        "one slot per member per signature and take the best five slots per member across the group. "
        "The resulting limit assumes unrestricted distribution. It cannot guarantee later survival.",
        table(["Policy/seed/wave/draw", "Actors", "Guaranteed", "Shared battles", "Budget", "Peak field",
               "Required", "First complete"],
              [(k, ",".join(map(str,g["actors"])), g["guaranteed"], len(g["fields"]), g["shared_bound"],
                g["peak_deployed"], 25*g["size"], g["first_complete"] or "—") for k,g in common[:12]])
        if rows else "No matching spin in this panel.",
        "The budget can include recruits from the final wave before a retirement. The peak counts "
        "deployed levels only while everyone was present. See `python -m autobound query groups --details`, "
        "prism_group and prism_payout for the complete list, reward phases and recipient IDs.",
    ]


def recruited_prisms(lab):
    """The independent observational unit below is a body, not a separate roll or run."""
    all_rows = [(f"{key}/{uid}", actor) for key, group in lab("prism_growth").items()
                for uid, actor in group.items()]
    counts = Counter(actor["outcome"] for _, actor in all_rows)
    order = sorted(all_rows, key=lambda pair: (-pair[1]["peak"], pair[1]["wave"], pair[0]))
    cases = []
    for key, r in order[:12]:
        cases.append((key, r["symbol"], r["wave"], r["retired"] or "—", r["transfers"], r["supply_bound"],
                      r["fed_bound"], r["peak"], r["displaced"], r["last"]["total"], r["first_field"] or "—"))
    return [
        "### Can a recruited Prism reach five level-5 imprints?",
        f"Follow each of the {len(all_rows)} received bodies from its arrival until use as a donor or the "
        "end of observation. The free team in the W39 control is excluded. The following categories are "
        "mutually exclusive and multiple bodies in one sequence may depend on the same resources.",
        table(["Limiting observation", "Bodies"], [
            ("Fewer than five signatures available five times each", counts["insufficient_supply"]),
            ("Sufficient in the roster stream, insufficient among actual transfers", counts["insufficient_transfers"]),
            ("Sufficient direct transfers, earlier levels converted or replaced", counts["unused_or_replaced"]),
            ("Completed only between battles", counts["completed_between_battles"]),
            ("Deployed with all five at level 5", counts["deployed"])]),
        "Count copies by signature, cap each count at five and sum the largest five. Supply starts with "
        "other roster members on arrival and adds each subsequent recruit once while the recipient is "
        "present. Fed uses only actual donors to that recipient. Both are optimistic upper bounds on "
        "this particular stream. Sacrificing another actor can change subsequent battles and recruitment. "
        "Held imprints on a donor increase absorption level and do not grant extra signature steps.",
        "The highest observed totals are shown below. Peak includes the frames between transfers. "
        "Lost counts imprint levels erased by replacement. Ready is the first wave deploying all five at 5.",
        table(["Policy/seed/actor", "Type", "Join", "Used", "Transfers", "Supply", "Fed", "Peak", "Lost",
               "End", "Ready"], cases) if cases else "No Prism was received in this panel.",
        "Run `python -m autobound query growth` to list every recipient and add `policy/seed/actor --details` for its "
        "signature counts, inventory changes and field history. SQL tables prism_growth, prism_material "
        "and prism_deployment carry the same keys.",
    ]


def handoff(lab):
    rates = lab("lever_rates")
    rows = []
    for key, t in sorted(rates.items()):
        s = t["wins"]
        rows.append((key, t["n"], t["admitted"], t["initial_wins"], s["count"] if s else "—",
                     t["erased"], t["retained"], t["received"]))
    carry = []
    for k, r in sorted(lab("carry").items()):
        forced = [v for v in r["line"]["members"] if v.get("forcedStep")]
        carry.append((k, r["line"]["code"], len(r["units"]), len(forced), forced[0]["forcedStep"], r["team"],
                     r["battleSlots"], r["nextBlink"], "".join(r["mods"].get("forced", [])) or "—"))
    return [
        "## Carrying a donor across a wave",
        "These controls grant X2 and Bloodline Seal. A fixed W1 jackpot costs 100 Gold plus 200 for X2. "
        "After settlement, the roster can exceed the eight-slot limit and still enter combat. The warning "
        "blocks a new spin until enough slots are free. Heavyweight occupies an extra slot.",
        table(["Case", "Grid", "Bodies", "Forced Prism", "Step", "Actors", "Slots", "W2 warning", "W2 forced"], carry),
        "The recipient acquires the donor's own signature. Previous imprints add absorption levels. Each "
        "adds its level plus 0 for Normal, 1 for Advanced, 2 for Rare or Special, 3 for Legendary, or 4 for "
        "Prism. This value is separate from conversion of the newly offered signature. The 155 natural "
        "chains, 108 artificial rarity assignments and 20 mixed inventories are indexed in inherit_test.",
        "### Damage recovery and fixed symbols",
        table(["Action", "Attempts", "Accepted", "Generated wins", "Final wins", "Erased", "Flag left", "Bodies"], rows),
        "W41 full-research cases assign the pending Comeback Lever flag directly. Ordinary is the control "
        "without that flag. The generator creates a winner before Bloodline overwrites three positions. "
        "A Joker from Black Note can preserve a line. An unfunded refusal keeps the pending flag. "
        "The W1, W5 and base-research boundary controls remain separate. Inspect a lost win with "
        "`python -m autobound query lever bloodline --details`. To count layouts for one grid try `python -m autobound query lever HWSMMSSAS/W`.",
        "In repeated fixed-grid reveals five or more lines granted 2 Essence and the jackpot settlement "
        "granted another 2. Echo Mirror granted 1 on the first eligible blank with four matching ordinary "
        "symbols. See reveal_credit for the separate credits.",
        "Acquiring Echo Mirror after a qualifying paid blank can still trigger 1 Essence on the next "
        "accepted spin or admission to battle. A refused spin left the credit for admission. A prior "
        "free blank, Nudge or Blast did not do this in the matched cases. Inspect echo_test for the "
        "timing and journey_board and journey_stage for actual draw phases.",
    ]


def equipment_controls(lab):
    samples = lab("equipment_observations")
    repeated = [case for arms in samples["repeats"].values() for case in arms.values()]
    rows = []
    for key, seed in (("repeatSeed", 993), ("otherSeed", 997)):
        counts = Counter(metric for row in repeated for metric in row[key])
        rows.append([seed, len(repeated), sum(bool(t[key]) for t in repeated),
                     *(counts[k] for k in ("damage", "skill", "healing", "hp", "net_loss", "effects"))])
    tested, silent = [], []
    for kind in ("item", "trait"):
        cases = [(name, scene) for name, levels in samples[kind].items() for group in levels
                 if not group.get("unavailable") for scene in group.values()]
        changed = [(name, x) for name, x in cases if x["delta"]]
        tested.append((kind, len({k for k,_ in cases}), len(cases), len(changed),
                       sum(bool(x["draw_difference"]) for _, x in cases),
                       sum(bool(x["repeat_changes"]) for _, x in cases)))
        if kind == "item":
            silent = sorted({k for k,_ in cases} - {k for k,x in cases if x["requests"]})
    return [
        "## Equipment and trait controls",
        "Each comparison uses a fresh combat scene. The baseline is unmodified and starts with public seed 993. "
        "The first table counts how many baseline scenes changed between the original and each repetition. "
        "Columns overlap. Any includes timing, other meters and the set of observed effect names.",
        table(["Seed", "Scenes", "Any", "Damage", "Skill", "Healing", "End HP", "Enemy HP loss", "Effects"], rows),
        table(["Treatment", "IDs", "Trials", "Any numeric change", "RNG count changed", "Baseline varied"], tested),
        "Numeric changes are relative to the matched unmodified scene. Baseline varied counts trials whose "
        "control itself changed when repeated on seed 993. An altered random draw count can move later events. "
        "An unchanged draw count does not imply matching targets or timing. These screens include assigned "
        "gear levels and traits with acquisition tested separately.",
        "No item level query was recorded in the generic scenes for " + (", ".join(silent) or "no IDs") + ". "
        "An item may use a different lookup or need a separate trigger. Use equipment_observations.json "
        "for per-trial deltas, repeat changes and the random draw counts.",
    ]


def skill_coverage(lab, catalog):
    records = lab("skill_observations")
    defs = catalog("skills")
    tests = [(key, t) for key, case in records.items() for t in case["encounters"]]
    rows = []
    for kind in ("active", "passive"):
        single = [t for key, t in tests if defs[key]["activationType"] == kind and t["mode"] == "single"]
        rows.append([kind, len(single)] + [sum(bool(t[k]) for t in single)
                                          for k in ("entered", "cooldown_drops", "skill", "heal")])
    conditions = sum("conditional" in row for row in records.values())
    weak = [key for key, t in tests if t["mode"] == "single"
            and not any(t[k] for k in ("entered", "cooldown_drops", "skill", "heal"))]
    return [
        "## Skill definitions and battle signals",
        f"All {len(records)} primary skill IDs have constructed runtime records. Of "
        f"{len(lab('forms'))} forms, {sum(not t['skills'] for t in lab('forms').values())} have no linked "
        f"skill and {sum(len(t['skills']) > 1 for t in lab('forms').values())} have more than one. "
        "Only the primary skill is traced. Counts below refer to forms with a signal in the first "
        "single-target encounter, within 900 ticks after setup.",
        table(["Activation", "Forms", "Active state entered", "Cooldown dropped", "Skill damage", "Healing"], rows),
        f"{len(weak)} primary skills showed none of those four signals in that encounter. "
        f"Follow-up tests include {sum(t['mode'] == 'group' for _, t in tests)} group scenes and "
        f"{conditions} scenarios with kills, summons, revival, control or support. "
        "Use skill_evidence for the comparison and skill_runtime for per-scene details. "
        "An increase in the actor's meter can come from other effects. Shared hooks also run for units "
        "that do not own the corresponding skill. Neither is a count of successful casts.",
        "The first 12 transitions and first 24 damage changes are retained per ordinary test. "
        "A missing tick can mean the window ended. See skill_condition for the separate conditional tests "
        "and skill_observations.json for owner links, tick lists and runtime fields.",
    ]


def paired_inputs(lab):
    x = lab("random_inputs")
    bans, delays = x["bans"], x["delays"]
    control = x["repeat"]
    d = [(k,r["win"]["trials"],r["win"]["count"],pct(r["win"]["rate"],3),span(r["win"]),
          r["gained"],r["lost"],r["identical"],f'{r["discordance_p"]:.3g}',
          f'{r["mean_prisms"]:.4f}') for k,r in sorted(delays.items(),key=lambda t:int(t[0]))]
    p = [(k,r["win"]["trials"],pct(r["direct"],3),r["win"]["count"],pct(r["win"]["rate"],3),
          r["gained"],r["lost"],r["identical"]) for k,r in sorted(bans.items()) if k.startswith("W/")]
    repetitions = [(k,r["n"],*(r["identical"][name] for name in ("generator","fix","pending","prisms")),
                    r["lua"],r["love"]) for k,r in sorted(control.items())]
    return [
        "## Which changes move a draw?",
        x["conditions"],
        "Cores " + ", ".join(x["ids"]) + ". The setup supplies three target and two Joker positions. "
        "Four others must each match the target or Joker. A direct hit pays two guaranteed Prisms at X2. "
        "The table compares each ban to the same target without a ban. Positions are fixed across these "
        "36 treatments for each of 4,096 label indices. A dash means no ban.",
        table(["Target/ban","Starts","Model","Hits","Measured","Gained","Lost","Same grid"],p),
        "### Waiting before the donor transfer",
        "These 4,096 paired starts use a separate label series and the full reveal and grant path. "
        "Each additional frame runs one battlefield update and one interface update at 60 Hz. The comparison "
        "is against zero added frames. The interval is a 95% Wilson interval for the hit rate. The two-sided "
        "binomial p value conditions on discordant pairs, assumes independent labels and has no multiplicity "
        "adjustment. Results are descriptive. The final column includes incidental Prisms.",
        table(["Frames","Starts","Hits","Measured","Interval","Gained","Lost","Same grid","Paired p","Prisms / start"],d),
        f"The union has {x['hindsight']['delay']} successes across all delays. A choice made before the "
        "result cannot use this count as its hit rate. Labels follow a fixed arithmetic sequence. A change "
        "in one board provides no evidence of a repeatable increase in chance.",
        "### Isolated generator controls",
        "The table counts matches to start for the same input. The final two columns count calls during the "
        "test window. skipM and skipL each advance just one private stream by one value. Reverse changes "
        "the order of committing the four inputs. Single leaves X2 off. Map changes only the Endless map "
        "label. The forced column compares positions. In the alternate arm the target also changes.",
        table(["Arm","Starts","Generated","Forced","Pending","Prism count","Lua calls","LÖVE calls"],repetitions),
        "Inspect draw_control and draw_input. Use `python -m autobound query random ban/W/A/1024` for an indexed observation. "
        "For full paths journey_calls measures public calls between snapshots. journey_spin_calls covers "
        "the start request alone. Equal counts do not identify every internal random input.",
    ]


def timed_contacts(lab):
    entries, wipes = lab("field_timing"), lab("wipe")
    enemies = lab("enemy_contact")
    events = [(kind,*(v[str(d)]["loss"] for d in (32,100,250)),
               v["32"]["peak"],v["32"]["first"]) for kind,v in sorted(enemies.items())]
    starts = [(hz,*(entries[f"{w}/native/{hz}"]["entry"] for w in (1,5,10)),
               wipes[f"5/empty/native/{hz}"]["hit"]) for hz in (30,60,120)]
    arms = lab("ranked_source")
    area = lab("area_pairs")
    return [
        "## Stage 1 timing and isolated attacks",
        f"{len(entries)} timing controls and {len(wipes)} wipeout controls. Ticks include the first update. "
        "Ordinary and boss entry use one second at 0.95 game seconds per second. Judgement includes its "
        "separate opening delay. When all fighters are gone in sudden death, a breach may end the wait early.",
        table(["Hz","W1 entry","W5 entry","W10 entry","W5 empty base zero"],starts),
        "A stationary Warrior with 50,000 HP takes damage for 1,200 ticks at 60 Hz. Columns show total HP "
        "lost at three starting gaps, then the peak enemy count and first contact tick at gap 32. These are "
        "isolated enemy definitions without the later Endless scaling or a cooperating squad.",
        table(["Enemy","Gap 32","Gap 100","Gap 250","Peak","First hit"],events),
        "### Signature versus carried imprints",
        f"{len(arms)} donor forms were each tested clean and carrying one artificially assigned level-five "
        "Fortify or Amplify. In all three arms the receiver gains one level of the form signature. The "
        "carried levels add five to the absorb-level receipt. Neither carried effect becomes the new imprint. "
        f"The observed forms supply {len(lab('donor_sources'))} distinct signatures.",
        f"Fortify was tested on {len(lab('fortify_contact'))} contact series. Amplify changed the recorded "
        f"fields in {sum(bool(x['delta']) for x in area.values())} of {len(area)} area comparisons. "
        "A quiet comparison is inconclusive for other skills and positions. Both effects lack an observed "
        "direct donor route. Inspect donation, fortify_contact and amplify_area for the test boundaries.",
    ]


def evidence_index(lab):
    from autobound.catalog import evidence
    records = lab("coverage")
    totals = evidence.summary(records)
    keys = ("definitions", "linked", "screened", "signal", "quiet", "targeted")
    yield "## Evidence by definition"
    yield table(["Kind", "Definitions", "Linked", "Cases", "Signal", "Quiet", "Targeted"],
                [(k, *(r[x] for x in keys)) for k, r in totals.items()])
    yield ("Each count refers to IDs. Linked means that the card points to a Lab file beyond its "
           "definition. Cases means that the ID entered a counted screen. Signal and Quiet apply "
           "only to panels with a change metric. Targeted means at least one linked fixture tests "
           "a specific condition or transaction. These categories overlap.")
    yield ("For skills the screen watches state entry, cooldown movement, skill damage and healing. "
           "Gear and imprints count numeric changes against a matched control. Awakenings count "
           "owner pairs with changed readings. Cores count changes to six modifier readings "
           "when held alone. Stones count accepted uses. A quiet panel can miss a trigger. "
           "A difference can also reflect random outcomes or contact timing.")
    yield ("Run `python -m autobound query coverage flagged/item` to find gaps, "
           "`python -m autobound query coverage imprint/fortify --details` for one definition and "
           "`python -m autobound query coverage form/A/prism/3.1.1` for a promotion branch.")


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
        *(evidence_index(lab) if "coverage" in meta["files"] else []),
        *(connected(lab) if "road_rates" in meta["files"] else []),
        *(cohort_results(lab) if "road_panels" in meta["files"] else []),
        *(target_windows(lab) if "target_counts" in meta["files"] else []),
        *(attribution(lab) if "seal_events" in meta["files"] else []),
        *(recruited_prisms(lab) if "prism_growth" in meta["files"] else []),
        *(prism_groups(lab) if "prism_groups" in meta["files"] else []),
        *(assignments(lab) if "prism_allocation" in meta["files"] else []),
        *(settled_effects(lab) if "golden_grants" in meta["files"] else []),
        *(paired_inputs(lab) if "random_inputs" in meta["files"] else []),
        *(direct_payouts(lab) if "jackpot_model" in meta["files"] else []),
        *(material_effects(lab) if "field_map" in meta["files"] else []),
        *(handoff(lab) if "lever_rates" in meta["files"] else []),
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
        *(timed_contacts(lab) if "field_timing" in meta["files"] else []),
        *(skill_coverage(lab, catalog) if "skill_observations" in meta["files"] else []),
        *(equipment_controls(lab) if "equipment_repeats" in meta["files"] else []),
        *(choices(lab) if "awakening_odds" in meta["files"] else []),
        *(responses(lab) if "awakening_deltas" in meta["files"] else []),
        *(returns(lab) if "aura_rules" in meta["files"] else []),
        *(toxins(lab) if "poison_rules" in meta["files"] else []),
        *(grade_panel(lab) if "grade_rates" in meta["files"] else []),
        *(scarce_inputs(lab) if "trio_rates" in meta["files"] else []),
        *(battlefield(lab) if "formation_rates" in meta["files"] else []),
        *encounters(lab), *openers(lab, catalog),
        "## Lookup index",
        table(["Category", "Entities"], sorted(counts.items())),
        "Run `python -B -X utf8 -m autobound query form W09` in the repository. Add `--details` to expand the linked "
        "evidence. Use `python -m autobound query session hotSecond` for a sample breakdown or `python -m autobound query core 15` for "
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
