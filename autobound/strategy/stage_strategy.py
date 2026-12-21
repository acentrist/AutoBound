"""Build or verify a focused Stage 1 strategy snapshot from local Lua observations."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
import tempfile
from pathlib import Path

from autobound.catalog import analyze, measure
from autobound.catalog.analyze import require
from autobound.core.records import finite, reject, unique
from autobound.strategy import balance, gatekeeper, openings, tactics, upgrades
from autobound.strategy.provenance import same_snapshot
from autobound.workspace import source_file

LIMIT = 48 * 1024 * 1024
SUITES = {
    "contacts",
    "bypass",
    "clocks",
    "followers",
    "limits",
    "transfer",
    "single",
    "courier",
    "lean",
    "route",
    "rates",
}
DERIVED = {"teams", "waves", "damage", "recruitment", "control", "scaling", "supply", "audit"}
STUDIES = {
    "strategy": SUITES,
    "openings": {"openings"},
    "tactics": {"pulses", "spread", "funding"},
    "gatekeeper": {"gatekeeper"},
    "upgrades": {"upgrades"},
}
EXTENSIONS = {"openings": openings, "tactics": tactics, "gatekeeper": gatekeeper, "upgrades": upgrades}
OUTPUTS = {"strategy": DERIVED, **{k: v.DERIVED for k, v in EXTENSIONS.items()}}
REPORTS = {
    "strategy": "waves.csv",
    "openings": "openings.csv",
    "tactics": "funding.csv",
    "gatekeeper": "timeline.csv",
    "upgrades": "cohorts.csv",
}
FOLDERS = {
    "strategy": (),
    "openings": ("Opening",),
    "tactics": ("Tactics",),
    "gatekeeper": ("Gatekeeper",),
    "upgrades": ("Upgrades",),
}
RECORDS = set().union(*STUDIES.values(), {"done", "meta"})


def study(suites):
    for key, expected in STUDIES.items():
        if expected == set(suites):
            return key
    raise ValueError("Panel mismatch")


def stream(path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rb") as f:
        raw = f.read(LIMIT + 1)
    require(0 < len(raw) <= LIMIT, "Invalid strategy stream size")
    values = {}
    for line in raw.splitlines():
        row = json.loads(
            line.decode("utf-8"),
            object_pairs_hook=unique,
            parse_constant=reject,
            parse_float=finite,
        )
        require(isinstance(row, dict) and set(row) == {"name", "data"}, "Malformed suite")
        k, v = row["name"], row["data"]
        require(
            isinstance(k, str) and k in RECORDS and k not in values and isinstance(v, dict) and v,
            f"Unexpected or duplicate record {k}",
        )
        require("error" not in v, f"{k} failed with {v.get('error')}")
        values[k] = v
    require(list(values)[:1] == ["meta"] and list(values)[-1:] == ["done"], "Incomplete capture")
    meta = values.pop("meta")
    require(
        meta.get("schema") == 2
        and meta.get("stage") == 1
        and set(meta) == {"schema", "stage", "version", "hotfix", "love", "luajit", "catalog_sha256"},
        "Wrong runtime",
    )
    done = values.pop("done")
    require(done == {"count": len(values)}, "Wrong suite count")
    study(values)
    return raw, meta, values


def combined_digest(code):
    """Reconstruct the measured program in Capture.ps1 source order, without running Lua."""
    lab = sorted(k for k in code if k.startswith("Lab/"))
    common = sorted(k for k in code if k.startswith("Strategy/"))
    other = sorted(set(code) - set(lab) - set(common))
    require(lab[-1] == "Lab/99_run.lua" and common[0] == "Strategy/00_setup.lua", "Bad study assembly")
    prefix = [other.pop(0)] if other[:1] == ["Tactics/00_reuse.lua"] else []
    order = lab[:-1] + prefix + common + other + lab[-1:]
    main = source_file("Catalog/observe.lua").read_bytes()
    require(main.count(b"pcall(collect)") == 1, "Missing collector marker")
    main = main.replace(b"pcall(collect)", b"pcall(function() collect(); runLab() end)")
    sections = b"\n".join(source_file(path).read_bytes() for path in order)
    source = b"local function runLab()\n" + sections + b"\nend\n" + main
    return hashlib.sha256(source).hexdigest()


def results(raw_path, directory):
    raw, meta, panels = stream(raw_path)
    info, catalog = measure.load_catalog(directory)
    require(
        info["sha256"] == meta["catalog_sha256"]
        and info["lua"] == meta["luajit"]
        and all(info[k] == meta[k] for k in ("love", "version", "hotfix")),
        "Crossed Lua captures",
    )
    require(
        info["steam_build"].isdecimal()
        and directory.name == f"build-{info['steam_build']}-{info['sha256'][:12]}",
        "Catalog folder mismatch",
    )
    kind = study(panels)
    folders = ("Lab", "Strategy") + FOLDERS[kind]
    code = {
        f"{name}/{p.name}": analyze.digest(p) for name in folders for p in source_file(name).glob("*.lua")
    }
    recorded = {k: v for k, v in info["files"].items() if k.endswith(".lua") and "/" in k}
    require(code == recorded, "Capture uses a different Lua revision")
    require(combined_digest(code) == info["files"]["combined.lua"], "Different study assembly")
    for name in ("observe.lua", "lovely.toml"):
        require(
            info["files"][name] == analyze.digest(source_file("Catalog") / name), "Collector revision changed"
        )
    require(info["parser_sha256"] == analyze.digest(source_file("analyze.py")), "Catalog parser changed")
    if kind in EXTENSIONS:
        data = EXTENSIONS[kind].normalized(panels.get(kind, panels), catalog)
    else:
        data = balance.normalized(panels, catalog)
        data["audit"] = balance.audit(data)
    require(set(data) == OUTPUTS[kind], "Unexpected output set")
    meta.update(
        strategy_schema=1,
        study=kind,
        steam_build=info["steam_build"],
        catalog=directory.name,
        program=info["files"]["combined.lua"],
        game={
            file: info["files"][file]
            for file in ("Slotbound.exe", "Slotbound.dat", "love.dll", "lua51.dll")
        },
        raw_sha256=hashlib.sha256(raw).hexdigest(),
        sources=code,
        analyzer={
            p: analyze.digest(source_file(p))
            for p in ("analyze.py", "measure.py", "rules.py", "balance.py", "stage_strategy.py")
            + ((kind + ".py",) if kind in EXTENSIONS else ())
        },
    )
    return raw, meta, data


def table(path, waves):
    keys = [
        "study",
        "wave",
        "prior",
        "jump",
        "source",
        "outcome",
        "seconds",
        "entry",
        "hp",
        "ally_deaths",
        "enemies",
        "active_slots",
        "incoming",
        "outgoing",
        "new",
        "shadow_attack_in",
        "shadow_attack_out",
        "first_roster_gain",
        "checks",
        "misses",
        "hits",
        "exposed_ticks",
        "never_controlled",
        "unblinded",
        "peak_stun_seconds",
        "time_stop",
        "shadow_share",
        "clipped_share",
        "clipped_per_observed_hp",
        "execute",
        "door",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        for study, rows in waves.items():
            for row in rows:
                line = {k: row.get(k) for k in keys}
                line["study"] = study
                for key in ("incoming", "outgoing", "new"):
                    line[key] = " ".join(line[key])
                writer.writerow(line)


def guide(meta, d):
    a = d["audit"]
    lines = [
        f"# Stage 1 Endless · Steam build {meta['steam_build']}",
        "",
        (
            "Detached measurements with synthetic full research, seeded public draws and Stage 1 geometry. "
            "Each trial supplies rank-one bodies and equipment. Promotion, absorption, entry and combat use the game handlers. "
            "The team does not pay for summons or items. No claim of acquisition from W1 follows."
        ),
        "",
        f"Checked {a['checks']} reference values. {a['changed']} require review. See audit.json before interpreting a changed build.",
        "",
        "## Preparation",
        "",
        "| Plan | Granted bodies | Donors | Prisms | List price in Essence | Slots at entry |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, team in d["teams"].items():
        lines.append(
            f"| {name} | {team['grants']} | {team['donors']} | {team['prisms']} | {team['list_price']} | {team['paid']} |"
        )
    lines.extend(
        [
            "",
            "Details of every level and recipient are in teams.json. The lean plan changes recipients, levels and coverage together. A loss alone cannot identify a single cause.",
            "",
            "## Combat",
            "",
            (
                "A jump skips all intervening waves. Each plan stops at its first non-win or time limit. "
                "The shadow fraction uses recorded damage callbacks including overkill. Hits count separate ally hurt callbacks. They can include area damage. "
                "Miss checks and hurt callbacks have different denominators."
            ),
            "",
            "| Plan | Wave | Jump | Source | Result | Seconds | Base HP | Followers in → out | Hurt | Stop ticks | Shadow share |",
            "|---|---:|:---:|---:|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for name, rows in d["waves"].items():
        for r in rows:
            share = "n/a" if r["shadow_share"] is None else f"{100 * r['shadow_share']:.6f}%"
            lines.append(
                f"| {name} | {r['wave']} | {'yes' if r['jump'] else ''} | {r['source']} | {r['outcome']} | {r['seconds']:.2f} | "
                f"{r['entry']} → {r['hp']} | {len(r['incoming'])} → {len(r['outgoing'])} | {r['hits']} | {r['time_stop']:.1%} | {share} |"
            )
    lines.extend(
        [
            "",
            "## Controlled comparisons",
            "",
            "The isolated panels force contact, timers, HP or statuses. These are mechanism checks. Only the route rows above use native encounter HP and timing.",
            "",
            "| W1000 contact | Attackers | Active ticks | Miss checks blocked | Hurt | Hurt during status |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for k, row in d["control"]["contact"].items():
        w, n, effect = k.split("/")
        if w == "1000":
            lines.append(
                f"| {effect} | {n} | {row['on']}/{row['ticks']} | {row['miss']}/{row['checks']} | {row['hits']} | {row['during']} |"
            )
    lines.extend(
        [
            "",
            "## Reading the exports",
            "",
            "* control.json covers direct hits, boss summons, status clocks and Courier cooldowns.",
            "* recruitment.json contains last-hit controls, follower stats, replacement capacity and boss departure.",
            "* damage.json gives first contact inputs and outputs. A loss of precision on huge HP pools can hide real callbacks.",
            "* scaling.json contains measured growth and host alternatives. Forecasts extrapolate W1000 with identical conditions and constant base damage per second. They are hypothetical.",
            "* supply.json assumes X2, Bloodline, a fixed favorite and ban, a 3.5% free-cell Joker chance, and one or two fixed Jokers. It counts guaranteed pairs only. Miss corrections, assists and changing the cores are outside the model.",
            "* waves.json and waves.csv identify follower cohorts. A new id denotes a newly retained follower on exit. Complete events and setup steps are in raw/results.jsonl.gz.",
            "",
        ]
    )
    return "\n".join(lines)


def fingerprints(directory, kind):
    names, report = OUTPUTS[kind], REPORTS[kind]
    return {
        name: analyze.digest(directory / name)
        for name in sorted({x + ".json" for x in names} | {report, "guide.md"})
    }


def read_snapshot(directory):
    meta = analyze.read(directory / "manifest.json")
    require(
        meta["strategy_schema"] == 1
        and meta["stage"] == 1
        and re.fullmatch(r"build-[0-9]+-[0-9a-f]{12}", meta["catalog"]),
        "Invalid strategy snapshot",
    )
    require(
        meta["study"] in STUDIES and fingerprints(directory, meta["study"]) == meta["outputs"],
        "Strategy files changed",
    )
    raw, runtime, panels = stream(directory / "raw" / "results.jsonl.gz")
    require(
        hashlib.sha256(raw).hexdigest() == meta["raw_sha256"]
        and study(panels) == meta["study"]
        and all(meta.get(k) == v for k, v in runtime.items()),
        "Raw strategy data changed",
    )
    require(
        directory.name == f"{meta['study']}-{meta['steam_build']}-{meta['raw_sha256'][:12]}"
        and meta["catalog"] == f"build-{meta['steam_build']}-{meta['catalog_sha256'][:12]}",
        "Invalid snapshot location",
    )
    return meta


def changes(previous, meta, data):
    if not previous:
        return {"previous": None}
    before = read_snapshot(previous)
    require(before["study"] == meta["study"], "Use a prior capture of the same study")
    old = {k: analyze.read(previous / (k + ".json")) for k in data}
    diff = {}
    for name, rows in data.get("waves", {}).items():
        a = {r["wave"]: r for r in old["waves"].get(name, [])}
        b = {r["wave"]: r for r in rows}
        diff[name] = [
            {"wave": w, "prior": a.get(w, {}).get("outcome"), "current": b.get(w, {}).get("outcome")}
            for w in sorted(set(a) | set(b))
            if a.get(w) != b.get(w)
        ]
    return {
        "previous": previous.name,
        "same_build": before["steam_build"] == meta["steam_build"],
        "same_instruments": before["sources"] == meta["sources"],
        "same_parser": before["analyzer"] == meta["analyzer"],
        "changed": [k for k in sorted(data) if data[k] != old[k]],
        "baseline_revision": before["raw_sha256"],
        "current_revision": meta["raw_sha256"],
        "observations": diff,
        "review": "A new seed, encounter or instrument can change observed results without a rule change.",
    }


def publish(raw_path, catalog, out, previous=None):
    raw, meta, data = results(raw_path, catalog)
    out.mkdir(parents=True, exist_ok=True)
    kind = meta["study"]
    dest = out / f"{kind}-{meta['steam_build']}-{meta['raw_sha256'][:12]}"
    if previous is None:
        older = [p for p in out.glob(kind + "-*/manifest.json") if p.parent != dest]
        previous = max(older, key=lambda p: p.stat().st_mtime_ns).parent if older else None
    with tempfile.TemporaryDirectory(dir=out, prefix=".building-") as folder:
        directory = Path(folder) / "strategy"
        (directory / "raw").mkdir(parents=True)
        (directory / "raw" / "results.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
        for k, v in data.items():
            analyze.write(directory / (k + ".json"), v)
        if kind in EXTENSIONS:
            key = Path(REPORTS[kind]).stem
            EXTENSIONS[kind].table(directory / REPORTS[kind], data[key])
            report = EXTENSIONS[kind].guide(meta, data)
        else:
            table(directory / "waves.csv", data["waves"])
            report = guide(meta, data)
        (directory / "guide.md").write_text(report, encoding="utf8", newline="\n")
        meta["outputs"] = fingerprints(directory, kind)
        analyze.write(directory / "manifest.json", meta)
        analyze.write(directory / "changes.json", changes(previous, meta, data))
        if dest.exists():
            require(
                read_snapshot(dest) == meta,
                "Immutable strategy snapshot differs. Use a separate output folder.",
            )
        else:
            directory.rename(dest)
    print(dest)
    print("Reference checks", data["audit"]["checks"], "Review", data["audit"]["changed"])
    return dest


def replay(folder):
    meta = read_snapshot(folder)
    with tempfile.TemporaryDirectory() as scratch:
        rebuilt = publish(
            folder / "raw" / "results.jsonl.gz", folder.parent / meta["catalog"], Path(scratch)
        )
        require(same_snapshot(meta, read_snapshot(rebuilt)), "Offline replay changed the result")
    print("Verified", folder)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stream", type=Path, nargs="?")
    cli.add_argument("--catalog", type=Path)
    cli.add_argument("--out", type=Path, help="Defaults to the directory containing the matching catalog")
    cli.add_argument("--previous", type=Path)
    cli.add_argument("--replay", type=Path)
    args = cli.parse_args()
    if args.replay:
        replay(args.replay)
    elif args.stream and args.catalog:
        result = publish(args.stream, args.catalog, args.out or args.catalog.parent, args.previous)
        if analyze.read(result / "audit.json")["changed"]:
            print("Review changed assumptions in audit.json before using projections.")
    else:
        cli.error("Supply a results stream and --catalog, or --replay <strategy-directory>")


if __name__ == "__main__":
    main()
