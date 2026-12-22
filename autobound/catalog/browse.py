"""Inspect an exported Stage 1 catalog, its cross-references and matching policy offline."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from autobound.catalog import analyze
from autobound.core.records import digest, load, require
from autobound.policy import finite_choices, menus, roster_index
from autobound.workspace import OUTPUT

TABLES = {
    "character": "characters", "skill": "skills", "faction": "factions", "owner": "awakening_owners",
    "awakening": "awakenings", "imprint": "imprints", "trait": "traits", "core": "cores",
    "item": "items_all", "stone": "stones", "quest": "quests", "host": "hosts", "elite": "elites",
    "node": "upgrade_labels", "wave": "wave_queries", "constant": "constants", "endless": "endless",
}


def reviewed():
    return OUTPUT / load(roster_index.DEFAULT / roster_index.SOURCE)["catalog"]


def verify(folder):
    """Rebuild every normalized table, including those with no search entries."""
    meta = load(folder / "manifest.json")
    require((meta["app_id"], meta["stage"], meta["schema_version"]) == (4459590, 1, 1),
            "Expected a Stage 1 Slotbound snapshot")
    raw = folder / "raw/tables.tsv"
    sha = digest(raw)
    require(sha == meta["sha256"], "Source stream changed")
    data = analyze.normalize(*analyze.parse(raw))
    require({key: len(rows) for key, rows in data.items()} == meta["counts"], "Catalog counts changed")
    for table, records in data.items():
        require(load(folder / (table + ".json")) == records, "Changed export " + table)
    return meta, data


def label(key, record):
    if isinstance(record, dict):
        for name in (record.get("name_en"), record.get("english"), record.get("en", {}).get("name")):
            if name:
                return name
        if key.startswith("form:"):
            return record["name"]
    return key.split(":", 1)[1]


class Catalog:
    def __init__(self, folder=None):
        folder = Path(folder) if folder is not None else reviewed()
        meta, data = verify(folder)
        self.info = dict(build=meta["steam_build"], sha256=meta["sha256"], tables=len(data),
                         reviewed_policy=False, source_links=len(data["relations"]))
        self.entries = {}
        self.links = defaultdict(list)
        self.policy = {}
        self.stage_items = data["items_stage1"].keys()
        for kind, table in TABLES.items():
            for ident, value in data[table].items():
                self.entries[f"{kind}:{ident}"] = value
        for ident, machine in data["machines"]["defs"].items():
            self.entries["machine:" + ident] = machine
        for sym, rates in data["signature_queries"].items():
            for grade, mark in rates.items():
                self.entries[f"symbol:{sym}/{grade}"] = dict(symbol=sym, grade=grade, signature=mark)
        for group, unlocks in data["unlock_links"].items():
            for ident, node in unlocks.items():
                self.entries.setdefault("node:" + node, {"id": node})
                if group in ("faction", "machine"):
                    self.link(group + ":" + ident, "unlock", "node:" + node, "unlock_links")
        for edge in data["relations"]:
            self.link(edge["from"], edge["relation"], edge["to"], "relations")

        # An independently collected snapshot should remain usable before policy review.
        if folder.resolve() == reviewed().resolve():
            expected = f"build-{meta['steam_build']}-{meta['sha256'][:12]}"
            require(folder.resolve().name == expected, "Wrong reviewed snapshot")
            self.attach()
        self.info["counts"] = dict(sorted(Counter(k.partition(":")[0] for k in self.entries).items()))

    def link(self, src, relation, dest, source):
        require(src in self.entries and dest in self.entries, f"Unresolved {src} -> {dest}")
        for direction, key, other in (("out", src, dest), ("in", dest, src)):
            self.links[key].append(dict(direction=direction, relation=relation, key=other,
                                        name=label(other, self.entries[other]), source=source))

    def attach(self):
        book = roster_index.load_book()
        menus.check_menus()
        finite_choices.check_orders()
        orders = finite_choices.priorities(finite_choices.sources(), book)
        for key, order in orders.items():
            self.policy["owner:" + key] = dict(
                role=order["role"], first_to_last=["awakening:" + choice for choice in order["ids"]])
        for row in menus.compile_menus(menus.sources())[1]:
            self.policy[row["kind"] + ":" + row["id"]] = {
                k: row[k] for k in ("action", "rank", "detail") if row[k] != ""}
        require(self.policy.keys() <= self.entries.keys(), "Unmatched policy key")
        for code, form in book["forms"].items():
            self.entries["form:" + code] = form
        for code, form in book["forms"].items():
            key = "form:" + code
            self.link(key, "family", "symbol:" + form["family"], "roster")
            self.link(key, "donates", "imprint:" + form["signature"], "roster")
            for skill in form["skills"]:
                self.link(key, "skill", "skill:" + skill, "roster")
            for branch in form["children"]:
                self.link(key, "promotes", "form:" + branch, "roster")
            if form.get("owner"):
                self.link(key, "awakening_pool", "owner:" + form["owner"], "roster")
        self.info["reviewed_policy"] = True

    def find(self, term):
        query = term.strip().casefold()
        require(query, "Empty search term")
        return [dict(key=k, name=label(k, v)) for k, v in sorted(self.entries.items())
                if query in k.casefold() or query in label(k, v).casefold()]

    def get(self, key):
        require(key in self.entries, "Unknown catalog key " + key)
        record = self.entries[key]
        result = dict(key=key, name=label(key, record), definition=record, links=self.links.get(key, []))
        if key.startswith("item:"):
            result["stage1"] = key.split(":", 1)[1] in self.stage_items
        if key in self.policy:
            result["policy"] = self.policy[key]
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, help="Explicit build-* directory, default is the reviewed catalog")
    parser.add_argument("--find", help="Literal case-insensitive substring of a key or English display name")
    parser.add_argument("keys", nargs="*", help="Typed keys such as owner:A09 core:26 imprint:blind")
    args = parser.parse_args()
    if args.keys and args.find is not None:
        parser.error("Use either --find or exact keys")
    try:
        catalog = Catalog(args.catalog)
        result = dict(catalog=catalog.info)
        if args.find is not None:
            result["matches"] = catalog.find(args.find)
        if args.keys:
            result["records"] = [catalog.get(key) for key in args.keys]
    except (KeyError, OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
