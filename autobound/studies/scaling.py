"""Check paired damage sources on supplied Stage 1 battlefields."""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from autobound.core.records import digest, require, write, write_csv
from autobound.core.validation import Checks
from autobound.mechanics import rules, verification
from autobound.mechanics.combat import poison
from autobound.reports import scaling_index
from autobound.studies import private_study
from autobound.workspace import source_file

SOURCES = ("Lab/41_awakening_parameters.lua", "Strategy/00_setup.lua", "Effects/10_contact.lua",
           "Scaling/10_fixture.lua", "Scaling/20_prism.lua", "Scaling/30_card.lua",
           "Scaling/40_marks.lua", "Scaling/50_returns.lua", "Scaling/60_routes.lua",
           "Scaling/70_souls.lua", "Scaling/90_study.lua")
# The first capture passed a missing argument to the late explosion control.
# Keep that input auditable, but never interpret it as a 416-second trial.
EARLY_MARK_DRIVER = "0cbcba1df8b1d376f0a0393b048ba3d7880894942684dc69bd11ab8121ba597f"
OUTPUTS = ("scaling.json", "contacts.csv", "contrasts.csv", "awakening_stages.csv", "periodic_damage.csv")
SETTINGS = {
    "reference": (1e8, 6e7, 1000),
    "both_hp": (1e10, 6e9, 1000),
    "max_hp": (1e10, 6e7, 1000),
    "current_hp": (1e8, 9e7, 1000),
    "attack": (1e8, 6e7, 2000),
}
CARDS = {"absent": ("J07", "J05", "J16"), "far": ("J04", "J05", "J16"),
         "first": ("J04",), "near": ("J04", "J05", "J16")}
RETURNS = {"W09": ("W09", "W03", "W04"), "J02": ("J06", "J07", "J16"),
           "H08": ("H22", "H23", "H01"), "W01": (), "S06": ("S18", "S19", "S08")}
ROUTES = {"direct": (), "spread": ("transfer",), "soul": ("soul_split",),
          "combined": ("soul_split", "transfer"), "bounce": ("chain",),
          "bounce_soul": ("chain", "soul_split"), "echo": ("volley",),
          "repeated": ("volley", "transfer", "chain")}


def stage_table(stages, gates):
    """Keep the first choice across all three picks. Report only observed stages."""
    book, data = scaling_index.tables()
    final, eligible = scaling_index.pools(book, data)
    checks = Checks()
    verification.awakening(checks, dict(awakening_parameters=stages, awakening_gate=gates), data)
    require(not checks.failures, f"Invalid awakening measurements: {checks.examples[:2]}")
    thresholds = [m["level"] for m in data["awakening_rules"]["milestones"] if m["rank"] <= 3]
    rows = []
    for key, effect in sorted(data["awakenings"].items()):
        owners = eligible[key]
        for i, level in enumerate(thresholds):
            samples = [stages[o][key][i] for o in owners]
            first = samples[0]
            require(all((s["params"], s.get("value")) == (first["params"], first.get("value"))
                        for s in samples), f"Owner-specific values for {key} at stage {i+1}")
            text = effect["texts_en"]
            rows.append(dict(effect=key, name=effect["name_en"], stage=i+1, min_level=level,
                             owner_count=len(samples), owners=" ".join(owners),
                             prism_owners=" ".join(k for k in owners if final[k]["grade"] == "prism"),
                             value=first.get("value"), parameters=json.dumps(first["params"], sort_keys=True),
                             description=scaling_index.text(text[f"{i+1}.text"]),
                             restrictions=scaling_index.text(text[f"{i+1}.limit"])))
    return rows, checks.report()


def plans(inputs=None):
    """Use measured pools to check what was actually equipped, including overlap."""
    book, data = inputs or scaling_index.tables()
    for unit in scaling_index.prism_classes(book, data):
        pool = sorted(unit["choices"].split())
        yield unit["owner"], 1, ()
        for slot, i in enumerate(range(0, len(pool), 3), 2):
            start = min(i, len(pool) - 3)
            yield unit["owner"], slot, tuple(pool[start:start+3])


