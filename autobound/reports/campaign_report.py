"""Recheck expedition archives and publish an English Stage 1 report."""
from __future__ import annotations

import argparse
import gzip
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from autobound.campaign import expedition_store as store
from autobound.core.records import load, packed, parse_line, require, write, write_csv
from autobound.policy.policy_replay import observations
from autobound.reports import (
    distance,
    endurance_timing,
    evaluation,
    gate_forecast,
    gate_plot,
    handoff,
    late_training,
    opening_audit,
    procurement,
    recruitment,
    status_index,
)
from autobound.workspace import PROJECT

ROOT = PROJECT / "output" / "stage1-27477013" / "expeditions"
GOALS = (10, 15, 20, 25, 50, 100, 150, 300, 500, 750, *range(1000, 10000, 50))


def stages(paths):
    """A start counts once at each declared horizon, including failures and timeouts."""
    result = []
    for wave in GOALS:
        participants = [p for p in paths if p.cfg["waves"] >= wave]
        if not participants:
            continue
        alive = [p for p in participants if len(p.rows) >= wave]
        won = [p for p in alive if p.rows[wave-1]["win"]]
        pristine = [p for p in won if not any(x["lost"] for x in p.rows[:wave])]
        perfect = [p for p in pristine if all(x["win"] for x in p.rows[:wave])]
        result.append(dict(wave=wave, starts=len(participants), reached=len(alive), won=len(won),
                           undamaged=len(pristine), perfect=len(perfect),
                           unresolved_before=sum(p.run["outcome"] == "unresolved" and len(p.rows) < wave
                                                 for p in participants)))
    return result


def aggregate(paths):
    """Keep each capture and policy separate. These are descriptive cohorts."""
    by_cohort = defaultdict(list)
    for p in paths:
        key = (p.id.split("/")[0], p.cfg["policy"], p.cfg["waves"])
        by_cohort[key].append(p)
    result = []
    for (name, policy, horizon), group in sorted(by_cohort.items()):
        def seen(field):
            return sum(bool(p.run.get("first", {}).get(field)) for p in group)
        result.append(dict(archive=name, policy=policy, horizon=horizon, starts=len(group),
                      unhurt_first_25=sum(len(p.rows)>=25 and all(r["win"] and not r["lost"] for r in p.rows[:25])
                                          for p in group),
                      got_hammer=seen("hammer"), phantom=seen("W09"), seraph=seen("A09"), prism_d=seen("prism_D"),
                      eligible=sum(any(w["eligible"] for w in p.rows) for p in group),
                      recruiting=seen("recruit"), majority_gate=seen("follower_gate"),
                      clears=sum(p.run["continuous_clear"] for p in group),
                      perfect=sum(p.run["clean_clear"] and p.run["all_waves_won"] for p in group),
                      defeats=sum(p.run["outcome"] == "defeat" for p in group),
                      unresolved=sum(p.run["outcome"] == "unresolved" for p in group),
                      last=max(len(p.rows) for p in group), milestones=stages(group)))
    return result


def compare(paths):
    """Label direct comparisons explicitly when no identical repeat is available."""
    grouped = defaultdict(list)
    for p in paths:
        if p.arm:
            grouped[(p.id.split("/")[0],p.cfg["label"])].append(p)
    pairs = []
    for candidates in grouped.values():
        contrasts = [handoff.contrast(a,b) for a,b in combinations(candidates,2)]
        for item in contrasts:
            if item["status"] == "matched":
                repeats = [x for x in contrasts if x["status"] == "repeat" and x["policy"][0]=="keep"
                           and ({x["left"], x["right"]} & {item["left"], item["right"]})]
                item["control_repeats"] = len(repeats)
                item["repeated_exactly"] = bool(repeats and all(x["same_outcome"] for x in repeats))
        pairs.extend(contrasts)
    return pairs


def table(header, rows):
    return ["| " + " | ".join(map(str, header)) + " |", "|" + "---|"*len(header),
            *["| " + " | ".join("—" if x is None else str(x) for x in row) + " |" for row in rows]]


def elapsed(seconds):
    h, n = divmod(round(seconds), 3600)
    m, s = divmod(n, 60)
    return f"{h}h {m:02d}m {s:02d}s"


def pct(n, d=1):
    if d and 0.9995 <= n/d < 1:
        return gate_plot.share(n/d) if n/d>=.99995 else f"{n/d:.3%}"
    return f"{100*n/d:.1f}%" if d else "—"


