"""Compile the promotion tree and a factored receiver/donor index from measured Slotbound forms."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from autobound.catalog import measure
from autobound.catalog.build import GAME_FILES
from autobound.core.records import digest, load, require, write
from autobound.mechanics import rules
from autobound.workspace import PROJECT, source_file

DEFAULT = PROJECT / "output/stage1-27477013/roster"
SOURCE = "branches.json"
EXPORTS = ("forms.csv", "donors.csv", "roster.json")
TABLES = ("constants", "skills", "traits", "imprints", "signature_queries", "items_stage1", "factions",
          "characters", "character_aliases", "awakening_owners")
RUNTIME = ("dmgMul", "maxTargets", "cooldown", "duration", "stunDur", "damageReduction", "range",
           "bossDuration", "healFrac", "interval", "aspdBonus", "moveSlowFrac")
ORDINAL = ("normal", "advanced", "special", "rare", "legendary", "prism")


def hash_object(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def catalog(source):
    folder = PROJECT / "output" / source["catalog"]
    require(folder.parent == PROJECT / "output" and folder.name.startswith("build-"), "Invalid catalog folder")
    manifest = load(folder / "manifest.json")
    require(str(manifest["steam_build"]) == source["build"] and manifest["stage"] == 1, "Wrong Stage 1 build")
    require(all(source["game"][k] == manifest["files"][k] for k in GAME_FILES), "Wrong game files")
    tables = {k: load(folder / f"{k}.json") for k in TABLES}
    require(hash_object(tables) == source["reference"], "Catalog input drift")
    return tables


def imprint_names():
    """Use the same checked English labels for live transfers and formation reports."""
    marks = catalog(load(DEFAULT / SOURCE))["imprints"]
    return {key: mark["name_en"] for key, mark in marks.items()}


def evidence(branches, picker, folder, origin):
    tables = {k: load(folder / f"{k}.json") for k in TABLES}
    m = load(folder / "manifest.json")
    basics = [{k: x[k] for k in ("grade", "rank", "symbol", "option")} for x in picker
              if x["rank"] == 1 and x["grade"] == "normal"]
    require(len(basics) == 6, "Six base classes expected")
    return dict(schema=1, build=str(m["steam_build"]), catalog=folder.name, reference=hash_object(tables),
                game={k: m["files"][k] for k in GAME_FILES}, origin=origin, branches=branches, basics=basics)


def historical(path, folder):
    """Import only the two necessary measured tables from an existing private mechanics study."""
    m = load(path / "manifest.json")
    old = path.parent / m["catalog"]
    for key in ("branches", "roster", "forms"):
        require(digest(path / (key + ".json")) == m["files"][key], "Changed " + key)
    for key in TABLES:
        require(load(old / (key + ".json")) == load(folder / (key + ".json")), "Reference changed " + key)
    require(m["lab"]["20_roster.lua"] == digest(source_file("Lab/20_roster.lua")), "Changed branch probe")
    origin = dict(stream=m["raw_sha256"], branches=m["files"]["branches"], roster=m["files"]["roster"],
                  probe=m["lab"]["20_roster.lua"])
    data = evidence(load(path / "branches.json"), load(path / "roster.json"), folder, origin)
    require(measure.flatten(data["branches"], catalog(data), data["basics"]) == load(path / "forms.json"),
            "Branch reconstruction differs")
    return data


def numeric(x):
    return isinstance(x, (float, int)) and not isinstance(x, bool) and math.isfinite(x)


def compile_book(source):
    tables = catalog(source)
    forms = measure.flatten(source["branches"], tables, source["basics"])
    constants = tables["constants"]
    ranks = constants["evolution"]["rankThresholds"]
    slots = constants["imprint"]["slots"]
    families = {}
    owners = {}
    data = {}
    keys = {}
    require(len(forms) == 155, "Promotion graph changed. Review new forms.")
    for code, x in sorted(forms.items()):
        sym, grade, rank = x["sym"], x["grade"], x["rank"]
        family = sym + "/" + grade
        require(x["name_en"] and grade in ORDINAL and rank in (1, 2, 3), "Unidentified form " + code)
        require(len(x["promotions"]) == 3-rank, "Branch arity changed " + code)
        for child in x["promotions"]:
            require(forms[child]["parent"] == code and forms[child]["rank"] == rank+1, "Broken branch " + code)
        require(x["signature"] == tables["signature_queries"][sym][grade], "Signature drift " + code)
        require(x["maxImprintSlots"] == slots[grade], "Capacity drift " + code)
        require(all(numeric(x[k]) and x[k] > 0 for k in ("hp", "dmg", "atkPeriod", "distance")), "Stats " + code)
        if x["stat_key"]:
            stat = tables["characters"][x["stat_key"]]["base"]
            require((stat["hp"], stat["atk"], stat["distance"]) == (x["hp"], x["dmg"], x["distance"]),
                    "Form stats changed " + code)
        if rank == 1:
            require(family not in families, "Repeated recruit")
            families[family] = code
        elif rank == 2:
            require(x["id"] not in keys, "Ambiguous class")
            keys[x["id"]] = code
        else:
            key = x["owner"]
            require(key not in owners and key in tables["awakening_owners"], "Unknown endpoint " + code)
            owners[key] = code
        if rank > 1:
            require(x["primary"] in x["skills"], "Unknown primary")
        data[code] = dict(code=code, name=x["name_en"], family=family, symbol=sym, grade=grade,
                          rank=rank, minimum=1 if rank == 1 else ranks[grade][str(rank)],
                          children=x["promotions"], parent=x["parent"], owner=x.get("owner"),
                          hp=x["hp"], attack=x["dmg"], period=x["atkPeriod"], reach=x["distance"],
                          speed=x["speed"], role=x["role"], faction=x.get("faction"), skills=x["skills"],
                          primary=x.get("primary"), signature=x["signature"], slots=x["maxImprintSlots"])
    origins = {data[code]["signature"]: data[code]["grade"] for code in families.values()}
    require(len(origins) == len(families) == 31 and len(owners) == 62, "Incomplete donor graph")
    require(set(tables["skills"]) == {s for f in data.values() for s in f["skills"]}, "Skill links changed")
    skills = {}
    for key, x in sorted(tables["skills"].items()):
        runtime = x["runtime"]
        skills[key] = dict(category=x["category"], active=x["activationType"] == "active",
                           **{k: runtime[k] for k in RUNTIME if k in runtime})
    imprints = {key: [l.get("stats", {}) for l in val["levels"]] for key, val in tables["imprints"].items()}
    require(all(len(ls) == 5 for ls in imprints.values()), "Imprint limits changed")
    factions = {k: {key: v[key] for key in ("thresholds", "values")} for k, v in tables["factions"].items()}
    return dict(schema=1, build=source["build"], measured=hash_object(source["branches"]), forms=data,
                families=families, owners=owners, classes=keys, grades=origins, ranks=ranks, slots=slots,
                conversion=rules.CONVERT, inherited=rules.INHERITED, skills=skills, imprints=imprints,
                factions=factions)


def csv_file(path, records):
    records = list(records)
    with path.open("w", newline="", encoding="utf-8") as file:
        out = csv.DictWriter(file, list(records[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(records)


def form_rows(book):
    for f in book["forms"].values():
        yield {**f, "skills": " ".join(f["skills"]), "children": " ".join(f["children"]),
               "category": book["skills"].get(f["primary"], {}).get("category")}


def donor_rows(book):
    """Each family's five forms offer the same signature. Level and held imprints are separate inputs."""
    for receiver in book["forms"].values():
        for family, code in sorted(book["families"].items()):
            donor = book["forms"][code]
            parents = [f["code"] for f in book["forms"].values() if f["family"] == family]
            yield dict(receiver=receiver["code"], name=receiver["name"], capacity=receiver["slots"],
                       donor=family, signature=donor["signature"], source_forms=" ".join(parents),
                       gain_lv1=rules.absorb_gain(1), gain_lv1_if_converted=rules.absorb_gain(
                           1, converted_grade=donor["grade"]), inherited_extra_per_mark=rules.INHERITED[donor["grade"]])


