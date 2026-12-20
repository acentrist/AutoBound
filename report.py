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
        "## W40 to W41 recruitment tests",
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
        "Early and late label the two explicit modifier cleanup orders. The title fixtures do not identify which "
        "order the full interface uses.\n"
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
        *openers(lab, catalog), *characters(lab, catalog), *encounters(lab),
        "## Lookup index",
        table(["Category", "Entities"], sorted(counts.items())),
        "Run `python -B -X utf8 query.py form W09` in the repository. Add `--details` to expand the linked "
        "evidence. Use `query.py scenario retained` for a sample breakdown or `query.py core 15` for "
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
