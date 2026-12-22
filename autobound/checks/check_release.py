"""Check the evidence in the local Stage 1 package without starting Steam."""
from __future__ import annotations

import argparse
import os
import shutil
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from autobound.core.records import digest, load, require, write
from autobound.policy import policy_replay, roster_replay
from autobound.reports import campaign_report as campaign
from autobound.studies import (
    atlas,
    clock_review,
    counterplay,
    effects,
    openingcase,
    pauses,
    practice,
    private_study,
    pulses,
    relaycase,
    sprint,
    synergy,
    tempo,
)
from autobound.workspace import PROJECT

HISTORICAL = {"test_database.OfflineIndex", "test_mechanics.Evidence"}
REQUIRED = ("campaigns.json", "Results.md", "attempts.csv", "milestones.csv", "longest.csv", "formation.json",
            "opening_starts.csv", "opening_waves.csv", "status_catalog.csv", "status_support.csv",
            "recruitment.csv")
CONDITIONAL = ("gates.csv", "evaluation.csv", "orders.csv", "donor_path.csv", "gatekeepers.svg", "gate_timing.csv",
               "poison_pulses.csv", "replacement_sources.csv", "distance.csv", "training.csv",
               "endurance_timing.csv")
POLICIES = policy_replay.POLICIES
STUDIES = (tempo, sprint, openingcase, relaycase, atlas, effects, counterplay,
           synergy, practice, pauses, pulses, clock_review)


def experiment_folders(root):
    """A renamed module or an unknown evidence type must not silently disappear."""
    known = {module.__name__.rsplit(".", 1)[-1]: module for module in STUDIES}
    for folder in sorted(p for p in root.glob("*-*-*") if p.is_dir()):
        key = folder.name.split("-", 1)[0]
        require(key in known, "Unknown experiment " + folder.name)
        require((folder / "manifest.json").is_file(), "Missing experiment manifest " + folder.name)
        yield known[key], folder


def individual(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from individual(item)
        else:
            yield item


def tests(require_history=False):
    """Use every available fixture, and name every test class that needs additional data."""
    suite = unittest.defaultTestLoader.discover(str(PROJECT / "tests"), top_level_dir=str(PROJECT))
    historical = os.getenv("AUTOBOUND_MECHANICS") or any((PROJECT / "output").glob("mechanics-*/manifest.json"))
    available = unittest.TestSuite()
    absent = Counter()
    for test in individual(suite):
        name = ".".join(test.id().split(".")[-3:-1])
        if not historical and name in HISTORICAL:
            absent[name] += 1
        else:
            available.addTest(test)
    for name,count in absent.items():
        print(f"Absent historical mechanics fixture for {name} ({count} tests excluded)", flush=True)
    result = unittest.TextTestRunner(verbosity=1).run(available)
    require(result.wasSuccessful(), "An available test failed")
    require(not require_history or not absent, "The historical mechanics fixture was required")
    return dict(executed=result.testsRun-len(result.skipped), skipped=len(result.skipped), unavailable=dict(absent))


def audit(root, library=None):
    """Rebuild every derived aggregate in a separate directory and compare bytes."""
    reports, totals, decisions = [], Counter(), Counter()
    folders = sorted(p for p in root.glob("expedition-*-*") if p.is_dir())
    require(folders, "Missing expedition archives")
    book = roster_replay.check_tables()
    roster = roster_replay.verify(folders, library, book) if library else {"forms": len(book["forms"])}
    with tempfile.TemporaryDirectory() as scratch:
        copy = Path(scratch)
        for archive in folders:
            shutil.copytree(archive, copy / archive.name)
            report = load(archive / "report.json")
            checks = sum(x["audit"]["checks"] for x in report["runs"])
            failed = sum(x["audit"]["failed"] for x in report["runs"])
            require(not failed, "Audit discrepancy in " + archive.name)
            totals.update(checks=checks, failed=failed, archives=1)
            row = dict(archive=archive.name, stream=report["stream"], checks=checks)
            eligible = [x for x in report["runs"] if x["config"]["policy"] in POLICIES]
            n = sum(x["waves"] for x in eligible)
            if n and library:
                seen = policy_replay.verify(archive, library)
                require(seen["waves"] == n, "Incomplete policy replay")
                row["replayed"] = seen
                decisions.update(seen)
            totals.update(eligible_waves=n)
            reports.append(row)
        data = campaign.build(copy)
        outputs = {}
        for name in REQUIRED + CONDITIONAL:
            if name in CONDITIONAL and not (copy / name).exists() and not (root / name).exists():
                continue
            require((root / name).read_bytes() == (copy / name).read_bytes(), "Output drift in " + name)
            outputs[name] = digest(copy / name)
    totals.update({k:data[k] for k in ("waves","starts","clears","perfect","unresolved")})
    require(not library or totals["eligible_waves"] == decisions["waves"], "Missed a policy replay")
    experiments = []
    for module, folder in experiment_folders(root.parent / "experiments"):
        recheck = {}
        def check_diagnostic(destination):
            recheck.update(policy_replay.verify(destination, library))
        extra = private_study.replay(folder, module.analyze, module.OUTPUTS,
                                    inspect_capture=check_diagnostic if module is clock_review and library else None)
        require(extra["build"] == data["build"], "Different experiment build")
        experiments.append(dict(study=extra["study"], stream=extra["stream"]))
        if module is clock_review and library:
            require(recheck["waves"] == sum(x["waves"] for x in extra["outcomes"]),
                    "Incomplete diagnostic replay")
            experiments[-1]["diagnostic_decisions"] = recheck
        if module is practice and library:
            verified = practice.replay_archive(folder, library)
            require(verified == extra["verification"]["completed"], "Missing practice replay")
            experiments[-1]["verified_waves"] = verified
    return dict(build=data["build"], totals=dict(totals), selected=data["selected"], outputs=outputs,
                experiments=experiments, roster=roster,
                lua=digest(library) if library else None, decisions=dict(decisions), archives=reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=campaign.ROOT)
    parser.add_argument("--library", type=Path, default=Path(os.getenv("AUTOBOUND_LUA",policy_replay.LIBRARY)))
    parser.add_argument("--require-lua", action="store_true")
    parser.add_argument("--require-history", action="store_true")
    parser.add_argument("--require-perfect", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    library = args.library if args.library.is_file() else None
    if library:
        os.environ["AUTOBOUND_LUA"] = str(library)
    else:
        require(not args.require_lua, "The matching LuaJIT DLL is required")
        print("Lua decisions cannot be replayed without the local matching lua51.dll")
    test_result = tests(args.require_history)
    result = audit(args.root, library)
    result["tests"] = test_result
    print("Verified archives", result["totals"])
    print("Roster", result["roster"])
    if result["experiments"]:
        print("Separate experiments", len(result["experiments"]))
    if result["decisions"]:
        print("Decisions checked in LuaJIT", result["decisions"])
    require(not args.require_perfect or result["totals"]["perfect"], "No flawless W1000 completion")
    if args.output:
        write(args.output, result)


if __name__ == "__main__":
    main()
