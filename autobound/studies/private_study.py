"""Preserve and verify small single-suite experiments independently of campaigns."""

from __future__ import annotations

import gzip
import shutil
import tempfile
from pathlib import Path

from autobound.catalog.build import catalog_for
from autobound.core.records import (
    compressed,
    digest,
    load,
    packed,
    read_lines,
    require,
    write,
)
from autobound.workspace import PROJECT

ROOT = PROJECT / "output" / "stage1-27477013" / "experiments"
INPUTS = (
    "files.json",
    "mods/results.jsonl",
    "mods/tables.tsv",
    "mods/Catalog/observe.lua",
    "mods/Catalog/lovely.toml",
)


def inputs_for(name):
    extra = {"sprint": ("mods/waves.jsonl",), "practice": ("mods/practice.jsonl",),
             "clock_review": ("mods/waves.jsonl",)}
    return INPUTS + extra.get(name, ())


def load_capture(folder, name):
    stage = Path(folder) / "capture"
    mods = stage / "mods"
    files = load(stage / "files.json")
    require(files["study"] == name, "Wrong study")
    for src, key in (("observe.lua", "combined.lua"), ("lovely.toml", "lovely.toml")):
        require(files[key] == digest(mods / "Catalog" / src), "Changed " + src)
    meta, results, done = read_lines(mods / "results.jsonl")
    require([meta["name"], results["name"], done["name"]] == ["meta", name, "done"], "Wrong suite")
    require(meta["data"]["catalog_sha256"] == digest(mods / "tables.tsv"), "Catalog changed")
    require(done["data"]["count"] == 1 and meta["data"]["stage"] == 1, "Incomplete capture")
    catalog_for(files, mods / "tables.tsv")
    data = results["data"]
    require(isinstance(data, (dict, list)) and data, "Missing study records")
    if isinstance(data, dict):
        require("error" not in data, str(data.get("error")))
    info = {
        "schema": 1,
        "study": name,
        "build": files["build"],
        "revision": files["revision"],
        "game": meta["data"],
        "program": files["combined.lua"],
        "stream": digest(mods / "results.jsonl"),
    }
    return files, info, results["data"]


def replay(folder, analyze, outputs, *, inspect_capture=None):
    """Recompute every derived artifact from pinned JSON, catalog and driver bytes."""
    manifest = load(folder / "manifest.json")
    inputs = inputs_for(manifest["study"])
    require(manifest["schema"] == 1 and set(manifest["inputs"]) == set(inputs), "Changed raw input list")
    require(set(manifest["outputs"]) == set(outputs), "Changed artifact list")
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)
        for rel in inputs:
            raw, gz = target / "capture" / rel, folder / packed(rel)
            wanted = manifest["inputs"][rel]
            require(digest(gz) == wanted["gzip"], "Changed archive " + rel)
            raw.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(gz, "rb") as src, raw.open("wb") as dest:
                shutil.copyfileobj(src, dest)
            require(digest(raw) == wanted["sha256"], "Changed raw data " + rel)
        info = analyze(target)
        for name in outputs:
            require(
                digest(target / name) == digest(folder / name) == manifest["outputs"][name],
                "Derived output changed " + name,
            )
        for key in ("study", "stream", "build", "program"):
            require(manifest[key] == info[key], "Changed study identity " + key)
        require(folder.name == identifier(info), "Wrong study directory")
        if inspect_capture is not None:
            inspect_capture(target)
        return info


def identifier(info):
    return f"{info['study']}-{info['build']}-{info['stream'][:12]}"


def archive(folder, analyze, outputs, root=ROOT):
    folder = Path(folder)
    info = analyze(folder)
    target = root / identifier(info)
    root.mkdir(exist_ok=True, parents=True)
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=root, prefix=".building-") as tmp:
            stage = Path(tmp) / target.name
            inputs = {}
            for rel in inputs_for(info["study"]):
                raw, gz = folder / "capture" / rel, stage / packed(rel)
                compressed(raw, gz)
                inputs[rel] = {"sha256": digest(raw), "gzip": digest(gz)}
            for name in outputs:
                shutil.copyfile(folder / name, stage / name)
            manifest = {k: info[k] for k in ("schema", "study", "build", "stream", "program")}
            manifest.update(inputs=inputs, outputs={k: digest(stage / k) for k in outputs})
            write(stage / "manifest.json", manifest)
            require(replay(stage, analyze, outputs) == info, "Unstable experiment analysis")
            stage.rename(target)
    else:
        require(replay(target, analyze, outputs) == info, "Conflicting experiment")
    return target
