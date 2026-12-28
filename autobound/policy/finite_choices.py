"""Build a total awakening order for each measured final form and expose the complete decision table."""
from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path

from autobound.core.luajit import lua_value
from autobound.core.records import load, require
from autobound.policy.roster_index import (
    DEFAULT,
    SOURCE,
    csv_file,
    hash_object,
    load_book,
)
from autobound.workspace import PROJECT, source_file

# The rankings are hypotheses about each effect's use in the Stage 1 plan.
# Order is strongest first. Each owner can draw only from its own pool.
# Front lines value staying alive and mitigation. Back lines seek coverage,
# repeated control and team buffs before conditional personal damage.
FAMILIES = {
    "A": "08 07 11 18 19 21 22 24 25 04 01 23 17 13 15 14 16 20 27 05 02 12 26 09",
    "D": "15 16 20 06 18 01 13 12 11 08 05 25 19 17 26 04 10 03 14 27 21 24 02 22 23",
    "H": "26 25 18 19 14 21 27 16 22 13 03 15 24 12 05 11 08 20 17 02 04 07 23 01 09 10",
    "J": "08 04 02 14 09 15 11 16 01 05 13 12 10 06 07",
    "M": "35 34 25 30 18 06 17 03 31 08 27 28 23 13 14 26 12 01 05 19 02 36 29 10 22 11 24 20 16 04 15 33 32",
    "S": "23 18 04 27 11 05 22 16 10 07 06 12 15 25 08 01 21 03 13 20 09 24 14 17 26 19",
    "W": "11 29 19 01 20 30 17 28 27 12 05 04 26 14 02 10 03 18 22 09 24 13 25 15 06 23 21 16",
}
# A role-specific prefix supersedes the family order without changing eligibility.
SPECIALISTS = {
    "A03": ("control", "08 07 11 04 01 14"),
    "A05": ("control", "08 07 17 04 16"),
    "A06": ("control", "19 18 08 07 15"),
    "A09": ("recruit", "08 07 24 25 04 01"),
    "D03": ("sustain", "06 13 12 11"),
    "D05": ("silence", "15 16 06"),
    "D06": ("freeze", "15 18 06 19"),
    "H06": ("signal", "18 14 19"),
    "H08": ("sustain", "22 15 03"),
    "J02": ("delivery", "14 08 04 15"),
    "M02": ("heal", "18 13 14 17"),
    "M04": ("summon", "23 19 24"),
    "M05": ("cleanse", "25 18 17"),
    "M06": ("summon", "27 28 23"),
    "M10": ("summon", "35 36 23"),
    "W05": ("protect", "19 20 11 01"),
    "W09": ("carry", "11 01 28 27 12 05 04 02"),
}
ATTACH = "Endurance/05_orders.lua"
EXPORT = DEFAULT / "awakening_order.csv"
# Re-evaluate the assumptions if even one candidate or its effect changes.
REFERENCE = {
    "awakenings": "a4316f82eb5378beb9a26f2ced64b06d00959b4ffc9d2eaaeb8d564a7efd0e50",
    "awakening_owners": "0712181d668d486ecb5d83396c200b7eb8ac3628f1770b79bc1e4147911b38aa",
    "traits": "18dfbb8cc71243c986c290770f146e83f32d43c4d08c041ede50b06309991ae6",
    "awakening_rules": "c3b8394521f0b0336d34501327835d0fa6099997f9c98c1150254d7ed7669209",
}


def sources():
    src = load(DEFAULT / SOURCE)
    catalog = PROJECT / "output" / src["catalog"]
    data = {k: load(catalog / (k + ".json")) for k in REFERENCE}
    for k, v in data.items():
        require(hash_object(v) == REFERENCE[k], "Review the changed " + k + " catalog")
    return data


def priorities(tables, book):
    owners, effects = tables["awakening_owners"], tables["awakenings"]
    require(set(owners) == set(book["owners"]) and SPECIALISTS.keys() <= owners.keys(), "Owner changed")
    ranked = {}
    for family, text in FAMILIES.items():
        ids = [family + x for x in text.split()]
        require(len(set(ids)) == len(ids), "Duplicate rank in " + family)
        ranked[family] = ids
    require(set.union(*map(set, ranked.values())) == set(effects), "Unranked or absent effect")
    result = {}
    seen = set()
    for owner, info in sorted(owners.items()):
        pool = set(info["candidates"])
        require(len(pool) == len(info["candidates"]) >= 3, "Invalid pool at " + owner)
        seen.update(pool)
        role, preferred = SPECIALISTS.get(owner, (book["forms"][book["owners"][owner]]["role"], ""))
        prefix = [owner[0] + i for i in preferred.split()]
        require(len(prefix) == len(set(prefix)) and set(prefix) <= pool, "Ineligible preference at " + owner)
        ids = prefix + [k for k in ranked[owner[0]] if k in pool and k not in prefix]
        require(set(ids) == pool, "Missing " + owner + " option")
        result[owner] = dict(role=role, ids=ids)
    require(seen == set(effects), "Unused effect")
    return result


def rows(orders, data):
    for owner, order in orders.items():
        for idx, key in enumerate(order["ids"], 1):
            effect = data["awakenings"][key]
            text = effect["texts_en"]["1.text"].replace("\n", " ")
            yield dict(owner=owner, unit=data["awakening_owners"][owner]["english"], role=order["role"],
                       priority=idx, id=key, effect=effect["english"], first_stage=text)


def render(orders):
    lines = ["-- Generated from the reviewed Stage 1 catalog by finite_choices.py.", "Expedition.orders={"]
    for owner, entry in orders.items():
        lines.append("   " + owner + "=" + lua_value(entry["ids"]) + ",")
    return "\n".join(lines + ["}", ""])


def check_orders(book=None):
    data = sources()
    expected = render(priorities(data, load_book() if book is None else book)).encode("ascii")
    require(source_file(ATTACH).read_bytes() == expected, "Regenerate the reviewed awakening order")
    return data


def build(target: Path, export: Path):
    tables = sources()
    orders = priorities(tables, load_book())
    csv_file(export, rows(orders, tables))
    target.write_bytes(render(orders).encode("ascii"))
    return dict(owners=len(orders), effects=len(tables["awakenings"]),
                entries=sum(len(x["ids"]) for x in orders.values()),
                hands=sum(1 for x in orders.values() for _ in combinations(x["ids"], 3)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua", type=Path, default=source_file(ATTACH))
    parser.add_argument("--csv", type=Path, default=EXPORT)
    args = parser.parse_args()
    print(build(args.lua, args.csv))
