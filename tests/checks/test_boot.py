"""Validate the save guard independently of the pinned simulation module."""

import gzip
import tempfile
import unittest
from pathlib import Path

from autobound.checks.expedition_preflight import boot_guard, catalog_guard, expected_boot
from autobound.core.records import digest, packed, parse_line
from autobound.studies.private_study import ROOT
from autobound.workspace import source_file


class SaveGuard(unittest.TestCase):
    def test_catalog_can_replay_legacy_but_cannot_launch_without_guard(self):
        legacy = {k: digest(source_file("Catalog/" + k)) for k in ("observe.lua", "lovely.toml")}
        catalog_guard(legacy)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root/"mods/Catalog"
            target.mkdir(parents=True)
            boot = target/"lovely.toml"
            code = target/"observe.lua"
            code.write_bytes(source_file("Catalog/observe.lua").read_bytes())
            boot.write_bytes(source_file("Catalog/lovely.toml").read_bytes())
            with self.assertRaisesRegex(ValueError, "Missing save guard"):
                catalog_guard(legacy, root)
            files = dict(legacy, boot_guard=digest(source_file("Practice/00_before.lua")))
            boot.write_bytes(expected_boot(files))
            with self.assertRaisesRegex(ValueError, "guard changed"):
                catalog_guard(files)
            files["staged_lovely"] = digest(boot)
            catalog_guard(files)
            catalog_guard(files, root)
            code.write_bytes(b"-- test study\n")
            with self.assertRaisesRegex(ValueError, "program changed"):
                catalog_guard(files, root)
            files["combined.lua"] = digest(code)
            catalog_guard(files, root)
            boot.write_bytes(boot.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "boot payload"):
                catalog_guard(files, root)
            for key in ("staged_lovely", "boot_guard", "lovely.toml", "observe.lua"):
                with self.assertRaises(ValueError):
                    catalog_guard({**files, key: "unexpected"})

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
