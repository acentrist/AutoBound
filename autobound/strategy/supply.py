"""Assess the five-Prism material budget against detached, connected W1 starts."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import tempfile
from collections import Counter
from pathlib import Path
from statistics import median

from autobound.catalog import analyze, measure, query
from autobound.catalog.analyze import require
from autobound.core.records import finite, reject, unique
from autobound.core.validation import Checks
from autobound.mechanics import rules
from autobound.mechanics.journey import road
from autobound.strategy import bans, bridge
from autobound.strategy.provenance import same_snapshot
from autobound.workspace import source_file

ARCHIVE = {
    "stream": "58d826179c22a00c03150bc0f585b0f801ecbcbde82b730a8883376ecf54b0d2",
    "catalog": "d6a9d4c9e79264303b62749e424c71a8f2debe4ce71ce4e6eb216fd43ae9d042",
    "program": "0e05f213277b7581dd9fd928196e4f1a4acc07a7bd29240e4a2de45345310efa",
    "series": "ea6a63f69e792fbd33ea6e85039361556138efe088c4da9ff1adea33f6af7617",
    "journey": "bc6726c20426058e4d1d9bccc2f8177ec6a1f0bc73971c8ca55d0c4b60ead150",
}
SEEDS = (137, 563)
BILL = {
    "A_prism": 1,
    "D_prism": 3,
    "W_prism": 1,
    "A_advanced": 42,
    "W_legendary": 7,
    "D_rare": 5,
    "D_normal": 5,
    "M_normal": 4,
    "H_normal": 33,
}
SIGNS = {
    "A_prism": "timeless",
    "D_prism": "overlord",
    "W_prism": "majesty",
    "A_advanced": "blind",
    "W_legendary": "earthquake",
    "D_rare": "execute",
    "D_normal": "relentless",
    "M_normal": "transfer",
    "H_normal": "overdrive",
}
CORES = {"04", "07", "12", "15"}


def tag(u):
    return u["symbol"] + "_" + u["grade"]


def handoff(u, signatures):
    """Model a signature transfer to a recipient with an open slot. No grade conversion."""
    grades = {name: grade for group in signatures.values() for grade, name in group.items()}
    levels = [i["level"] for i in u["imprints"]]
    held = [grades[i["id"]] for i in u["imprints"]]
    lunchbox = next((int(t["value"]) for t in u["traits"] if t["id"] == "12"), 0)
    return {
        "body_id": u["id"],
        "level": u["level"],
        "owner": u.get("owner"),
        "signature": signatures[u["symbol"]][u["grade"]],
        "from_level": u["level"] // 3,
        "from_imprints": rules.inherit_value(levels, held),
        "lunchbox": lunchbox,
        "projected_gain": rules.absorb_gain(u["level"], levels, lunchbox, held_grades=held),
    }


def capacity(c):
    """Optimistic exact bodies only. Ignore admission, chronology, transfer choices and H level conversions."""
    return {
        "one_elf_with_both": int(c["A_advanced"] >= 2 and c["W_legendary"] >= 1),
        "blind5_quake1_pairs": min(7, c["A_advanced"] // 6, c["W_legendary"]),
        "five_prisms": int(all(c[k] >= BILL[k] for k in ("A_prism", "D_prism", "W_prism"))),
        "all_101": int(all(c[k] >= n for k, n in BILL.items())),
    }


def divergence(a, b):
    """Distinguish the first observed difference from changes later on the path."""
    require(b["opts"] == dict(a["opts"], split=31) and "split" not in a["opts"], "Focus rule changed")
    for x, y in zip(a["rows"], b["rows"]):
        if x == y:
            continue
        result = {
            "wave": x["wave"],
            "same_spin_records": x["spins"] == y["spins"],
            "same_open": x["open"] == y["open"],
        }
        for j, (s, t) in enumerate(zip(x["steps"], y["steps"]), 1):
            if s == t:
                continue
            result["first_different_step"] = j
            if s["kind"] == t["kind"] == "intake":
                for role, step in (("focused", s), ("split", t)):
                    result[role] = {
                        "victim": step["victim"]["id"],
                        "recipient": step["before"]["id"],
                        "level_before": step["before"]["level"],
                        "level_after": step["after"]["level"],
                    }
            break
        return result
    return None


def screening(row, nxt, window, limit):
    """Find conditional retargeting points on the observed W route. Never assign them a payout."""
    if not (
        window["position"] == 1
        and window["target"] == "W"
        and window["attributed"]
        and window["doubled"]
        and CORES <= set(window["held"])
        and window["named_ban"]
        and any(u.get("owner") == "W09" and u["grade"] == "prism" for u in row["field"])
    ):
        return
    spin = nxt["spins"][0]
    require(
        spin["ok"]
        and nxt["wave"] == window["wave"] == row["wave"] + 1
        and spin["before"]["coins"] - spin["balance"] == window["paid"],
        "Target payment mismatch",
    )
    for step in row["steps"]:
        if step["kind"] != "intake" or step["phase"] != "field":
            continue
        u = step["victim"]
        sym = u["symbol"]
        if sym not in ("A", "D") or u["level"] != 1 or u["grade"] != "normal":
            continue
        extra = 1 + sum(t["id"] == "32" for t in u["traits"])
        if row["pre"]["slots"] + extra > limit:
            continue
        grid = spin["grid"]
        alternatives = sorted(set(grid) - {sym, "J"})
        yield {
            "hold_wave": row["wave"],
            "spin_wave": nxt["wave"],
            "symbol": sym,
            "donor_id": u["id"],
            "donor_action": step["action"],
            "recipient": step["before"]["id"],
            "extra_slots": extra,
            "observed_slots": row["pre"]["slots"],
            "limit": limit,
            "grid": grid,
            "visible": sym in grid,
            "can_name_other": bool(alternatives),
            "candidate": bool(sym in grid and alternatives),
            "gold": spin["before"]["coins"],
            "paid_for_W": window["paid"],
            "actual_W_donor": window["origin"],
            "actual_ban": window["named_ban"],
            "actual_cores": " ".join(window["held"]),
        }


def track(key, run, sample, windows):
    require(
        sample["fixture"] == "from_start"
        and run["initial"]["count"] == 0
        and run["rows"][0]["wave"] == 1,
        "Expected a W1 start without grants",
    )
    c = Counter()
    admitted = []
    trace = []
    choices = []
    seen = set()
    for ix, (r, w) in enumerate(zip(run["rows"], windows, strict=True)):
        require(r["wave"] == w["wave"] == ix + 1, "Discontinuous wave")
        for src, u in road.acquired(r):
            require(u["id"] not in seen, "Duplicate body ID")
            seen.add(u["id"])
            c[tag(u)] += 1
            admitted.append(
                {"run": key, "wave": r["wave"], "source": src, "body_id": u["id"], "grade": tag(u)}
            )
        peak = max(r["field"], key=lambda a: a["level"], default={})
        own = w["attributed"] and w["doubled"]
        fresh = False
        if own:
            spin = r["spins"][w["position"] - 1]
            fresh = any(
                u["symbol"] == w["target"] and u["grade"] != "prism" and u["level"] == 1
                for u in spin["joined"]
            )
        trace.append(
            dict(
                run=key,
                wave=r["wave"],
                won=r["event"]["victory"],
                hp=r["close"]["hp"],
                slots=r["pre"]["slots"],
                target=w["target"],
                seal_from_reserve=w["attributed"],
                x2_from_reserve=own,
                new_matching_lv1_at_x2=fresh,
                reserve_after=r.get("reserve"),
                top_id=peak.get("id"),
                top_form=peak.get("owner"),
                top_grade=peak.get("grade"),
                top_level=peak.get("level", 0),
                has_phantom=any(u.get("owner") == "W09" for u in r["field"]),
                **{k: c[k] for k in BILL},
                **capacity(c),
            )
        )
        if ix and run["name"] == "focus":
            choices.extend(
                dict(run=key, **opt) for opt in screening(run["rows"][ix - 1], r, w, run["limit"])
            )
    require(sum(c.values()) == sample["received"] == len(seen), "Invalid total")
    final = trace[-1]
    result = dict(
        run=key,
        last=sample["last"],
        terminal=sample["terminal"],
        wins=sample["wins"],
        hp=sample["hp"],
        spins=sample["spins"],
        received=sample["received"],
        prisms=sample["new_prism"],
        first_prism=sample["reached"]["new_prism"],
        first_phantom=next((r["wave"] for r in trace if r["has_phantom"]), None),
        max_slots=sample["peak"]["slots"],
        last_form=final["top_form"],
        last_level=final["top_level"],
        seal_from_reserve=sum(x["seal_from_reserve"] for x in trace),
        x2_from_reserve=sum(x["x2_from_reserve"] for x in trace),
        new_matching_lv1_at_x2=sum(x["new_matching_lv1_at_x2"] for x in trace),
        **{k: c[k] for k in BILL},
        **capacity(c),
    )
    return result, trace, admitted, choices


def load_archive(raw, folder):
    require(hashlib.sha256(raw).hexdigest() == ARCHIVE["stream"], "Unexpected W1 stream")
    info, catalog = measure.load_catalog(folder)
    require(
        info["steam_build"] == "27477013"
        and info["sha256"] == ARCHIVE["catalog"]
        and info["files"]["observe.lua"] == ARCHIVE["program"]
        and analyze.digest(source_file("Lab/98_series.lua")) == ARCHIVE["series"]
        and analyze.digest(source_file("Lab/98_journey.lua")) == ARCHIVE["journey"]
        and analyze.digest(source_file("analyze.py")) == info["parser_sha256"],
        "Changed W1 input or collector",
    )
    rows = {}
    for line in raw.splitlines():
        r = json.loads(
            line.decode("utf8"),
            object_pairs_hook=unique,
            parse_float=finite,
            parse_constant=reject,
        )
        require(set(r) == {"data", "name"} and r["name"] not in rows, "Unexpected W1 record")
        rows[r["name"]] = r["data"]
    require(
        list(rows) == ["meta", "road", "trios", "zones", "done"] and rows["done"] == {"count": 3},
        "Incomplete W1 capture",
    )
    require(
        rows["meta"]
        == {
            "schema": 2,
            "stage": 1,
            "catalog_sha256": info["sha256"],
            "hotfix": info["hotfix"],
            "love": info["love"],
            "luajit": info["lua"],
            "version": info["version"],
        },
        "Wrong W1 catalog",
    )
    return info, catalog, rows["road"]


def evaluate(runs, catalog, seeds):
    require(
        all(catalog["signature_queries"][k[0]][k[2:]] == v for k, v in SIGNS.items()),
        "Recipe signatures changed",
    )
    d = {"road": runs}
    road.normalize(d)
    audit = Checks()
    road.validate(audit, d, catalog, seeds=seeds)
    audited = audit.report()
    require(audited["failed"] == 0, f"Review W1 changes {audited['examples'][:2]}")
    comparison = {str(n): divergence(runs[f"focus/{n}"], runs[f"mixed/{n}"]) for n in seeds}
    paths = []
    wave_rows = []
    receipts = []
    choices = []
    for key, s in sorted(d["road_samples"].items()):
        if s["fixture"] != "from_start":
            continue
        result, trace, incoming, screen = track(key, runs[key], s, d["target_windows"][key])
        paths.append(result)
        wave_rows.extend(trace)
        receipts.extend(incoming)
        choices.extend(screen)
    require(len(paths) == len(seeds) * len(road.POLICIES), "Wrong start count")
    profiles = {}
    alternatives = {}
    ban_rows = []
    staging = {}
    transfers = []
    for label in seeds:
        key = f"focus/{label}"
        alternatives[key], bans_by_wave = bans.audit(
            runs[key], d["target_windows"][key], catalog["constants"]["slot"]["symbolWeights"]
        )
        ban_rows.extend({"run": key, **r} for r in bans_by_wave)
        staging[key], ordered = bridge.allocate(runs[key], catalog)
        transfers.extend({"run": key, **r} for r in ordered)
        field = runs[key]["rows"][-1]["field"]
        if field:
            profiles[key] = handoff(max(field, key=lambda u: u["level"]), catalog["signature_queries"])
    summary = {
        "scope": "Stage 1, map 44, full research, observed receipts before consumption. Shared labels. Controls excluded.",
        "limit": "Better allocation cannot add a missing body to a fixed stream. Altered play changes the stream.",
        "screen": "The visible grid, free space, actual W reserve, W X2 payment and planned off-target ban identify possible branch points. No retargeted outcome is observed.",
        "policy_count": len(road.POLICIES),
        "seed_labels": list(seeds),
        "starts": len(paths),
        "horizon": road.HORIZON,
        "waves": len(wave_rows),
        "spins": sum(p["spins"] for p in paths),
        "unique_within_path": sum(p["received"] for p in paths),
        "surviving_at_horizon": [p["run"] for p in paths if not p["terminal"]],
        "exact_demand": {
            k: {
                "need": v,
                "median": median(p[k] for p in paths),
                "maximum": max(p[k] for p in paths),
                "paths_meeting": sum(p[k] >= v for p in paths),
            }
            for k, v in BILL.items()
        },
        "meeting_combined_requirements": {
            k: sum(p[k] >= n for p in paths)
            for k, n in (
                ("one_elf_with_both", 1),
                ("blind5_quake1_pairs", 1),
                ("five_prisms", 1),
                ("all_101", 1),
            )
        },
        "first_difference": comparison,
        "six_archer_budget": staging,
        "equal_weight_bans": alternatives,
        "last_focus_leader_if_absorbed": profiles,
        "highest_observed_donor_level": max(
            (
                step["victim"]["level"]
                for p in paths
                for r in runs[p["run"]]["rows"]
                for step in r["steps"]
                if step["kind"] == "intake"
            ),
            default=0,
        ),
        "normal_options": {
            f"focus/{n}": {
                sym: sorted(
                    {
                        opt["spin_wave"]
                        for opt in choices
                        if opt["run"] == f"focus/{n}" and opt["symbol"] == sym and opt["candidate"]
                    }
                )
                for sym in ("A", "D")
            }
            for n in seeds
        },
        "prism_symbols": dict(
            sorted(Counter(u["grade"][0] for u in receipts if u["grade"].endswith("_prism")).items())
        ),
    }
    return (
        audited,
        summary,
        {
            "paths": paths,
            "waves": wave_rows,
            "receipts": receipts,
            "options": choices,
            "archers": transfers,
            "bans": ban_rows,
        },
    )


def write_reports(dest, meta, report):
    audit, summary, tables = report
    analyze.write(dest / "audit.json", audit)
    analyze.write(dest / "summary.json", summary)
    for name, rows in tables.items():
        with (dest / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
            if rows:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    meta["analyzer"] = {
        file: analyze.digest(source_file(file))
        for file in (
            "supply.py",
            "bans.py",
            "bridge.py",
            "road.py",
            "journey.py",
            "seal.py",
            "draws.py",
            "measure.py",
            "analyze.py",
            "rules.py",
            "query.py",
        )
    }
    meta["hashes"] = {p.name: analyze.digest(p) for p in sorted(dest.iterdir()) if p.is_file()}
    analyze.write(dest / "manifest.json", meta)


def generate(*, archive=None, snapshot=None, out=None, verify=False):
    require((archive is None) != (snapshot is None), "Choose one accepted source")
    raw = None
    if archive:
        opener = gzip.open if archive.suffix == ".gz" else open
        with opener(archive, "rb") as f:
            raw = f.read(48 * 1024 * 1024 + 1)
        sha = hashlib.sha256(raw).hexdigest()
        folder = out / ("build-27477013-" + ARCHIVE["catalog"][:12])
        info, catalog, runs = load_archive(raw, folder)
        seeds = SEEDS
    else:
        lib = query.Library(snapshot).verify()
        folder = lib.catalog
        info, catalog = measure.load_catalog(folder)
        runs = lib.load("lab", "road")
        sha = lib.meta["raw_sha256"]
        seeds = road.SEEDS
    report = evaluate(runs, catalog, seeds)
    meta = {
        "schema": 1,
        "study": "supply",
        "raw_sha256": sha,
        "build": info["steam_build"],
        "catalog": folder.name,
        "catalog_manifest": analyze.digest(folder / "manifest.json"),
        "source": snapshot.name if snapshot else "archived_two_label_panel",
        "historical_harness": bool(archive),
        "program": info["files"].get("combined.lua", info["files"]["observe.lua"]),
    }
    name = f"supply-{meta['build']}-{sha[:12]}"
    dest = out / name
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out, prefix=".building-") as t:
        stage = Path(t) / name
        stage.mkdir()
        write_reports(stage, meta, report)
        if verify or dest.exists():
            require(
                same_snapshot(analyze.read(dest / "manifest.json"), meta)
                and all(analyze.digest(dest / p) == h for p, h in meta["hashes"].items()),
                "W1 replay changed",
            )
            if raw is not None:
                with gzip.open(dest / "raw/results.jsonl.gz", "rb") as f:
                    require(f.read(len(raw) + 1) == raw, "Changed historical W1 archive")
        else:
            if raw is not None:
                (stage / "raw").mkdir()
                (stage / "raw/results.jsonl.gz").write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))
            stage.rename(dest)
    return dest


def replay(path):
    dest = generate(archive=path / "raw/results.jsonl.gz", out=path.parent, verify=True)
    require(dest == path, "Unexpected W1 directory")
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    opt = parser.add_mutually_exclusive_group(required=True)
    opt.add_argument("--replay", type=Path, help="Check the included W1 reference")
    opt.add_argument(
        "--archive", type=Path, help="Import the original two-label stream beside its catalog"
    )
    opt.add_argument(
        "--snapshot", type=Path, help="Recompute with an accepted complete mechanics snapshot"
    )
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.replay:
        dest = replay(args.replay)
    else:
        if not args.out:
            parser.error("Supply --out for a new report")
        dest = generate(archive=args.archive, snapshot=args.snapshot, out=args.out)
    print(dest)
    print(analyze.read(dest / "audit.json")["checks"], "W1 checks passed")


if __name__ == "__main__":
    main()
