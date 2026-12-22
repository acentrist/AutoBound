"""Strict JSON and stable bytes for local source, stream and archive files."""
import csv
import gzip
import hashlib
import json
import math
import shutil


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON field")
    require("$nonfinite" not in obj, "Non-finite value from Lua")
    return obj


def finite(value):
    number = float(value)
    require(math.isfinite(number), "JSON number overflow")
    return number


def reject(value):
    raise ValueError(f"Non-finite JSON number {value}")


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def parse_line(line):
    return json.loads(line, object_pairs_hook=unique, parse_float=finite,
                      parse_constant=reject)


def read_lines(path, *, tail=False):
    # A process can stop in the middle of a UTF-8 character. Establish
    # the record boundary before decoding, even when the buffer spans lines.
    with path.open("rb") as file:
        for line in file:
            if not line.endswith(b"\n"):
                require(tail, "Incomplete last record in " + path.name)
                return
            yield parse_line(line.decode("utf-8"))


def load(file):
    return parse_line(file.read_text(encoding="utf-8"))


def write(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def compressed(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as raw, dest.open("wb") as binary:
        with gzip.GzipFile(filename="", mode="wb", fileobj=binary, mtime=0, compresslevel=6) as out:
            shutil.copyfileobj(raw, out, 1024 * 1024)


def packed(relative):
    return "raw/" + relative + ".gz"


def write_csv(path, rows):
    require(rows, "Empty output " + str(path))
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
