"""Rebuild the Stage 1 promotion and donor tables from two focused private probes."""
from __future__ import annotations

import argparse
from pathlib import Path

from autobound.catalog.build import GAME_FILES
from autobound.core.records import digest, load, require, write
from autobound.policy import roster_index as idx
from autobound.studies import private_study
from autobound.workspace import PROJECT, source_file

OUTPUTS = (idx.SOURCE, *idx.EXPORTS, "comparison.json")
PROBE = "Lab/20_roster.lua"


def config(files):
    require(files["study"] == "atlas" and "spec" not in files and "clock" not in files, "Unexpected schedule")
    require(files[PROBE] == digest(source_file(PROBE)), "Unknown roster probe")
    require(not any(k.startswith(("Expedition/", "Sprint/", "Tempo/")) for k in files),
            "The form probe should not load a wave driver")
    return 2


def matching_catalog(files):
    catalogs = sorted((PROJECT / "output").glob(f"build-{files['build']}-*/manifest.json"))
    for manifest in catalogs:
        m = load(manifest)
        if all(m["files"].get(k) == files[k] for k in GAME_FILES):
            return manifest.parent
    raise ValueError("Run the catalog capture first")


def comparison(before, after):
    tables = ("forms", "classes", "owners", "families", "grades", "ranks", "slots", "skills", "imprints", "factions")
    out = {}
    for name in tables:
        old, new = before[name], after[name]
        changes = {}
        for key in sorted(set(old) | set(new)):
            if old.get(key) != new.get(key):
                changes[key] = dict(previous=old.get(key), current=new.get(key))
        if changes:
            out[name] = changes
    return dict(reference=before["build"], current=after["build"], forms=len(after["forms"]),
                signatures=len(after["families"]), skills=len(after["skills"]),
                measured_equal=before["measured"]==after["measured"], changes=out)


def analyze(folder):
    files, info, raw = private_study.load_capture(folder, "atlas")
    config(files)
    catalog = matching_catalog(files)
    require(set(raw) == {"branches","picker"}, "Unexpected probes")
    origin = dict(stream=info["stream"], probe=files[PROBE], branches=idx.hash_object(raw["branches"]),
                  roster=idx.hash_object(raw["picker"]))
    source = idx.evidence(raw["branches"], raw["picker"], catalog, origin)
    book = idx.compile_book(source)
    reference = idx.load_book()
    delta = comparison(reference, book)
    delta["catalog"] = catalog.name
    delta["catalog_equal"] = source["reference"] == load(idx.DEFAULT / idx.SOURCE)["reference"]
    write(folder / idx.SOURCE, source)
    idx.build(source,folder)
    write(folder / "comparison.json",delta)
    info["diff"] = delta
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--archive", action="store_true")
    args = p.parse_args()
    report = analyze(args.source)
    diff = report["diff"]
    print(f"{diff['forms']} forms, {diff['signatures']} signatures, {diff['skills']} skills.")
    print("Changed sections", sorted(diff["changes"]))
    if args.archive:
        root = PROJECT / "output" / ("stage1-" + report["build"]) / "experiments"
        print(private_study.archive(args.source, analyze, OUTPUTS, root))


if __name__ == "__main__":
    main()