def class_plans(book, data):
    """Select the first eligible class for untested awakenings. Cover every skill once or more."""
    covered = set()
    for key, slot, picks in plans((book, data)):
        covered.update(picks)
        yield "prism", key, slot, picks, book["forms"][book["owners"][key]]
    for key, entry in sorted(data["awakening_owners"].items()):
        if entry["grade"] == "prism":
            continue
        pool = sorted(entry["candidates"])
        fresh = [x for x in pool if x not in covered]
        covered.update(fresh)
        for j in range(0, max(len(fresh), 1), 3):
            picks = tuple(dict.fromkeys(fresh[j:j+3] + pool))[:3]
            yield "class", key, j//3+1, picks, book["forms"][book["owners"][key]]
    require(covered == data["awakenings"].keys(), "Incomplete coverage")
    for code, form in sorted(book["forms"].items()):
        if form["rank"] < 3 and form["skills"]:
            yield "form", code, 1, (), form


def schedule():
    book, data = scaling_index.tables()
    for group, owner, slot, keys, unit in class_plans(book, data):
        for wave in (1, 1000):
            for variant, (maximum, hp, atk) in SETTINGS.items():
                if group != "prism" and variant in ("max_hp", "current_hp"):
                    continue
                yield f"{group}/{owner}/{slot}/{wave}/{variant}", dict(
                    owner=owner, choices=keys, helper="W02" if owner[0] in "DA" else "A01", stage=len(keys),
                    skills=tuple(unit["skills"]), wave=wave, boss=wave == 1000,
                    condition=variant, maximum=maximum, start=hp, atk=atk)
    for mate in ("archer", "warrior", "follower"):
        for mode, keys in CARDS.items():
            times = [0, 180, 416]
            if mode in ("absent", "near"):
                times.append("natural")
                if mate != "warrior":
                    times.extend([1400, 1600])
            for moment in times:
                natural = moment in ("natural", 1400, 1600)
                yield f"card/{mate}/{mode}/{moment}", dict(
                    partner=mate, mode=mode, choices=keys, level=0 if mode == "absent" else len(keys),
                    wave=moment if moment in (1400, 1600) else 1000,
                    distance=80 if mode == "far" else 25, natural=natural, time=416 if natural else moment)
    for mode, keys in ROUTES.items():
        for field in ("near", "far", "gate"):
            for t in (0, 416):
                yield f"route/{mode}/{field}/{t}", dict(hand=mode, time=t, mode=field, marks=keys,
                    wave=1000 if field == "gate" else 1001, maximum=1e22 if t else 1e8)
    for mode in ("solo", "scope", "resonance", "follower"):
        for wave, t in ((1000, 0), (1000, 416), (1400, 416), (1600, 416)):
            for split in (False, True):
                marks = ("earthquake", "relentless", "transfer", "volley") + (("soul_split",) if split else ())
                yield f"soul/{mode}/{wave}/{t}/{str(split).lower()}", dict(owner="A09", mode=mode, time=t,
                    wave=wave, split=split, marks=marks, atk=1000 if wave == 1000 else 70000)
    marks = {book["forms"][code]["signature"] for code in book["families"].values()}
    for key in sorted(marks | {"empty"}):
        for mode in ("ordinary", "large", "gate", "late"):
            yield f"mark/{key}/{mode}", dict(key=key, mode=mode, time=416 if mode == "late" else 0,
                                            wave=1 if mode in ("ordinary", "large") else 1000)
    for wave in (1050, 1100, 1200, 1300, 1400, 1500, 1600):
        for key in ("empty", "poison", "ruin"):
            yield f"mark/{key}/{wave}", dict(key=key, mode="late", time=416, wave=wave)
    for wave in (1, 1000):
        for pct in (17, 19):
            for armed in (True, False):
                yield f"execute/{wave}/{pct}/{str(armed).lower()}", dict(
                    wave=wave, pct=pct, armed=armed, boss=wave == 1000, maximum=1e8, start=pct*1e6)
        for i, (source, target) in enumerate([(1000, 1e8), (1000, 1e10), (10000, 1e8)], 1):
            yield f"blast/{wave}/{i}", dict(wave=wave, time=0, boss=wave == 1000, ownerHp=source,
                                             maximum=target)
    yield "blast/1000/4", dict(wave=1000, time=416, boss=True, ownerHp=1000, maximum=1e15)
    for owner, keys in RETURNS.items():
        if owner in ("W01", "W09", "J02"):
            for wave in (1000, 1400, 1420, 1430, 1600):
                for label, hp in (("finite", 1e5), ("high", 1e30)):
                    for active in (False, True):
                        yield f"limit/{owner}/{wave}/{label}/{str(active).lower()}", dict(
                            owner=owner, wave=wave, time=416, ownerHp=hp, active=active, boss=True,
                            ownerAttack=1000, choices=keys if active else ())
        for i, (t, atk, hp) in enumerate([(0, 10000, 1e9), (0, 10000, 1e11),
                                           (0, 1000000, 1e9), (416, 10000, 1e25)], 1):
            for active in (False, True):
                yield f"return/{owner}/{i}/{str(active).lower()}", dict(
                    owner=owner, enemyAttack=atk, time=t, maximum=hp, active=active, boss=True,
                    ownerAttack=1000, choices=keys if active else ())