def quotient(n, d):
    return f"{n/d:.1f}×" if d else "—"


def keypath(paths):
    def rank(p):
        t = p.run
        return (t["clean_clear"] and t["all_waves_won"], t["continuous_clear"],
                sum(x["win"] for x in p.rows), -sum(x["lost"] for x in p.rows))
    return max(paths, key=rank)


def chronology(r):
    first = r["first"]
    return [(name, first.get(event)) for name, event in (
        ("Hammer acquired", "hammer"), ("First Prism W", "prism_W"), ("Phantom deployed", "W09"),
        ("First Prism A", "prism_A"), ("Seraph deployed", "A09"), ("First Prism D", "prism_D"),
        ("Can compare retention and absorption", "eligible"), ("First recruit", "recruit"),
        ("Four followers before and after, with changed IDs", "replacement_at_cap"),
        ("Followers above half of effective damage", "majority"),
        ("First gatekeeper above half", "follower_gate"), ("First battle lost", "loss"))]


def deployed(formation):
    if not formation:
        return []
    team = formation["fighters"]
    lines = ["", f"## W{formation['wave']} at battle entry", "",
             "The first wave tracks the identity of each body at battle entry. A later promotion can give it "
             "the name shown here. For followers the recruitment wave can precede first deployment. "
             "Coordinates are the game’s starting positions.", ""]
    lines += table(["Body","Unit","First wave","LV","Slots","Position","Imprints"],
                   [[u["id"],u["name"],u["first"],u["level"],u["slots"],f"{u['x']}, {u['y']}",
                     " · ".join(u["imprints"]) or None] for u in team])
    lines += ["", "**Cores at entry**", "",
              " · ".join(f"{x['name']} ({x['id']}, first seen W{x['seen']})" for x in formation["cores"])
              or "None", "", "**Equipment at entry**", "",
              " · ".join(f"{x['name']} LV{x['level']} ({x['id']}, first seen W{x['seen']})"
                         for x in formation["equipment"]) or "None", "",
              "The [formation data](formation.json) also list traits, awakenings, attack, period and maximum HP."]
    return lines


