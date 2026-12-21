"""The focused form refresh is isolated from long Stage 1 trials."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from autobound.core.records import digest, load
from autobound.policy.roster_index import DEFAULT, EXPORTS, SOURCE, load_book
from autobound.studies import atlas
from autobound.workspace import source_file


class Refresh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = load(DEFAULT / SOURCE)
        cls.files = dict(cls.src["game"], study="atlas", build=cls.src["build"])
        cls.files[atlas.PROBE] = digest(source_file(atlas.PROBE))

    def test_same_derived_tables_from_two_inputs(self):
        raw = {"branches":self.src["branches"], "picker":self.src["basics"]}
        with patch("autobound.studies.private_study.load_capture",return_value=(self.files,{"stream":"test"},raw)):
            with tempfile.TemporaryDirectory() as d:
                out = Path(d)
                data = atlas.analyze(out)
                self.assertEqual(data["diff"]["changes"],{})
                self.assertTrue(data["diff"]["catalog_equal"])
                self.assertTrue(data["diff"]["measured_equal"])
                for file in EXPORTS:
                    self.assertEqual(digest(DEFAULT / file), digest(out / file))

    def test_out_of_scope_study_and_runtime(self):
        self.assertEqual(atlas.config(self.files),2)
        with self.assertRaises(ValueError):
            atlas.config(dict(self.files,spec="hammer:1:1"))
        with self.assertRaises(ValueError):
            atlas.config({**self.files,"Expedition/00_driver.lua":"stale"})
        with self.assertRaises(ValueError):
            atlas.matching_catalog({**self.files,"love.dll":"changed"})

    def test_reports_new_branch_and_updated_skill(self):
        old = load_book()
        new = copy.deepcopy(old)
        new["forms"]["W/prism/3.1.1"]["reach"] += 1
        new["skills"]["new"] = {"category":"heal"}
        delta = atlas.comparison(old,new)["changes"]
        self.assertEqual(set(delta),{"forms","skills"})
        self.assertEqual(set(delta["forms"]),{"W/prism/3.1.1"})
        self.assertIsNone(delta["skills"]["new"]["previous"])
