"""Rebuild and verify both snapshots from their archived raw files without opening the game."""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from autobound.catalog import analyze, measure, query
from autobound.workspace import PROJECT, source_file


def replay(folder, out):
    lib = query.Library(folder).verify()
    out = Path(out).resolve()
    if out == lib.folder.resolve().parent or out.is_relative_to(lib.folder.resolve()) or out.is_relative_to(lib.catalog.resolve()):
        raise ValueError("Use a separate output directory for a replay")
    for name, digest in lib.meta["analyzer"].items():
        if Path(name).name != name or name == ".." or analyze.digest(source_file(name)) != digest:
            raise ValueError("Analyzer changed. Use the matching source revision for " + name)
    if analyze.digest(source_file("analyze.py")) != lib.companion["parser_sha256"]:
        raise ValueError("Catalog parser changed")
    for path in source_file("Catalog").glob("*"):
        if path.name in {"observe.lua", "lovely.toml"} and analyze.digest(path) != lib.companion["files"][path.name]:
            raise ValueError("Collector changed "+path.name)
    current = {p.name: analyze.digest(p) for p in source_file("Lab").glob("*.lua")}
    if current != lib.meta["lab"]:
        raise ValueError("Lab files changed. Check out the matching revision first.")
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out, prefix=".building-") as temporary:
        info = Path(temporary)/"files.json"
        measure.write(info, lib.companion["files"])
        subprocess.run([sys.executable, "-B", "-X", "utf8", str(source_file("analyze.py")),
                        str(lib.catalog/"raw"/"tables.tsv"), "--build", lib.meta["steam_build"],
                        "--out", str(out), "--fingerprint", str(info)], check=True)
    catalog = out/lib.meta["catalog"]
    result = measure.publish(lib.folder/"raw"/"results.jsonl.gz", catalog, out)
    if result:
        raise ValueError("Replay failed comparison with the Stage 1 rules")
    rebuilt = query.Library(out/("mechanics-"+lib.meta["steam_build"]+"-"+lib.meta["raw_sha256"][:12])).verify()
    if lib.meta != rebuilt.meta or lib.companion != rebuilt.companion:
        raise ValueError("Recovered inputs or output fingerprints disagree with the reference")
    # Changes files depend on which prior snapshot was selected. They are outside
    # the canonical content digests recorded by the two manifests.
    print("Verified", len(lib.meta["catalog_outputs"]), "catalog files and", len(lib.meta["files"]), "Lab outputs")
    return rebuilt.folder


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--out", type=Path, default=PROJECT / "reprocessed")
    args = parser.parse_args()
    print(replay(args.snapshot or query.newest(), args.out))
