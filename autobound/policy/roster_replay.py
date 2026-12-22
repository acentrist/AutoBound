"""Recompute every recorded intake using the same pure Lua math as the roster planner."""
from __future__ import annotations

import argparse
import tempfile
from collections import Counter
from pathlib import Path

from autobound.core.records import digest, load, require
from autobound.policy.policy_replay import LIBRARY, Lua, observations
from autobound.policy.roster_index import DEFAULT, EXPORTS, SOURCE, build, load_book
from autobound.workspace import source_file

RULES = ("Roster/10_transfer.lua",)


def attach(vm, book, modules=RULES):
    vm.execute("function setBook(b) Expedition.book=b end")
    vm.call("setBook", book)
    for name in modules:
        vm.execute(source_file(name).read_text(encoding="utf-8"), b"@" + name.encode("ascii"))


def check_tables(folder=DEFAULT):
    book = load_book(folder)
    with tempfile.TemporaryDirectory() as scratch:
        out = Path(scratch)
        build(load(folder / SOURCE), out)
        for f in EXPORTS:
            require(digest(out / f) == digest(folder / f), "Stale roster export " + f)
    return book


def verify(folders, library=LIBRARY, book=None):
    book = book or check_tables()
    metrics = Counter()
    with Lua(library) as vm:
        vm.prepare()
        attach(vm, book, (*RULES, "Roster/audit.lua"))
        vm.call("checkGraph", sorted(book["forms"]))
        metrics.update(forms=len(book["forms"]), pairs=len(book["forms"])**2,
                       families=len(book["families"]), skills=len(book["skills"]))
        for folder in folders:
            for row in observations(folder):
                if row["kind"] != "wave":
                    continue
                r, n = row["value"], row["run"]
                receipts = [a for a in r["steps"] if a["kind"] == "intake"]
                if not receipts:
                    continue
                try:
                    vm.call("checkTransfers", receipts)
                except ValueError as exc:
                    raise ValueError(f"{folder.name} run {n} W{r['wave']} {exc}") from exc
                for x in receipts:
                    v=x["victim"]
                    metrics.update(intakes=1, trained=int(v["level"]>1), marked=int(bool(v["imprints"])),
                                   lunch=int(x["extra"]>0), converted=int(x["after"]["level"] >
                                       x["before"]["level"] + x["preview"]))
    return dict(metrics)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources", nargs="*", type=Path)
    p.add_argument("--library", type=Path, default=LIBRARY)
    args=p.parse_args()
    print(verify(args.sources or sorted(DEFAULT.parent.glob("expeditions/expedition-*")), args.library))


if __name__ == "__main__":
    main()