def lua_value(x):
    """Compile only JSON values to Lua literals. Encode every non-printable UTF-8 byte."""
    if x is None:
        return "nil"
    if isinstance(x, bool):
        return "true" if x else "false"
    if numeric(x):
        return str(x)
    if isinstance(x, str):
        return '"' + "".join(chr(c) if 32 <= c < 127 and c not in (34, 92) else f"\\{c:03}"
                            for c in x.encode("utf-8")) + '"'
    if isinstance(x, list):
        return "{" + ",".join(lua_value(y) for y in x) + "}"
    if isinstance(x, dict) and all(isinstance(k, str) for k in x):
        return "{" + ",".join("[" + lua_value(k) + "]=" + lua_value(v) for k, v in sorted(x.items())) + "}"
    raise ValueError("Unsupported roster literal")


def build(source, dest):
    book = compile_book(source)
    dest.mkdir(parents=True, exist_ok=True)
    write(dest / "roster.json", book)
    csv_file(dest / "forms.csv", form_rows(book))
    csv_file(dest / "donors.csv", donor_rows(book))
    return book


def load_book(folder=DEFAULT):
    book = compile_book(load(folder / SOURCE))
    require(load(folder / "roster.json") == book, "Stale or changed roster")
    return book


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DEFAULT)
    p.add_argument("--import-mechanics", type=Path)
    p.add_argument("--catalog", type=Path)
    p.add_argument("--lua", type=Path)
    a = p.parse_args()
    if a.import_mechanics:
        require(a.catalog and not (a.folder / SOURCE).exists(), "Use --catalog and a fresh folder")
        src = historical(a.import_mechanics, a.catalog.resolve())
        compile_book(src)
        a.folder.mkdir(parents=True, exist_ok=True)
        write(a.folder / SOURCE, src)
    if a.lua:
        book = load_book(a.folder)
        with a.lua.open("x", encoding="utf-8", newline="\n") as out:
            out.write("Expedition.book=" + lua_value(book) + "\n")
    else:
        book = build(load(a.folder / SOURCE), a.folder)
    print(len(book["forms"]), "forms", len(book["skills"]), "skills", len(book["families"]), "signatures")


if __name__ == "__main__":
    main()
