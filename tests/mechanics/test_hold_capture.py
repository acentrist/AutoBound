"""Replay the two hold measurements from the private build 27477013 study.

The full stream starts with 8ec1f9cf6d69. Only these two normalized tables
are needed here. Verify the individual collector and both table digests.
"""
import gzip
import hashlib
import json
import unittest
from pathlib import Path

from autobound.core.records import digest
from autobound.core.validation import Checks
from autobound.mechanics.combat.encounters import bulk
from autobound.workspace import source_file


class HoldCapture(unittest.TestCase):
    def test_measured_order_locks_upgrades_conversion_and_release(self):
        self.assertEqual(digest(source_file("Lab/58_bulk_absorb.lua")),
                         "3899e4f5784472ce77db3658cfcbc6330de2d1931d0195612d397ee7a9657811")
        hashes = {
            "mass_order": "cd9709806ed4d2b272b05cdd7dca79f27f2c6ff2440eae18d703b1808fa68fdf",
            "mass_sequence": "eda6c5aaf6141710c2aa43c474fd2b1718919dde47d2e2826ff19d024d56a1d0",
        }
        study = {}
        for key, expected in hashes.items():
            raw = gzip.decompress((Path(__file__).parent / "fixtures" / (key + ".json.gz")).read_bytes())
            self.assertEqual(hashlib.sha256(raw).hexdigest(), expected)
            study[key] = json.loads(raw)
        checks = Checks()
        bulk(checks, study, None)
        self.assertEqual(checks.totals, {"mass_order": 1364, "mass_sequence": 536})
        self.assertFalse(checks.failures, checks.examples)