def config(files, *, replay=False):
    require(files["study"] == "scaling" and files["build"] == "27477013", "Unexpected build or study")
    require(not ({"spec", "clock"} & files.keys()) and
            not any(k.startswith(("Expedition/", "Tempo/", "Sprint/", "Clock/")) for k in files),
            "Supplied contacts use a fixed schedule outside campaigns")
    for key in SOURCES:
        if replay and key == "Scaling/40_marks.lua" and files.get(key) == EARLY_MARK_DRIVER:
            continue
        require(files.get(key) == digest(source_file(key)), "Changed contact source " + key)
    return len(dict(schedule()))


def validate_trace(label, trial, expected):
    require("error" not in trial, f"{label} failed: {trial.get('error')}")
    for name, value in expected.items():
        seen = trial[name]
        if isinstance(value, tuple):
            seen = tuple(seen)
        require(seen == value, f"{label} changed {name}: {seen!r} vs {value!r}")
    require(trial["seed"] == 2417 and trial["ticks"] > 0 and trial["randomCalls"] >= 0,
            "Missing draw control " + label)
    multiplier = rules.overtime(expected.get("wave", 1000), expected.get("time", 0))["mul"]
    require(math.isclose(trial["multiplier"], multiplier, rel_tol=1e-8), "Changed overtime " + label)
    if label.startswith("card/"):
        require(trial["startBoss"]["isBoss"] and trial["recruit"]["kind"] and
                (not trial["natural"] or trial["maximum"] == trial["startBoss"]["maxhp"]),
                "Missing native target or recruit " + label)
    if label.startswith("soul/"):
        require(trial["startBoss"]["isBoss"] and trial["maximum"] == trial["startBoss"]["maxhp"]
                and trial["recruit"]["kind"], "Incomplete gatekeeper " + label)
        if expected["mode"] == "follower":
            require(trial["partnerAttack"] > trial["atk"], "Missing follower " + label)
        if not expected["split"]:
            require(trial["soulTicks"] == 0, "Unexpected soul " + label)
    if label.startswith("limit/"):
        enemy = trial["startBoss"]
        require(enemy["isBoss"] and trial["start"] == trial["maximum"] == enemy["maxhp"]
                and trial["enemyAttack"] == enemy["dmg"] > 0, "Supplied gate stats " + label)
    if label.startswith("mark/"):
        require(bool(trial["entry"].get("isBoss")) == (expected["wave"] >= 1000),
                "Wrong mark target " + label)
        require(math.isclose(trial["scale"], 1.036 ** -max(trial["wave"]-150, 0), rel_tol=1e-10),
                "Poison scale changed " + label)
        maximum = {"ordinary": 1e8, "large": 1e10}.get(expected["mode"], trial["entry"]["maxhp"])
        require(trial["maximum"] == maximum, "Changed mark HP " + label)
    for name in ("hits", "inputs", "defended", "hurts", "incoming", "sideHits", "sideInputs"):
        prev = 1
        for event in trial.get(name, []):
            i = event["tick"]
            require(prev <= i <= trial["ticks"] and event["actor"] in ("owner", "partner", "other")
                    and math.isfinite(event["n"]) and event["n"] >= 0 and 1 <= event["mult"] <= 1e9,
                    "Malformed " + name + " in " + label)
            prev = i
    previous = 0
    hp = trial["start"]
    require(0 < hp <= trial["maximum"] and trial["finalMax"] > 0, "Invalid starting HP " + label)
    for change in trial["losses"]:
        require(previous < change["tick"] <= trial["ticks"] and
                change["loss"] == float(hp) - float(change["after"]), "Broken HP trace " + label)
        previous = change["tick"]
        hp = change["after"]
    require(hp == trial["final"], "Incomplete HP trace " + label)