def render(data, best):
    t, n = best["totals"], data["starts"]
    full, clean = data["clears"], data["perfect"]
    lines = ["# Stage 1 Endless expedition results", "",
             f"**{full} continuous W1000 {'clear' if full==1 else 'clears'}. "
             f"{clean} won each of the first 1,000 waves without losing base HP.**", "",
             f"The archives contain {n} starts and {data['waves']:,} completed battles on Steam build {data['build']}. "
             f"{data['long_starts']} starts targeted W1000 or later. "
             f"{data['unresolved']} {'attempt' if data['unresolved']==1 else 'attempts'} ended unresolved. "
             "Short reference checks, exploratory changes and repeated draw labels are included. These counts "
             "describe the archive and do not estimate a new player's odds.", "",
             "Each attempt starts at W1 with an empty Stage 1 roster, map seed 44, full synthetic research, "
             "550 Gold, 2 Essence, 7 base HP, Merc Contract and two free core redraws. A private fixed-step "
             "driver calls the installed game’s handlers. Saves, achievements and score reporting stay outside "
             "the experiment. The simulator does not establish a Steam score.", "",
             "## Longest verified path", "",
             f"Archive **{best['id']}** used **{best['config']['policy']}** with draw label "
             f"**{best['config']['label']}**. W1–W{t['end']} recorded {t['win']:,} victories, "
             f"{t['lost']} base HP lost before healing, {t['shield']} shield activations and {t['deaths']} "
             f"ally deaths. Final base HP was {t['hp']}. The first base loss was "
             + (f"W{t['first_hit']}." if t["first_hit"] else "never observed."), ""]
    if data.get("distance"):
        section = lines.index("## Longest verified path")
        lines[section:section] = distance.present(data["distance"], table, elapsed)
    if t["hammer"]:
        lines.extend([f"Hammer of Fate was used on {t['hammer']} spins. The intended nine cells matched the "
                      f"revealed board on {t['correct']} spins. {t['jackpot']} reveals were jackpot boards, "
                      f"including {t['target_jackpot']} for the selected target. {t['target_pair']} target jackpots "
                      "paid at least two Prisms of that symbol on the first reveal. "
                      f"Across all Hammer activations, the game marked {t['guaranteed_prisms']} guaranteed Prism "
                      f"receipts. X2 was active for {t['double']} spins. The planner reads the full "
                      "three in-memory reel strips and requests a stop on each reel. Some strip cells can "
                      "change during rotation. The reveal and actual payout remain authoritative.", ""])
    lines.extend(table(["Event","First wave"],chronology(best)))
    lines.extend(deployed(data.get("formation")))
    if data.get("orders"):
        lines.extend(["", "## Where the materials came from", "",
                      "Each row covers consecutive waves with the same goal. Counts include all slot, stone "
                      "and hire receipts, even when the intended symbol differed. The cost counts accepted "
                      "base wagers and X2 surcharges. It excludes shop purchases and does not subtract income.", ""])
        cols = ("target","spin_cost","total","prism_W","legendary_W","prism_A","advanced_A","prism_D","rare_D")
        lines += table(["Waves","Goal","Target","Gold","Bodies","Prism W","Legendary W","Prism A","Advanced A",
                        "Prism D","Rare D"], [[f"{s['start']}–{s['end']}",s["task"],*[s[k] for k in cols]]
                                               for s in data["orders"][:20]])
        lines += ["", "See [all intervals](orders.csv) and [the donors that advanced key imprints](donor_path.csv). "
                  "An imprint level counts only when it increased on the recipient. A later replacement can "
                  "remove it. A Prism W supplies Majesty. Legendary W supplies Earthquake."]
        q = max((s for s in data["orders"] if s["task"] == "earthquake"),key=lambda s:s["waves"],default=None)
        if q:
            sentence = (f"The longest Earthquake order ran for {q['waves']} waves, supplying "
                        f"{q['legendary_W']} Legendary W and {q['prism_W']} Prism W.")
            if q["golden_offer"] and not q["golden_active"]:
                sentence += (f" Golden Lever appeared in an offer at W{q['golden_offer']}. No paid or free "
                             "ordinary spin in this interval had an active golden modifier. Its effect on "
                             "the run is unknown.")
            lines += ["",sentence]
    if data.get("training"):
        lines.extend(late_training.present(data["training"], data["training_tail"], table))
    lines.extend(["", "## The transition", ""])
    a = best["after_recruit"]
    if a:
        lines.extend([f"From W{a['start']} through W{a['end']}, Seraph and Phantom received credit for "
                      f"{a['seraph_kills']:,} and {a['hero_kills']:,} kills respectively. "
                      f"The driver observed {a['recruits']} new follower IDs. On {a['turnover']} waves, "
                      "entry and exit both had four followers and the IDs changed. "
                      f"Followers accounted for {pct(a['fraction'])} of effective damage in this interval. "
                      f"They exceeded half in {a['majority']} of {a['count']} fights.", "",
                      "The damage hook caps each recorded hit at the target’s remaining HP. The denominator "
                      "includes every recorded source, including unknown ones. It can miss HP removal outside "
                      "that hook. A high gatekeeper share can coexist with a lower "
                      "share in ordinary fights. Damage credit, kills and recruitment are counted separately.", ""])
        lines.extend([f"Since first recruitment, the deployed Phantom recorded {a['hero_deaths']} deaths, "
                      f"Seraph {a['seraph_deaths']}, other paid fighters {a['other_paid_deaths']} and "
                      f"followers {a['follower_deaths']}. Phantom finished alive on {a['hero_standing']} "
                      "occasions when it had died during the fight. This measures exposure. The logs cannot "
                      "say who would have been hit in its absence.", ""])
        if a["death_difference"]:
            lines.extend([f"The wave event count minus attributed actor deaths was {a['death_difference']}. "
                          "Temporary units and unassigned events are outside the identity breakdown.", ""])
    else:
        lines.extend(["This path reached no new follower.", ""])
    gates = best["gates"]
    if gates:
        boss = {g["wave"]:g for g in best["gate_log"]}
        if data.get("plot"):
            lines.extend(["![Recorded follower damage and gatekeeper times](gatekeepers.svg)", ""])
        lines.extend(table(["Gate","HP","Phantom LV","Seraph LV","Elves","Followers","Share","Logged / HP",
                            "Followers / HP","Paid hits",
                            "Battle seconds","Wall seconds"],
                           [[r["wave"],r["hp"],r["hero_level"],r["seraph_level"],r["support"],r["followers"],
                             pct(r["fraction"]) if r["observed"] else None,
                             *([pct(boss[r["wave"]][k]) for k in ("logged_to_hp","followers_to_hp")]
                               if r["wave"] in boss else [None,None]),
                             r["paid_hits"] if r["observed"] else None,
                             round(r["duration"],2),round(r["combat"],2)] for r in gates]))
        lines.append("")
        if boss:
            lines.extend(["Share divides recorded follower damage by all recorded damage. The next two columns "
                          "divide recorded totals and follower damage by the lone boss’s maximum HP at first sight. "
                          "These denominators can differ. Leave the difference unattributed. Paid hits count hurt "
                          "callbacks on paid fighters, including zero damage. They do not measure base damage.", ""])
            confirmed = [g for g in boss.values() if g["win"] and min(g["fraction"] or 0,g["followers_to_hp"]) > .5]
            if confirmed:
                lines.extend([f"Both follower ratios first exceeded 50% at W{confirmed[0]['wave']}. "
                              f"They did so in {len(confirmed)} of {len(boss)} observed single-boss fights.", ""])
            last = list(boss.values())[-1]
            if last["entry"]:
                lines.extend([f"The {last['entry']} followers entering W{last['wave']} joined on waves "
                              + ", ".join(last["joined"].split()) + ". "
                              "The [gatekeeper records](gates.csv) include their IDs, recruitment ages, "
                              "attack at entry, the first disable and subsequent gaps. Control gap counts "
                              "begin only after a first Blind, stun or time stop. They exclude the opening.", ""])
    if data.get("gate_timing"):
        lines.extend(gate_forecast.present(data["gate_timing"],table))
    if data.get("endurance_timing"):
        lines.extend(endurance_timing.present(data["endurance_timing"], table))
    lines.extend(["## Elapsed time", "",
                  f"Total time inside this attempt was **{elapsed(best['elapsed'])}**. The game reported "
                  f"{elapsed(t['duration'])} of combat. The ratio including preparation and output was "
                  f"{quotient(t['duration'], best['elapsed'])}. Launch, shutdown and Python verification are excluded. "
                  "A battle update is 1/60 s of input time. The game's encounter duration can advance at a different rate.", "",
                  f"{t['spins']:,} accepted spins took {t['spin']:.2f} s. Other preparation took "
                  f"{t['prepare']:.2f} s, combat {t['combat']:.2f} s for {t['ticks']:,} updates, settlement "
                  f"{t['settle']:.2f} s and wave output {(best['write'] or 0):.2f} s. "
                  "Lua memory is sampled at the end of each wave.", ""])
    speed = store.throughput(t, best["elapsed"])
    if speed:
        lines.extend([f"Combat accounted for **{speed['combat_pct']:.2f}%** of this attempt. "
                      f"The battle loop processed {speed['ticks_per_second']:,.0f} updates per wall second. "
                      f"Even with all noncombat costs removed, these updates would yield {speed['combat_x']:.2f}×. "
                      + (f"At the same step and unchanged noncombat costs, reaching 100× end to end would need "
                         f"about {speed['required_ticks_per_second']:,.0f} battle updates per wall second."
                         if speed['required_ticks_per_second'] else
                         "Noncombat work alone already consumes the full time budget at 100×."), ""])
    lines.extend(table(["Waves","Wins","Base loss","Recruits","Follower share","Majority fights","Combat speed",
                        "Peak Lua MiB"],
                       [[f"{b['start']}–{b['end']}",b["win"],b["lost"],b["recruits"],
                         pct(b["fraction"]) if b["observed"] else None,b["majority"] if b["observed"] else None,
                         quotient(b["duration"], b["combat"]), round(b["peak_kb"]/1024,1)] for b in best["blocks"]]))
    lines.extend(["","## All starts by capture and policy", "",
                  "The W25 column counts 25 consecutive wins with no base loss. Eligibility requires a deployed "
                  "Phantom, Seraph at LV95 or higher, Overlord and enough Majesty to preserve the strongest aura "
                  "after absorption. A perfect result requires all 1,000 victories and zero recorded base loss.", ""])
    lines.extend(table(["Archive","Policy","Goal","Starts","W25","Hammer","Seraph","Prism D","Eligible",
                        "Recruit","Gate >50%","Best wave","Clears","Perfect"],
                       [[x["archive"][-12:],x["policy"],x["horizon"],x["starts"],x["unhurt_first_25"],
                         x["got_hammer"],x["seraph"],x["prism_d"],x["eligible"],x["recruiting"],x["majority_gate"],
                         x["last"],x["clears"],x["perfect"]] for x in data["cohorts"]]))
    lines.append("")
    lines.extend(evaluation.present(data["evaluation"], table))
    lines.extend(recruitment.panel(data["evaluation"], table))
    lines.extend(["## Retain or absorb", ""])
    if best["previews"]:
        lines.extend(["The first eligible setup and later gatekeepers show the immediate trade. "
                      "Only the W signature can advance Majesty by one. When Majesty is capped, conversion adds "
                      "eight levels. Growth is the relative change in Seraph’s level multiplier for attack. "
                      "It excludes lost attacks, targeting, effective attack speed and the potential extra archer. "
                      "A forecast never counts as an actual absorption.", ""])
        lines.extend(table(["Wave","Phantom LV","Seraph LV","Majesty","Freed slots","Added LV",
                            "Attack growth","Result"],
                           [[x["wave"],x["victim_level"],x["receiver_level"],f"{x['majesty']} → {x['updated']}",
                             x["freed"],x["gain"],f"{x['attack']:.2%}",
                             "Applied" if x["transferred"] else "Forecast"] for x in best["previews"]]))
        lines.append("")
    if data["comparisons"]:
        lines.extend(table(["Draw label","Actions","History","First difference","Decision wave","Keep repeated"],
                           [[x["label"]," / ".join(x["policy"]),x["status"],x.get("first_difference"),x.get("wave"),
                             x.get("repeated_exactly")] for x in data["comparisons"]]))
        exact = [x for x in data["comparisons"] if x.get("repeated_exactly")]
        arms = {}
        for x in exact:
            for key,arm,stats in zip(("left","right"),x["policy"],x["outcome"]):
                arms[x[key]] = (arm,stats,x["observation_end"])
        if arms:
            lines.extend(["", "Only matched histories with an exactly repeated keep arm enter this table. "
                          "Each attempt appears once. Observation starts on the transfer decision and goes "
                          "through the following gatekeeper and one more wave when available.", ""])
            lines.extend(table(["Run","Arm","From","To","Goal","Wins","Base loss","Deaths","Recruits",
                                "Seraph kills","Phantom kills","Paid hits","Gaps","Share"],
                               [[k,arm,s["start"],s["end"],goal,s["win"],s["lost"],s["deaths"],s["recruits"],
                                 s["seraph_kills"],s["hero_kills"],s["paid_hits"],s["gap"],pct(s["fraction"])]
                                for k,(arm,s,goal) in arms.items()]))
        else:
            lines.append("\nNo opposite-arm pair had both a matching history and a verified identical keep repeat.")
    else:
        lines.append("No controlled comparison is archived. Coexistence on a winning path cannot establish the "
                     "effect of absorbing Phantom.")
    lines.extend(["", "The comparison checks all recorded play before the decision, excluding wall time. "
                  "Different draws, traits or prices invalidate a pair. A repeated label alone gives no guarantee of a match.",
                  "", "## Evidence", "",
                  "See [the start index](attempts.csv), [milestones](milestones.csv), "
                  "[opening summaries](opening_starts.csv), [the first 25 waves](opening_waves.csv), "
                  "[the selected path](longest.csv) and [machine-readable results](campaigns.json). "
                  "Each archive contains the raw stream, collector, build hashes, per-wave table and independent "
                  "accounting checks. No interrupted attempt is resumed or joined to another.", ""])
    return "\n".join(lines)


