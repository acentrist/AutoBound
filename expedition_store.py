"""Inspect a still-growing expedition, or preserve and re-audit a completed capture."""
import argparse
import csv
import gzip
import json
import shutil
import tempfile
import battle_clock
from pathlib import Path

from expedition import HERE, Review, catalog_for, digest, fixed_clock, inspect, parse_line, read_lines, require

# Never include a loader, save, executable, Steam log or crash report.
INPUTS = ("files.json", "mods/results.jsonl", "mods/Catalog/observe.lua",
          "mods/tables.tsv", "mods/waves.jsonl")
BOOT = "mods/Catalog/lovely.toml"
TABLES = ("waves.csv", "report.json")
CHECKS = ("expedition.py", "expedition_ledger.py", "expedition_store.py", "battle_clock.py", "analyze.py", "measure.py", "road.py",
          "rules.py", "journey.py", "budget.py", "draws.py", "formations.py", "offers.py",
          "comeback.py", "transactions.py", "settlement.py")


def load(file):
    return parse_line(file.read_text(encoding="utf-8"))


def write(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def fingerprint(files):
    return {relative: digest(HERE / relative) for relative in files}


def throughput(t, elapsed, target=100):
    """Keep host throughput separate from the game's own fast-forward multiplier."""
    if not elapsed or not t["combat"] or not t["ticks"]:
        return None
    require(target > 0 and elapsed >= t["combat"] > 0 and t["duration"] >= 0, "Invalid clock budget")
    other = elapsed - t["combat"]
    room = t["duration"] / target - other
    return dict(elapsed_s=round(elapsed,3), battle_s=round(t["duration"],3),
                combat_wall_s=round(t["combat"],3), spin_wall_s=round(t["spin"],3),
                other_wall_s=round(other-t["spin"],3), combat_pct=round(t["combat"]*100/elapsed,3),
                total_x=round(t["duration"]/elapsed,3), combat_x=round(t["duration"]/t["combat"],3),
                ticks_per_second=round(t["ticks"]/t["combat"],1),
                required_ticks_per_second=round(t["ticks"]/room,1) if room>0 else None, target_x=target)


def summary(check, status, elapsed):
    last = check.rows[-1] if check.rows else {}
    t = dict(check.time, duration=check.totals["simulated"], ticks=check.totals["ticks"])
    return dict(run=check.index, policy=check.config["policy"], label=check.config["label"],
                status=status, waves=len(check.rows), hp=last.get("hp"), first_hit=check.first_hit,
                wins=check.totals["wins"], hero=last.get("phantom"), seraph=last.get("seraph"),
                overlord=last.get("overlord"), followers=last.get("followers"),
                effective_follower_pct=round(last.get("follower_share", 0) * 100, 2),
                first_gate_majority=check.first.get("follower_gate"),
                hammer=dict(check.stops), checks=check.c.report()["checks"], failed=check.c.report()["failed"],
                throughput=throughput(t,elapsed) if check.rows else None)


def progress(folder):
    """Read the flushed prefix, without certifying a clear before the final envelope exists."""
    stage = Path(folder) / "capture"
    files = load(stage / "files.json")
    require(files["study"] in ("expedition", "sprint"), "Missing wave study")
    marked = battle_clock.control(files)
    catalog = catalog_for(files)
    active, prev = None, None
    last_at = 0
    rows = []
    for event in read_lines(stage / "mods/waves.jsonl", tail=True):
        kind, index, v = event["kind"], event["run"], event["value"]
        require(index == len(rows) + 1, "Unexpected attempt order")
        if kind == "reference":
            prev = v
        elif kind == "begin":
            require(active is None, "Overlapping attempts")
            active = Review(index, v, catalog, prev)
        elif kind == "first_hit":
            active.signal = v
        elif kind == "wave":
            if files["study"] == "expedition":
                fixed_clock(v, instrumented=marked, credit_actors=battle_clock.CREDIT_SOURCE in files)
            active.wave(v)
            last_at = event["at"]
        elif kind == "end":
            if not active:
                require("error" in v, "Missing initialization")
                rows.append(dict(run=index, status="unresolved", waves=0))
            else:
                rows.append(summary(active, "unresolved" if "error" in v else "finished",last_at))
            active, prev = None, None
            last_at = 0
        elif kind != "partial":
            raise ValueError("Unknown record " + kind)
    if active:
        rows.append(summary(active, "prefix",last_at))
    if files["study"] == "sprint":
        for row in rows:
            row.update(experimental=True, clock=files["clock"], eligible_for_clear=False)
    return rows


def compressed(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as raw, dest.open("wb") as binary:
        with gzip.GzipFile(filename="", mode="wb", fileobj=binary, mtime=0, compresslevel=6) as out:
            shutil.copyfileobj(raw, out, 1024 * 1024)


def packed(relative):
    return "raw/" + relative + ".gz"


def verify_inputs(path, manifest):
    inputs = INPUTS if manifest["schema"] == 1 else INPUTS + (BOOT,)
    require(manifest["schema"] in (1,2) and set(manifest["inputs"]) == set(inputs), "Archive schema changed")
    for name in inputs:
        require(digest(path / packed(name)) == manifest["inputs"][name]["gzip"], "Compressed input changed " + name)
    with gzip.open(path / packed("files.json"), "rt", encoding="utf8") as f:
        files = parse_line(f.read())
    require(("boot_guard" in files) == (manifest["schema"] == 2), "Incomplete launch guard archive")
    if manifest["schema"] == 2:
        require(manifest["inputs"][BOOT]["sha256"] == files["lovely.toml"], "Changed boot manifest")
    require(set(manifest["tables"]) == set(TABLES), "Missing summary")
    for name in TABLES:
        require(digest(path / name) == manifest["tables"][name], "Output changed " + name)


def unpack(path, temp):
    manifest = load(path / "manifest.json")
    verify_inputs(path, manifest)
    for relative in manifest["inputs"]:
        dest = temp / "capture" / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(path / packed(relative), "rb") as src, dest.open("wb") as out:
            shutil.copyfileobj(src, out, 1024 * 1024)
        require(digest(dest) == manifest["inputs"][relative]["sha256"], "Raw input changed " + relative)
    return manifest


def replay(path):
    path = Path(path)
    with tempfile.TemporaryDirectory() as work:
        temp = Path(work)
        manifest = unpack(path, temp)
        report = inspect(temp, allow_unresolved=True, quiet=True)
        for name in TABLES:
            require((temp / name).read_bytes() == (path / name).read_bytes(), "Reanalysis changed " + name)
        require(report["stream"] == manifest["stream"] and report["build"] == manifest["build"],
                "Wrong archive identity")
    return report


def save(src, root):
    src = Path(src)
    report = inspect(src, allow_unresolved=True, quiet=True)
    target = Path(root) / ("expedition-" + report["build"] + "-" + report["stream"][:12])
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        require(replay(target) == report, "Conflicting version of an expedition")
        return target
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".building-") as staging:
        dest = Path(staging) / target.name
        inputs = {}
        files = load(src / "capture/files.json")
        schema = 2 if "boot_guard" in files else 1
        for rel in INPUTS + ((BOOT,) if schema == 2 else ()):
            original, gz = src / "capture" / rel, dest / packed(rel)
            compressed(original, gz)
            inputs[rel] = dict(gzip=digest(gz), sha256=digest(original))
        for name in TABLES:
            shutil.copyfile(src / name, dest / name)
        write(dest / "manifest.json", dict(schema=schema, inputs=inputs, tables={n: digest(dest/n) for n in TABLES},
                analyzer=fingerprint(CHECKS), stream=report["stream"], build=report["build"]))
        require(replay(dest) == report, "New archive replay failed")
        dest.rename(target)
    return target


def panel_rows(archive):
    """Join attempts by frozen source and run, including zero-wave unresolved attempts."""
    info = load(archive / "manifest.json")
    verify_inputs(archive, info)
    report = load(archive / "report.json")
    with (archive / "waves.csv").open(encoding="utf-8", newline="") as f:
        reader = list(csv.DictReader(f))
    for i, run in enumerate(report["runs"], 1):
        cfg, first = run["config"], run.get("first", {})
        waves = [w for w in reader if int(w["run"]) == i]
        require(len(waves) == run["waves"], "Truncated wave table")
        loss = run.get("firstHit", {}).get("wave")
        important = {f"w{n}": "won" if len(waves) >= n and waves[n-1]["victory"] == "True" else
                     "lost" if len(waves) >= n else "unobserved" for n in (10, 30, 50, 100, 200, 500, 1000)}
        yield dict(archive=archive.name, run=i, policy=cfg["policy"], label=cfg["label"],
                   revision=report["revision"], build=report["build"], horizon=cfg["waves"],
                   status=run["outcome"], last=run["waves"], wins=run.get("totals", {}).get("wins", 0),
                   first_hit=loss, first_hammer=first.get("hammer"), first_phantom=first.get("W09"), first_seraph=first.get("A09"),
                   first_prism_d=first.get("prism_D"), first_recruit=first.get("recruit"),
                   first_cap_change=first.get("replacement_at_cap"), first_majority=first.get("majority"),
                   first_majority_gate=first.get("follower_gate"), continuous=run["continuous_clear"],
                   clean=run["clean_clear"], all_won=run["all_waves_won"],
                   checks=run["audit"]["checks"], failed=run["audit"]["failed"],
                   seconds=round(run["elapsed"], 3), **important)


def index(root):
    root = Path(root)
    archives = sorted(p for p in root.glob("expedition-*-*") if p.is_dir())
    rows = [row for path in archives for row in panel_rows(path)]
    require(rows, "No archived attempts")
    with (root / "attempts.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--archive", type=Path, nargs="+")
    action.add_argument("--replay", type=Path, nargs="+")
    action.add_argument("--progress", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.archive:
        if not args.out:
            cli.error("--archive requires --out")
        for src in args.archive:
            print(src.name, save(src, args.out))
        print(index(args.out), "attempts")
    elif args.replay:
        for item in args.replay:
            entries = [item] if (item/"manifest.json").is_file() else sorted(item.glob("expedition-*-*"))
            require(entries, "No expedition archives found")
            for path in entries:
                r = replay(path)
                print(path.name, len(r["runs"]), "runs,", sum(s["waves"] for s in r["runs"]), "waves")
    else:
        print(json.dumps(progress(args.progress), indent=2))


if __name__ == "__main__":
    main()
