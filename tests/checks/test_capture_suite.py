"""Test selection of extra integration checks without running a collection."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from autobound.core.records import digest, write
from autobound.workspace import source_file
from tests import full_capture


class CaptureSelection(unittest.TestCase):
    def test_only_load_on_request_and_reject_earlier_collectors(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        capture = root / "mechanics-test"
        capture.mkdir()
        self.enterContext(patch.dict(os.environ, AUTOBOUND_MECHANICS=str(capture)))
        with self.assertRaisesRegex(ValueError, "Missing mechanics"):
            full_capture.suite()
        manifest = dict(catalog="build-test", lab={"old.lua": "different"}, files={"reference": "case"})
        write(capture / "manifest.json", manifest)
        with self.assertRaisesRegex(ValueError, "Different collection"):
            full_capture.suite()
        manifest["lab"] = {p.name: digest(p) for p in source_file("Lab").glob("*.lua")}
        write(capture / "manifest.json", manifest)
        write(capture / "audit.json", {"failed": 1})
        with self.assertRaisesRegex(ValueError, "passing audit"):
            full_capture.suite()
        write(capture / "audit.json", {"failed": 0})
        with self.assertRaisesRegex(ValueError, "paired build"):
            full_capture.suite()
        (root / "build-test").mkdir()
        write(root / "build-test" / "manifest.json", {})
        suite = full_capture.suite()
        self.assertGreater(suite.countTestCases(), 0)
        self.assertEqual(len(list(suite)), 2)