def events(r, stream, who=None):
    return [a for a in r.get(stream, []) if who is None or a["actor"] == who]


def ratio(a, b):
    return a / b if b else None


def peak(rows):
    return max((x["n"] for x in rows), default=0)


def total(rows):
    return math.fsum(x["n"] for x in rows)


def contact(label, r):
    hp, left = r["start"], max(0, r["final"])
    raw = events(r, "inputs", "owner")
    by_owner = events(r, "hits", "owner")
    indirect = [e for e in raw if e.get("awakeningDamage") and e.get("indirect")]
    ticks = Counter(x["tick"] for x in r["inputs"])
    delta = {x["tick"]: x["loss"] for x in r["losses"]}
    isolated = [delta.get(e["tick"], 0) for e in indirect if ticks[e["tick"]] == 1]
    condition = label.split("/", 1)[0]
    item = dict(case=label, wave=r.get("wave", 1000), owner=r.get("owner", "J02" if condition == "card"
                else "W09" if condition == "blast" else "A09"),
                choices=" ".join(r.get("choices", ())), initial_multiplier=r["multiplier"],
                ticks=r["ticks"], peak_enemies=r["peakEnemies"], peak_allies=r["peakAllies"],
                basic_releases=r["basics"].get("owner", 0),
                skill_starts=len(events(r, "casts", "owner")),
                checked=" ".join(sorted(set(r.get("checked", ())).intersection(r.get("choices", ())))),
                queried=" ".join(sorted(set(r["params"]).intersection(r.get("choices", ())))),
                max_hp=r["maximum"], start_hp=hp, final_hp=r["final"], hp_lost=float(hp)-float(left),
                hp_fraction_lost=(float(hp)-float(left))/r["maximum"],
                owner_inputs=len(raw), owner_raw_peak=peak(raw), owner_raw_total=total(raw),
                indirect_inputs=len(indirect), indirect_peak=peak(indirect),
                indirect_isolated=len(isolated), indirect_peak_loss=max(isolated, default=None),
                owner_defended_peak=peak(events(r, "defended", "owner")),
                owner_hits=len(by_owner), owner_hit_peak=peak(by_owner), owner_hit_total=total(by_owner),
                ally_hit_peak=peak(events(r, "hits", "partner")),
                other_hit_peak=peak(events(r, "hits", "other")),
                all_hit_total=total(r["hits"]), incoming_peak=peak(r.get("incoming", ())),
                ally_hurt_peak=peak(r["hurts"]), owner_hp=r.get("ownerHp"), owner_final=r.get("ownerFinal"),
                side_peak=peak(r.get("sideHits", ())), side_hits=len(r.get("sideHits", ())),
                soul_ticks=r.get("soulTicks"), soul_calls=len(r.get("soulContacts", ())),
                soul_hits=sum(bool(e.get("soul")) for e in r.get("sideHits", ())),
                side_lost=(float(hp)-float(max(r["secondary"], 0)))
                if "secondary" in r else None)
    return item


