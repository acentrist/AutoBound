"""Validate the save guard independently of the pinned simulation module."""

import gzip
import tempfile
import unittest
from pathlib import Path

from autobound.checks.expedition_preflight import boot_guard
from autobound.core.records import digest, packed, parse_line
from autobound.studies.private_study import ROOT
from autobound.workspace import source_file


class SaveGuard(unittest.TestCase):
    def test_guarded_boot_measures_the_template_and_script(self):
        folder = ROOT / "synergy-27477013-d6eb16b57429"
        with gzip.open(folder / packed("files.json"), "rt", encoding="utf8") as src:
            files = parse_line(src.read())
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "lovely.toml"
            with gzip.open(folder / packed("mods/Catalog/lovely.toml"), "rb") as src:
                manifest.write_bytes(src.read())
            self.assertEqual(files["lovely.toml"], digest(manifest))
            original = source_file("Practice/00_before.lua").read_bytes()
            payload = boot_guard(files, manifest)
            self.assertIn(original, payload)
            self.assertLess(
                payload.index(original),
                payload.index(b'pcall(require, "stage1_catalog")'),
            )
            with self.assertRaises(ValueError):
                boot_guard({**files, "boot_guard": "lost"}, manifest)
            manifest.write_bytes(source_file("Catalog/lovely.toml").read_bytes())
            with self.assertRaises(ValueError):
                boot_guard(files, manifest)
            normal = boot_guard({"study": "practice"}, manifest)
            self.assertNotIn(original, normal)


if __name__ == "__main__":
    unittest.main()
