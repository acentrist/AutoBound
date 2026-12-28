"""Exercise the capture builder without a game process, game install or network."""
import gzip
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from autobound.capture.assemble_capture import DEFAULT_RUN, assemble, options, schedule
from autobound.capture.collector import Collector
from autobound.catalog.build import GAME_FILES
from autobound.checks.expedition_preflight import catalog_guard, validate
from autobound.core.records import digest, load, packed
from autobound.policy.program import FIXED_POLICIES
from autobound.studies import practice
from autobound.studies.private_study import ROOT
from autobound.workspace import source_file


def request(study, *flags):
    return options().parse_args(["unused", "--game", "game", "--build", "27477013", "--study", study, *flags])


class CaptureBuild(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def program(self, study, *flags):
        args = request(study, *flags)
        settings, overlay = schedule(args)
        files = {"study": study, "build": args.build, **settings}
        collector = Collector(self.root / study, files)
        collector.assemble(study, settings.get("spec", DEFAULT_RUN), overlay)
        self.assertEqual(files["combined.lua"], digest(collector.catalog / "observe.lua"))
        self.assertEqual(files["lovely.toml"], digest(collector.catalog / "lovely.toml"))
        return files

    def test_conflicting_options_are_rejected_before_creating_a_stage(self):
        cases = (
            ("mechanics", "--practice-steps", "1"), ("tempo", "--run-spec", "hammer:947:25"),
            ("practice", "--tempo-wave", "10"), ("practice", "--practice-steps", "0"),
            ("openingcase", "--run-spec", "focus:137:90"), ("sprint",),
            ("expedition", "--battle-clock", "native:3"), ("expedition", "--battle-limit", "0"),
            ("expedition", "--run-spec", "endurance:1:12,pivot:1:12"),
            ("expedition", "--run-spec", "hammer:'label':10"),
            ("sprint", "--battle-clock", "native:3", "--run-spec", "vanguard:1:12"),
        )
        for case in cases:
            args = request(*case)
            args.stage = self.root / "invalid"
            with self.subTest(case=case), self.assertRaises(ValueError):
                assemble(args)
            self.assertFalse(args.stage.exists())

    def test_catalog_stages_are_guarded_and_never_reused(self):
        args = request("catalog")
        args.game, args.stage = self.root / "game", self.root / "stage"
        args.game.mkdir()
        for name in GAME_FILES:
            (args.game / name).write_bytes(name.encode())
        assemble(args)
        manifest = load(args.stage / "files.json")
        catalog_guard(manifest, args.stage)
        self.assertNotIn("study", manifest)
        self.assertNotIn("combined.lua", manifest)
        self.assertEqual({f.name for f in args.game.iterdir()}, set(GAME_FILES))
        with self.assertRaises(FileExistsError):
            assemble(args)
        args.stage = args.game / "unexpected"
        with self.assertRaisesRegex(ValueError, "separate"):
            assemble(args)
        self.assertFalse(args.stage.exists())

    def test_practice_policies_have_no_simulator_or_timing_layer(self):
        for policy in FIXED_POLICIES:
            with self.subTest(policy=policy):
                args = request("practice", "--practice-policy", policy)
                settings, overlay = schedule(args)
                files = {"study": "practice", "build": args.build, **settings}
                collector = Collector(self.root / policy, files)
                collector.assemble("practice", DEFAULT_RUN, overlay)
                self.assertEqual(practice.config(files), 1)
                self.assertNotIn("Lab/98_journey.lua", files)
                self.assertNotIn("Clock/10_receipts.lua", files)
                self.assertNotIn("Roster/40_adapter.lua", files)

    def test_endurance_budget_and_explicit_override(self):
        flags = ("--run-spec", "endurance:6101:1700")
        for extra, limit in [((), 600_000), (("--battle-limit", "1000000"), 1_000_000)]:
            settings, overlay = schedule(request("expedition", *flags, *extra))
            self.assertEqual((settings["battle_limit"], overlay), (limit, "endurance"))

    @unittest.skipUnless(shutil.which("git"), "Git applies the detached simulation hooks")
    def test_fixed_expedition_matches_the_reviewed_program(self):
        plan = load(source_file("vanguardpivot.json"))
        files = self.program("expedition", "--run-spec", plan["opening"])
        self.assertEqual(validate(files, plan), len(plan["opening"].split(",")))
        self.assertEqual(files["combined.lua"], plan["files"]["combined.lua"])

    def test_measured_programs_match_the_archived_bytes(self):
        for name in ("atlas-27477013-35499d692767", "synergy-27477013-d6eb16b57429"):
            with self.subTest(name=name), gzip.open(ROOT / name / packed("files.json"), "rt") as stream:
                old = json.load(stream)
                files = self.program(old["study"])
                self.assertEqual(files["combined.lua"], old["combined.lua"])