def build(root, *, verify=True):
    paths = []
    folders = sorted(p for p in root.glob("expedition-*-*") if p.is_dir())
    require(folders, "No expeditions")
    builds = set()
    for archive in folders:
        if verify:
            store.replay(archive)
        report = load(archive / "report.json")
        builds.add(report["build"])
        trials = list(handoff.attempts(archive))
        require(len(trials)==len(report["runs"]), "Unreconciled starts")
        paths.extend(trials)
    require(len(builds) == 1, "Do not pool different builds")
    require(store.index(root) == len(paths), "Index count changed")
    require(len(opening_audit.build(root, folders, write_csv)) == len(paths), "Opening counts changed")
    groups = aggregate(paths)
    selected = keypath(paths)
    archive, n = selected.id.split("/")
    entries = (ev["value"] for ev in observations(root/archive) if ev["kind"] == "wave" and ev["run"] == int(n))
    formation = procurement.Formation()
    status = status_index.StatusAudit()
    training = late_training.Training(selected.rows)
    if selected.cfg["waves"] >= 1000 and any(p.cfg["waves"] > 1000 for p in paths):
        entries = training.observe(entries)
    orders,donors = procurement.material_stream(formation.observe(status.observe(entries)),selected.run.get("materials",{}))
    write_csv(root/"status_catalog.csv",status_index.catalog(status.book))
    write_csv(root/"status_support.csv",status_index.support(status.book))
    if status.pulses:
        write_csv(root/"poison_pulses.csv",status.pulses)
    alternatives = status.opportunities()
    if alternatives:
        write_csv(root/"replacement_sources.csv",alternatives)
    with gzip.open(root/archive/packed("files.json"),"rt",encoding="utf-8") as f:
        data_tables = procurement.names(parse_line(f.read()))
    data = dict(schema=2, build=builds.pop(), starts=len(paths), waves=sum(len(p.rows) for p in paths),
                long_starts=sum(p.cfg["waves"]>=1000 for p in paths), selected=selected.id, orders=orders,
                formation=formation.summary(data_tables),
                clears=sum(g["clears"] for g in groups), perfect=sum(g["perfect"] for g in groups),
                unresolved=sum(g["unresolved"] for g in groups), cohorts=groups, evaluation=evaluation.evaluate(root,paths),
                comparisons=compare(paths), attempts=[p.summary() for p in paths])
    if training.values:
        data["training"] = training.windows()
        data["training_tail"] = training.tail()
        write_csv(root / "training.csv", data["training"])
    if any(p.cfg["waves"] > 1000 for p in paths):
        data["distance"] = [distance.summary(p) for p in paths
                            if p.run["continuous_clear"] or p.cfg["waves"] > 1000]
        write_csv(root / "distance.csv", data["distance"])
    receipts = {p.id: recruitment.row(p) for p in paths}
    write_csv(root / "recruitment.csv", list(receipts.values()))
    for panel in data["evaluation"]:
        for group in panel["groups"]:
            for attempt in group["attempts"]:
                for key in ("first_recruit", "end_followers", "end_dual_archers", "wait_for_earthquake", "stun_capped",
                            "joint_151", "first_gap", "battle_seconds", "combat_wall_seconds"):
                    attempt[key] = receipts[attempt["attempt"]][key]
            group["joint_151"] = sum(x["clean"] and x["joint_151"] for x in group["attempts"])
    data["plot"] = bool(len(selected.gate_log) >= 4 and selected.gate_log[-1]["fraction"] is not None)
    outlook=gate_forecast.for_panel(paths)
    if outlook:
        data["gate_timing"]=outlook
        write_csv(root/"gate_timing.csv",outlook["rows"])
    projection = endurance_timing.for_panel(paths, data["build"])
    if projection:
        data["endurance_timing"] = projection
        write_csv(root / "endurance_timing.csv", projection["rows"])
    if data["plot"]:
        (root / "gatekeepers.svg").write_text(gate_plot.svg(selected.gate_log),encoding="utf-8",newline="\n")
    write(root / "campaigns.json", data)
    write(root / "formation.json", data["formation"])
    write_csv(root / "milestones.csv", [dict(archive=x["archive"],policy=x["policy"],horizon=x["horizon"],**m)
                                        for x in groups for m in x["milestones"]])
    write_csv(root / "longest.csv", selected.rows)
    if orders:
        write_csv(root / "orders.csv", orders)
    if donors:
        write_csv(root / "donor_path.csv", donors)
    gates = [dict(attempt=p.id,**g) for p in paths for g in p.gate_log]
    if gates:
        write_csv(root / "gates.csv", gates)
    evaluation_rows = [x for panel in data["evaluation"] for group in panel["groups"] for x in group["attempts"]]
    if evaluation_rows:
        write_csv(root / "evaluation.csv", evaluation_rows)
    (root / "Results.md").write_text(render(data, selected.summary()), encoding="utf-8", newline="\n")
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT)
    args = cli.parse_args()
    data = build(args.root)
    print(data["starts"], "starts,", data["waves"], "waves,", data["clears"], "clears,", data["perfect"], "perfect")


if __name__ == "__main__":
    main()
