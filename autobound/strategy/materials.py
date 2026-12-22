"""Replay Golden Lever deliveries and estimate Stage 1 donor grades on known boards."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import re
import tempfile
from collections import defaultdict
from pathlib import Path

from autobound.catalog import analyze, measure
from autobound.catalog.analyze import require
from autobound.core.records import finite, reject, unique
from autobound.core.validation import Checks
from autobound.mechanics import rules
from autobound.mechanics.slots import settlement
from autobound.strategy.provenance import same_snapshot
from autobound.workspace import source_file

# The first measurement used an earlier, two-panel harness. Keep its provenance distinct.
ARCHIVE = {
    "stream": "435d2457afbb840ccf8f2fdf86eb80177d2ed7b26c324facb5cc023a2a182412",
    "catalog": "6f2c5c011d6241433a9c827c96f81c9ea8849679c6a6662d9680017fe02a6029",
    "program": "c4904bdc53beb22250ed3a292b62d0055b2b1f5bf65e454a866b424d5723ea55",
    "suite": "1ef4321aeffde25374a86a736554d1fd2aa484e5a387a6c20b6398a9d04edc93",
}
SELECT = b"suites={golden_delivery=assert(suites.golden_delivery),hammer_time=assert(suites.hammer_time)}"
BOARDS = {"A": "AAAWMDHSW", "D": "DDDWMAHSW", "W": "WWWAMDHAS"}
GOALS = (("A", "advanced"), ("W", "legendary"), ("D", "rare"), ("D", "prism"))


def distribution(board, cell, symbol, grade, rare, legend, copies=2, grin=False):
    """Carry both pity counters through the standard payout lines, excluding bonus grants."""
    require(
        0 <= rare <= legend and grade in settlement.LEVELS and symbol in "WASMDH" and len(symbol) == 1,
        "Invalid target or counters",
    )
    states = {(rare, legend, 0): 1.0}
    for step in settlement.steps(board, cell, copies, grin):
        next_states = defaultdict(float)
        for (r, l, n), weight in states.items():
            if step["symbol"] == "Joker":
                rolls = (("special", 1.0),)
            elif step["forced"]:
                rolls = (("prism", 1.0),)
            else:
                rolls = settlement.rarity_outcomes(r, l, step["golden"], step["grin"])
            for result, mass in rolls:
                hit = int(result == grade and step["symbol"] == symbol)
                next_states[(*settlement.advance(r, l, result), n + hit)] += weight * mass
        states = next_states
    odds = defaultdict(float)
    for (_, _, n), mass in states.items():
        odds[n] += mass
    require(
        math.isclose(math.fsum(odds.values()), 1.0, abs_tol=1e-12, rel_tol=0.0),
        "Missing probability mass",
    )
    return dict(sorted(odds.items()))


def scenario(board, cell, symbol, grade, r, l, copies=2, grin=False):
    odds = distribution(board, cell, symbol, grade, r, l, copies, grin)
    # Normalize once, after the distribution's mass check, so guaranteed events report exactly 1.
    total = math.fsum(odds.values())
    return {
        "board": board,
        "final_golden_cell": cell,
        "copies": copies,
        "grin": grin,
        "symbol": symbol,
        "grade": grade,
        "rare_counter": r,
        "legendary_counter": l,
        "one_or_more": math.fsum(v for k, v in odds.items() if k >= 1) / total,
        "three_or_more": math.fsum(v for k, v in odds.items() if k >= 3) / total,
        "expected": math.fsum(n * v for n, v in odds.items()) / total,
    }


def examples():
    lines = []
    for sym, grade in GOALS:
        for r, l in ((0, 0), (26, 26), (0, 75)):
            for cell in (None, 1):
                lines.append(scenario(BOARDS[sym], cell, sym, grade, r, l))
    # Bound the effect of the final position on one paid jackpot. No assumption about cell weights.
    for sym, grade in (("A", "advanced"), ("W", "legendary"), ("D", "prism")):
        for r, l in ((0, 0), (0, 75)):
            for cell in (None, *range(1, 10)):
                lines.append(scenario(sym * 9, cell, sym, grade, r, l))
    return lines


def crosses():
    decisions = []
    for sym, grade, axis, limit in (("W", "legendary", "legendary", 75), ("D", "rare", "both", 37)):
        for i in range(limit + 1):
            rare = i if axis == "both" else 0
            plain, gold = [
                scenario(BOARDS[sym], cell, sym, grade, rare, i)["one_or_more"] for cell in (None, 1)
            ]
            if plain > gold:
                decisions.append(
                    {
                        "symbol": sym,
                        "grade": grade,
                        "axis": axis,
                        "first_plain_ahead": i,
                        "plain": plain,
                        "golden": gold,
                    }
                )
                break
    return decisions


def verify_rules(catalog):
    table = catalog["constants"]
    grade = table["unitGrades"]
    require(
        tuple(grade["order"]) == settlement.LEVELS
        and all(math.isclose(v, grade["probabilities"][k]) for k, v in rules.BASE_GRADE.items()),
        "Base grades changed",
    )
    require(
        table["hiddenLuck"]["grade"]
        == {
            "legendary": {"start": [80, 70, 60], "step": 0.005},
            "rare": {"start": 20, "step": 0.02, "cap": 0.4},
        },
        "Pity thresholds changed",
    )
    require(
        all(
            catalog["signature_queries"][sym][grade] == key
            for (sym, grade), key in zip(
                GOALS, ("blind", "earthquake", "execute", "overlord"), strict=True
            )
        ),
        "Imprint mapping changed",
    )
    require(catalog["cores"]["23"]["key"] == "GoldenLever", "Core identity changed")


def program():
    paths = sorted(source_file("Lab").glob("*.lua"))
    require(paths[-1].name == "99_run.lua", "Check Lab source order")
    sections = [p.read_bytes() for p in paths]
    sections.insert(-1, SELECT)
    observer = source_file("Catalog/observe.lua").read_bytes()
    require(observer.count(b"pcall(collect)") == 1, "Observer entry point changed")
    observer = observer.replace(b"pcall(collect)", b"pcall(function() collect(); runLab() end)")
    return hashlib.sha256(
        b"local function runLab()\n" + b"\n".join(sections) + b"\nend\n" + observer
    ).hexdigest()


def panels(raw):
    require(0 < len(raw) <= 16 * 1024 * 1024, "Invalid panel size")
    d = {}
    for line in raw.splitlines():
        v = json.loads(
            line.decode("utf8"),
            object_pairs_hook=unique,
            parse_constant=reject,
            parse_float=finite,
        )
        require(
            isinstance(v, dict)
            and set(v) == {"name", "data"}
            and isinstance(v["name"], str)
            and v["name"] not in d
            and isinstance(v["data"], dict)
            and "error" not in v["data"],
            "Bad materials record",
        )
        d[v["name"]] = v["data"]
    require(
        list(d) == ["meta", "golden_delivery", "hammer_time", "done"] and d.pop("done") == {"count": 2},
        "Missing materials records or unexpected order",
    )
    return d.pop("meta"), d


def evaluate(raw, folder):
    header, d = panels(raw)
    info, catalog = measure.load_catalog(folder)
    require(
        header
        == {
            "schema": 2,
            "stage": 1,
            "catalog_sha256": info["sha256"],
            "version": info["version"],
            "hotfix": info["hotfix"],
            "love": info["love"],
            "luajit": info["lua"],
        }
        and info["parser_sha256"] == analyze.digest(source_file("analyze.py"))
        and folder.name == f"build-{info['steam_build']}-{info['sha256'][:12]}",
        "Mismatched catalog",
    )
    sha = hashlib.sha256(raw).hexdigest()
    files = info["files"]
    suite = analyze.digest(source_file("Lab/98_settlement.lua"))
    archived = "combined.lua" not in files
    if archived:
        require(
            sha == ARCHIVE["stream"]
            and info["sha256"] == ARCHIVE["catalog"]
            and files["observe.lua"] == ARCHIVE["program"]
            and suite == ARCHIVE["suite"]
            and info["steam_build"] == "27477013",
            "Inconsistent historical capture",
        )
    else:
        require(
            files["combined.lua"] == program() and files["Lab/98_settlement.lua"] == suite,
            "Different material collector revision",
        )
    meta = {
        "schema": 1,
        "study": "materials",
        "raw_sha256": sha,
        "catalog": folder.name,
        "build": info["steam_build"],
        "runtime": header,
        "historical_harness": archived,
        "program": files["observe.lua"] if archived else files["combined.lua"],
        "catalog_manifest": analyze.digest(folder / "manifest.json"),
        "analyzer": {
            k: analyze.digest(source_file(k))
            for k in (
                "materials.py",
                "settlement.py",
                "rules.py",
                "measure.py",
                "analyze.py",
                "Lab/98_settlement.lua",
            )
        },
    }
    verify_rules(catalog)
    settlement.normalize(d)
    checks = Checks()
    settlement.validate(checks, d)
    audit = checks.report()
    require(
        not audit["failed"], f"Check settlement changes before estimating grades: {audit['examples'][:2]}"
    )
    audit.update(
        boards=len(d["golden_delivery"]),
        reel_stops=len(d["hammer_time"]),
        recipients=sum(len(v["records"]) for v in d["golden_grants"].values()),
    )
    stones = []
    for key, s in sorted(catalog["stones"].items()):
        odds = {**s["probs"], "special": s.get("special", 0)}
        require(all(0 <= p <= 1 for p in odds.values()), "Invalid stone weight")
        require(math.isclose(math.fsum(odds.values()), 1.0), "Check stone grade weights")
        stones.append(
            {"id": key, "name": s["name_en"], "stone_grade": s["grade"], "listed_grade_weights": odds}
        )
    report = {
        "scope": "Conditional on a known board, final cell, fresh lines and full research. Two base grants per line. Skip bonus grants. No Joker's Grin in the table. Stone weights exclude symbol and access.",
        "counters": "Read units since Rare or better and units since Legendary or better immediately before delivery. Update after each body.",
        "crossovers": crosses(),
        "stones": stones,
    }
    return meta, audit, report, examples()


def read_snapshot(folder):
    meta = analyze.read(folder / "manifest.json")
    require(
        meta["study"] == "materials"
        and meta["schema"] == 1
        and re.fullmatch(r"build-[0-9]+-[0-9a-f]{12}", meta["catalog"]),
        "Wrong materials snapshot",
    )
    require(
        set(meta["hashes"]) == {"audit.json", "materials.json", "grades.csv"}
        and all(analyze.digest(folder / key) == digest for key, digest in meta["hashes"].items()),
        "Changed materials output",
    )
    return meta


def publish(stream, catalog, out, previous=None, verify=False):
    opener = gzip.open if stream.suffix == ".gz" else open
    with opener(stream, "rb") as handle:
        raw = handle.read(16 * 1024 * 1024 + 1)
    meta, audit, report, rows = evaluate(raw, catalog)
    name = f"materials-{meta['build']}-{meta['raw_sha256'][:12]}"
    target = out / name
    change = {"previous": None}
    if previous:
        prior = read_snapshot(previous)
        change = {
            "previous": previous.name,
            "same_build": prior["build"] == meta["build"],
            "same_program": prior["program"] == meta["program"],
            "same_analyzer": prior["analyzer"] == meta["analyzer"],
        }
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".building-", dir=out) as tmp:
        folder = Path(tmp) / name
        (folder / "raw").mkdir(parents=True)
        (folder / "raw/results.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
        analyze.write(folder / "audit.json", audit)
        analyze.write(folder / "materials.json", report)
        with (folder / "grades.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        meta["hashes"] = {
            k: analyze.digest(folder / k) for k in ("audit.json", "materials.json", "grades.csv")
        }
        if previous:
            change["changed"] = [k for k in meta["hashes"] if meta["hashes"][k] != prior["hashes"][k]]
        analyze.write(folder / "changes.json", change)
        analyze.write(folder / "manifest.json", meta)
        if verify or target.exists():
            require(target.is_dir() and same_snapshot(read_snapshot(target), meta), "Materials replay changed")
            with gzip.open(target / "raw/results.jsonl.gz", "rb") as f:
                require(f.read(len(raw) + 1) == raw, "Archived stream changed")
        else:
            folder.rename(target)
    return target


def replay(path):
    meta = read_snapshot(path)
    target = publish(
        path / "raw/results.jsonl.gz", path.parent / meta["catalog"], path.parent, verify=True
    )
    require(target == path, "Wrong materials path")
    return target


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stream", type=Path, nargs="?")
    cli.add_argument("--catalog", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--previous", type=Path)
    cli.add_argument("--replay", type=Path)
    cli.add_argument("--board", help="9 cells in row order, using W A S M D H J")
    cli.add_argument("--cell", type=int, help="Final golden position 1 to 9. Omit for a plain board")
    cli.add_argument("--symbol", choices=tuple("WASMDH"))
    cli.add_argument("--grade", choices=settlement.LEVELS)
    cli.add_argument("--rare", type=int, default=0)
    cli.add_argument("--legend", type=int, default=0)
    cli.add_argument("--copies", type=int, choices=(1, 2), default=2)
    cli.add_argument("--grin", action="store_true")
    args = cli.parse_args()
    if args.replay:
        target = replay(args.replay)
    elif args.stream and args.catalog:
        target = publish(args.stream, args.catalog, args.out or args.catalog.parent, args.previous)
    else:
        cli.error("Use --replay FOLDER or supply the stream and --catalog")
    if args.board:
        if not args.symbol or not args.grade:
            cli.error("--board needs --symbol and --grade")
        point = scenario(
            args.board, args.cell, args.symbol, args.grade, args.rare, args.legend, args.copies, args.grin
        )
        print(json.dumps(point, indent=2))
    else:
        print(target)
        print(analyze.read(target / "audit.json"))


if __name__ == "__main__":
    main()
