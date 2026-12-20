"""Retain unverified capture data separately when the current rules cannot be applied."""
from __future__ import annotations

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import shutil

import analyze
import measure


def inspect(raw):
    """Read each record independently for diagnostics. Never present a partial stream as valid."""
    names, errors, valid = set(), {}, []
    for n, line in enumerate(raw.split(b"\n"), 1):
        if not line:
            continue
        label = "line "+str(n)
        try:
            obj = json.loads(line.decode("utf-8"), object_pairs_hook=measure.unique,
                             parse_float=measure.finite, parse_constant=measure.reject)
            name = obj["name"]
            if not isinstance(name, str) or not name or name in names:
                raise ValueError("Missing or duplicate name")
            names.add(name)
            label = name
            value = obj["data"]
            if isinstance(value, dict) and "error" in value:
                errors[label] = str(value["error"])[:500]
            else:
                valid.append(name)
        except (TypeError, KeyError, ValueError, RecursionError) as exc:
            errors[label] = str(exc)[:500]
    suites = names-{"meta", "done"}
    return dict(missing=sorted(measure.REQUIRED-suites), unknown=sorted(suites-measure.REQUIRED),
                errors=errors, readable=valid, footer_present="done" in valid)


def retain(mods, build, out, reason):
    if not build.isdecimal():
        raise ValueError("Expected a numeric Steam build")
    out.mkdir(exist_ok=True, parents=True)
    tmp = Path(tempfile.mkdtemp(prefix=".building-", dir=out))
    try:
        report = dict(status="UNVERIFIED", reason=reason, steam_build=build, data_sha256={})
        for name in ("tables.tsv", "results.jsonl"):
            path = mods/name
            if not path.is_file():
                continue
            data = path.read_bytes()
            report["data_sha256"][name] = sha256(data).hexdigest()
            (tmp/(name+".gz")).write_bytes(gzip.compress(data, mtime=0))
            if name == "results.jsonl":
                report["lab"] = inspect(data)
        fingerprint = mods.parent/"files.json"
        if fingerprint.is_file():
            report["sources"] = analyze.read(fingerprint)
        if not report["data_sha256"]:
            raise ValueError("No complete export files. Inspect status.txt in the capture workspace.")
        measure.write(tmp/"review.json", report)
        key = analyze.digest(tmp/"review.json")[:12]
        dest = out/f"review-{build}-{key}"
        if not dest.exists():
            tmp.rename(dest)
        else:
            if analyze.read(dest/"review.json") != report:
                raise ValueError("Existing diagnostics differ")
            for name, digest in report["data_sha256"].items():
                if sha256(measure.load_raw(dest/(name+".gz"))).hexdigest() != digest:
                    raise ValueError("Existing review evidence changed")
        return dest
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mods", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--build", required=True)
    parser.add_argument("--reason", required=True, choices=["catalog", "mechanics", "incomplete"])
    options = parser.parse_args()
    print("Unverified snapshot", retain(options.mods, options.build, options.out, options.reason))
