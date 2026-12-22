"""Verify the collector and SQLite interfaces even without a full capture."""
import os
import re
import sqlite3
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from autobound.catalog import measure
from autobound.core.records import digest, write
from autobound.workspace import source_file
from tests import full_capture


class CaptureInterfaces(unittest.TestCase):
    def test_each_required_measurement_is_registered_once(self):
        registered = Counter()
        for path in source_file("Lab").glob("*.lua"):
            body = path.read_text(encoding="utf8")
            registered.update(re.findall(r"(?m)^\s*suites\.(\w+)\s*=(?!=)", body))
        self.assertEqual(registered, Counter(measure.REQUIRED))

    def test_views_and_example_queries_compile_on_the_current_schema(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript(source_file("schema.sql").read_text(encoding="utf8"))
        db.execute("PRAGMA query_only=ON")
        db.executescript(source_file("examples.sql").read_text(encoding="utf8"))
        # SQLite defers name resolution inside a view until it is queried.
        views = db.execute("SELECT name FROM sqlite_schema WHERE type='view'").fetchall()
        self.assertTrue(views)
        for (name,) in views:
            with self.subTest(view=name):
                quoted = name.replace('"', '""')
                db.execute(f'SELECT * FROM "{quoted}" LIMIT 0')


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
        self.assertEqual([group.countTestCases() for group in suite], [11, 39])
