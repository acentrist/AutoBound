"""Retain unverified capture data separately when the current rules cannot be applied."""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import tempfile
from hashlib import sha256
from pathlib import Path

from autobound.catalog import analyze, measure
from autobound.core.records import finite, reject, unique


def incomplete_sequences(line):
    """List readable entries from a truncated road record for diagnosis only."""
    prefix = b'{"name":"road","data":{'
    if not line.startswith(prefix):
        return None
    decoder = json.JSONDecoder(object_pairs_hook=unique, parse_float=finite,
                               parse_constant=reject)
    text = line.decode("utf-8", errors="surrogateescape")
    ready, failures = [], {}
    offset = len(prefix)
    while offset < len(text):
        try:
            key, pos = decoder.raw_decode(text, offset)
            if not isinstance(key, str) or text[pos:pos+1] != ":":
                break
            row, end = decoder.raw_decode(text, pos+1)
            if not isinstance(row, dict):
                break
            if "error" in row:
                failures[key] = str(row["error"])[:500]
            else:
                ready.append(key)
            if text[end:end+1] != ",":
                break
            offset = end+1
        except (ValueError, TypeError, RecursionError):
            break
    return dict(readable=ready, errors=failures)


def inspect(raw):
    """Read each record independently for diagnostics. Never present a partial stream as valid."""
    names, errors, valid = set(), {}, []
    partial = {}
    for n, line in enumerate(raw.split(b"\n"), 1):
        if not line:
            continue
        label = "line "+str(n)
        try:
            obj = json.loads(line.decode("utf-8"), object_pairs_hook=unique,
                             parse_float=finite, parse_constant=reject)
            name = obj["name"]
            if set(obj) != {"name", "data"}:
                raise ValueError("Invalid record fields")
            if not isinstance(name, str) or not name or name in names:
                raise ValueError("Missing or duplicate name")
            names.add(name)
            label = name
            value = obj["data"]
            if isinstance(value, dict) and "error" in value:
                errors[label] = str(value["error"])[:500]
            elif name == "road" and isinstance(value, dict) and any(
                    isinstance(v, dict) and "error" in v for v in value.values()):
                for key, row in value.items():
                    if isinstance(row, dict) and "error" in row:
                        errors["road/"+key] = str(row["error"])[:500]
            else:
                valid.append(name)
        except (TypeError, KeyError, ValueError, RecursionError) as exc:
            errors[label] = str(exc)[:500]
            subset = incomplete_sequences(line)
            if subset is not None:
                partial[label] = subset
    suites = names-{"meta", "done"}
    return dict(missing=sorted(measure.REQUIRED-suites), unknown=sorted(suites-measure.REQUIRED),
                errors=errors, readable=valid, footer_present="done" in valid, partial_sequences=partial)


def retain(mods, build, out, reason):
    if not build.isdecimal():
        raise ValueError("Expected a numeric Steam build")
    out.mkdir(exist_ok=True, parents=True)
    tmp = Path(tempfile.mkdtemp(prefix=".building-", dir=out))
    try:
        report = dict(status="UNVERIFIED", reason=reason, steam_build=build, data_sha256={})
        for name in ("tables.tsv", "results.jsonl"):
            path = mods/name
            if not path.is_file() and reason == "incomplete":
                partial = mods/(name+".tmp")
                if partial.is_file():
                    path = partial
                    report.setdefault("incomplete_streams", []).append(name)
            if not path.is_file():
                continue
            data = path.read_bytes()
            if not data:
                continue
            report["data_sha256"][name] = sha256(data).hexdigest()
            (tmp/(name+".gz")).write_bytes(gzip.compress(data, mtime=0))
            if name == "results.jsonl":
                report["lab"] = inspect(data)
        fingerprint = mods.parent/"files.json"
        if fingerprint.is_file():
            report["sources"] = analyze.read(fingerprint)
        if not report["data_sha256"]:
            raise ValueError("No exported data. Inspect status.txt in the capture workspace.")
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
