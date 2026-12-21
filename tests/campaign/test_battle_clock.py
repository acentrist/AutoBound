"""Strict rejection of unexplained time loss, step changes and mixed sources."""

import unittest
from copy import deepcopy

from autobound.campaign import battle_clock as bc
from autobound.campaign import expedition
from autobound.checks import expedition_preflight
from autobound.core.records import digest, load
from autobound.workspace import source_file


class Observer(unittest.TestCase):
    def test_contact_cooldown_pairs(self):
        from autobound.studies import private_study
        folder = private_study.ROOT / "pauses-27477013-29b8bba929af"
        info = load(folder / "pauses.json")
        self.assertFalse(info["eligible_for_clear"])
        self.assertEqual(len(info["observations"]), 36)
        for item in info["observations"]:
            self.assertEqual(item["steps"], 700)
            if item["muted"]:
                self.assertEqual((item["starts"], item["paused"]), (0,0))
            if not item["muted"] and item["skill"] == "blood_rampage":
                self.assertEqual(item["lengths"], "5 5 5")

    def setUp(self):
        t = bc.ADVANCE
        self.ledger = dict(entry=0, exit=98*t, input=bc.INPUT, ticks=100, ordinary=98,
                           maxError=1e-12, exceptions=[dict(first=58, last=59, clock=57*t, dt=0,
                            frames=[dict(before=.03, after=.03-bc.INPUT),
                                    dict(before=.03-bc.INPUT, after=0)])])
        self.row = dict(wave=9, ticks=100, entryIds=[1], event=dict(victory=True, duration=98*t),
                        timing=dict(ledger=self.ledger))

    def test_exact_clock_with_observed_pauses_only(self):
        self.assertEqual(expedition.fixed_clock(self.row, instrumented=True), 2)
        with self.assertRaises(ValueError):
            expedition.fixed_clock(self.row)
        old = {**self.row, "timing":{}}
        old.pop("entryIds")
        with self.assertRaisesRegex(ValueError, "clock drift"):
            expedition.fixed_clock(old)
        with self.assertRaises(ValueError):
            expedition.fixed_clock(old, instrumented=True)
        with self.assertRaises(ValueError):
            expedition.fixed_clock({**self.row, "timing":{"probe": {}, "ledger":self.ledger}},
                                   instrumented=True)

    def test_expiration_matches_only_the_named_boss_at_the_recorded_wave(self):
        owner, veteran = dict(id=9), dict(id=11, follower=True, tier="minion")
        guest = dict(id=8, follower=True, boss=True, tier="boss", leaves=80)
        row = dict(wave=80, field=[guest, veteran, owner], entryIds=[11, 9], finalRoster=[owner])
        self.assertEqual(expedition.admitted_field(row), [veteran, owner])
        for change in (dict(wave=79), dict(entryIds=[9,11]), dict(entryIds=[11]),
                       dict(entryIds=[9]), dict(finalRoster=[guest])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                expedition.admitted_field(row | change)
        del row["entryIds"]
        self.assertEqual(expedition.admitted_field(row), row["field"])

    def test_mutated_stopped_frame_and_step_count(self):
        for key, value in (("input", .05), ("entry", .1), ("ordinary", 100), ("maxError", .1),
                           ("exceptions", []), ("exit", self.row["event"]["duration"]+.02)):
            row = deepcopy(self.row)
            row["timing"]["ledger"][key] = value
            with self.subTest(key), self.assertRaises(ValueError):
                bc.validate(row)
        for key, value in (("clock", .1), ("first", 0), ("last", 68), ("dt", .1), ("frames", []),
                           ("frames", [{"before":0, "after":0}, {"before":0, "after":0}])):
            row = deepcopy(self.row)
            row["timing"]["ledger"]["exceptions"][0][key] = value
            with self.subTest(key), self.assertRaises(ValueError):
                bc.validate(row)

    def test_faster_cleanup_only_after_a_loss(self):
        block = self.ledger["exceptions"][0]
        del block["frames"]
        block["dt"] = 2*bc.ADVANCE
        self.ledger["exit"] = self.row["event"]["duration"] = 102*bc.ADVANCE
        with self.assertRaises(ValueError):
            bc.validate(self.row)
        self.row["event"]["victory"] = False
        self.assertEqual(bc.validate(self.row), 0)

    def test_manifest_must_select_the_new_instrumentation(self):
        old = load(source_file("vanguard.json"))
        meta = dict(old["files"], study="expedition", spec="vanguard:137:25")
        self.assertFalse(bc.control(meta))
        for k in ("Pivot/10_route.lua","Pivot/25_priorities.lua","Pivot/30_vanguard.lua",bc.SOURCE):
            meta[k] = digest(source_file(k))
        with self.assertRaises(ValueError):
            bc.control(meta)
        meta["spec"] = "vanguardpivot:137:25"
        self.assertTrue(bc.control(meta))
        self.assertEqual(expedition_preflight.validate(meta,old), 1)
        for update in ({bc.SOURCE:"other"}, {"Pivot/20_adapter.lua":"unexpected"},
                       {"roster.lua":"other"}, {"spec":"vanguardpivot:137:25,vanguard:9:10"}):
            with self.assertRaises(ValueError):
                expedition_preflight.validate({**meta,**update}, old)