def pulse_summary(label, r):
    """Identify single-input updates, including hits that cannot move a double."""
    kind = r["key"]
    require(kind in ("poison", "ruin"), "Non-periodic imprint")
    # The archer has no damaging spell or other mark. Poison has no unit
    # source. Ruin comes from the owner, independent of its basic attacks.
    def matches(a):
        if kind == "poison":
            return a["actor"] == "other"
        return a["actor"] == "owner" and not a.get("basicAttack") and not a.get("battleSkillDamage")

    inputs = Counter(a["tick"] for a in r["inputs"])
    hits = Counter(a["tick"] for a in r["hits"])
    delta = {a["tick"]: a["loss"] for a in r["losses"]}
    pulses = [a for a in r["inputs"] if matches(a)]
    unique = [a for a in pulses if inputs[a["tick"]] == 1 and hits[a["tick"]] <= 1]
    amounts = [a["n"] for a in unique]
    losses = [delta.get(a["tick"], 0) for a in unique]
    expected = poison.pulse(r["maximum"], r["wave"], 5) if kind == "poison" else None
    hp = float(r["start"])
    return dict(case=label, wave=r["wave"], mark=kind, target=r["entry"]["kind"], time=r["time"],
                max_hp=r["maximum"], step_at_start=hp - math.nextafter(hp, 0),
                poison_scale=r["scale"] if kind == "poison" else None,
                predicted_raw=expected, inputs=len(pulses), isolated=len(unique),
                min_raw=min(amounts, default=None), max_raw=max(amounts, default=None),
                median_raw=median(amounts) if amounts else None,
                lost_nothing=sum(x == 0 for x in losses),
                median_loss=median(losses) if losses else None,
                median_fraction=median(losses) / r["maximum"] if losses else None)


def hp_contrast(group):
    """Isolate the scale contrast from activation, targeting and threshold effects."""
    ref, high = group["reference"], group["both_hp"]
    require(all(r["kind"] == ref["kind"] and r["ticks"] == 540 and r["final"] > 0
                and r["maximum"] == r["finalMax"] for r in group.values()), "Unmatched class contact")
    require(ref["start"] * 100 == high["start"] and ref["maximum"] * 100 == high["maximum"],
            "Different starting fraction")

    def output(r):
        return [e for e in r["inputs"] if e["actor"] != "partner"]

    def shape(r):
        return [(a["tick"], a["actor"], sorted(k for k, v in a.items() if v is True)) for a in output(r)]

    def numbers(r):
        return [a["n"] for a in output(r)]

    values = {k: total(output(r)) for k, r in group.items()}
    base = values["reference"]
    aligned = shape(ref) == shape(high)
    summary = dict(unit=ref["owner"], skills=" ".join(ref["skills"]), wave=ref["wave"], stage=ref["stage"],
                   choices=" ".join(ref["choices"]), target=ref["kind"], helper=ref["helper"],
                   casts=len(events(ref, "casts", "owner")), inputs=len(output(ref)),
                   raw_total=base, aligned=int(aligned), same_amounts=int(numbers(ref) == numbers(high)),
                   shared_queries=" ".join(k for k in ref["choices"] if k in ref["params"] and k in high["params"]),
                   exact_hp_loss=int(ref["start"] - ref["final"] == high["start"] - high["final"]),
                   fraction_per_window=(values["both_hp"] - base)/(high["maximum"] - ref["maximum"])
                   if aligned and base else None)
    for k in ("both_hp", "max_hp", "current_hp", "attack"):
        summary[k + "_ratio"] = ratio(values[k], base) if k in values else None
    return summary


