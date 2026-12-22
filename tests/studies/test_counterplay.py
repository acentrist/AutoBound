"""Separate supplied W1000 gate comparisons from the continuous W1 study."""

import copy
import unittest

from autobound.checks.expedition_preflight import validate
from autobound.core.records import digest, load
from autobound.studies import counterplay as c
from autobound.workspace import source_file


class ControlledGate(unittest.TestCase):
    def setUp(self):
        self.data = load(c.SOURCE)
        c.verify_supply(self.data)

    def test_config(self):
        files = {
            rel: digest(source_file(rel))
            for rel in (*c.CONDITIONS, "Counterplay/supply.json")
        }
        files.update(build="27477013", study="counterplay")
        self.assertEqual(c.config(files), 6)
        self.assertEqual(
            c.config(files | {"Counterplay/90_cases.lua": c.COLD_PROGRAM}), 5
        )
        for change in (
            {"clock": "get:1"},
            {"spec": "hammer:947:1000"},
            {"Counterplay/supply.json": "x"},
        ):
            with self.assertRaises(ValueError):
                c.config(files | change)
        with self.assertRaisesRegex(ValueError, "Not a fixed-clock"):
            validate(files, {})

    def test_does_not_move_phantom_or_duplicate_slot(self):
        raw = copy.deepcopy(self.data)
        raw["positions"][1][0] += 0.1
        with self.assertRaisesRegex(ValueError, "Positions"):
            c.verify_supply(raw)
        raw = copy.deepcopy(self.data)
        raw["bodies"][1]["imprints"][2]["id"] = "poison"
        with self.assertRaisesRegex(ValueError, "hand"):
            c.verify_supply(raw)

    def test_treatment_is_local(self):
        self.assertEqual(c.loadout(self.data, "heart")[6], {"id": "48", "level": 1})
        self.assertEqual(c.loadout(self.data, "keep")[6], {"id": "11", "level": 2})
        self.assertEqual(c.expected(self.data, "heart"), c.expected(self.data, "keep"))
        for arm in ("timeless", "block"):
            field = c.expected(self.data, arm)
            self.assertEqual(field[1]["imprints"][1], {"id": arm, "level": 5})
            field[1]["imprints"][1] = {"id": "poison", "level": 3}
            self.assertEqual(field, c.expected(self.data, "keep"))
        field = c.expected(self.data, "deadeye")
        self.assertEqual(field[2]["owner"], "A04")
        field[2]["owner"] = "A03"
        self.assertEqual(field, c.expected(self.data, "repeat"))
        with self.assertRaisesRegex(ValueError, "Unknown"):
            c.expected(self.data, "baseline")

    def test_supply_rounding_and_deployment(self):
        base = copy.deepcopy(self.data["stats"])
        base[5]["maxhp"] += 1
        base[5]["hp"] += 1
        self.assertEqual(len(c.admit(base, base, "keep", self.data)), 2)
        trial = copy.deepcopy(base)
        trial[2]["dmg"] *= 2
        trial[2]["atkPeriod"] *= 2
        self.assertEqual(len(c.admit(trial, base, "deadeye", self.data)), 4)
        with self.assertRaisesRegex(ValueError, "Unplanned"):
            c.admit(trial, base, "timeless", self.data)
        trial[2]["x"] -= 1
        with self.assertRaisesRegex(ValueError, "Deployment"):
            c.admit(trial, base, "deadeye", self.data)

    def test_match_requires_follower_attributes(self):
        u = dict(self.data["stats"][0], kind="recruit")
        q = {
            "foes": [{"kind": "gatekeeper", "dmg": 123}],
            "hosts": ["ref"],
            "pre": {"followers": [1, 2, 3, 4]},
            "friends": {str(i): dict(u) for i in range(9, 13)},
        }
        first = {"entrants": [1, 2, 3, 4], "gate": q}
        second = copy.deepcopy(first)
        second["gate"]["friends"]["9"]["final"] = {"hp": 0}
        self.assertTrue(c.comparable(first, second))
        second["gate"]["friends"]["10"]["dmg"] += 5
        self.assertFalse(c.comparable(first, second))