def exclusions(raw, early_marks):
    """Set aside incomplete comparisons without assigning a zero to an untested effect."""
    rejected = {}
    if early_marks:
        key = "blast/1000/4"
        row = raw[key]
        require(row.get("time") is None and row.get("maximum") == 416 and row.get("ownerHp") == 1e15,
                "Unexpected original explosion control")
        rejected[key] = "Missing clock argument and swapped HP inputs"
    # The Heavy Cavalry deployment in this build sometimes has no active
    # skill. Discard the entire matched set when the binding is absent.
    for wave in (1, 1000):
        keys = [f"class/H01/1/{wave}/{k}" for k in ("reference", "both_hp", "attack")]
        if any(not raw[k]["skills"] for k in keys):
            for k in keys:
                require(raw[k]["owner"] == "H01" and not raw[k]["skills"] and
                        not events(raw[k], "casts", "owner"), "Mixed Heavy Cavalry deployment")
                rejected[k] = "Crushing Slam missing from deployed skill list"
    return rejected


def validate(raw, *, early_marks=False):
    expected = dict(schedule())
    require(raw.keys() == expected.keys(), "Incomplete schedule " + str(sorted(raw.keys() ^ expected.keys())[:5]))
    rejected = exclusions(raw, early_marks)
    batches = defaultdict(dict)
    rows = []
    for label, spec in expected.items():
        r = raw[label]
        if label in rejected:
            continue
        validate_trace(label, r, spec)
        rows.append(contact(label, r))
        if label.startswith(("prism/", "class/", "form/")):
            key, setting = label.rsplit("/", 1)
            batches[key][setting] = r
    contrasts = [dict(group=label.split("/")[0], **hp_contrast(arms)) for label, arms in batches.items()]
    return rows, contrasts, rejected


def analyze(folder):
    files, info, raw = private_study.load_capture(folder, "scaling")
    config(files, replay=True)
    require(raw.keys() == {"contacts", "stages", "gates"}, "Missing measured awakening stages")
    stages, checks = stage_table(raw["stages"], raw["gates"])
    contacts, contrasts, excluded = validate(
        raw["contacts"], early_marks=files["Scaling/40_marks.lua"] == EARLY_MARK_DRIVER)
    pulses = [pulse_summary(k, r) for k, r in sorted(raw["contacts"].items())
              if k.startswith(("mark/poison/", "mark/ruin/"))]
    exposed = [r for r in contrasts if r["inputs"] and r["aligned"]]
    observed = {(r["unit"], k) for r in contrasts if r["group"] == "prism"
                for k in r["shared_queries"].split()}
    info.update(eligible_for_clear=False, count=len(contacts),
                captured=len(raw["contacts"]), excluded=excluded,
                groups=dict(Counter(x["case"].split("/")[0] for x in contacts)),
                awakening_rows=len(stages), stage_readings=sum(x["owner_count"] for x in stages),
                stage_checks=checks["checks"], gates=len(raw["gates"]),
                contrasts=len(contrasts), prism_contrasts=sum(r["group"] == "prism" for r in contrasts),
                aligned=sum(r["aligned"] for r in contrasts),
                aligned_with_damage=len(exposed), aligned_equal=sum(r["same_amounts"] for r in exposed),
                queried_prism_pairs=len(observed),
                same_loss=sum(r["exact_hp_loss"] for r in contrasts))
    write(folder / OUTPUTS[0], info)
    write_csv(folder / OUTPUTS[1], contacts)
    write_csv(folder / OUTPUTS[2], contrasts)
    write_csv(folder / OUTPUTS[3], stages)
    write_csv(folder / OUTPUTS[4], pulses)
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--archive", action="store_true")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.replay:
        print(private_study.replay(args.path, analyze, OUTPUTS))
    else:
        print(analyze(args.path))
        if args.archive:
            print(private_study.archive(args.path, analyze, OUTPUTS))
