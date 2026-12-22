"""Keep path resolution and source provenance independent of working directory."""
import ast
import json
import re
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

from autobound.checks.check_release import experiment_folders
from autobound.cli import COMMANDS
from autobound.core.records import digest, load
from autobound.strategy.provenance import original_digest, same_snapshot
from autobound.workspace import PROJECT, logical_name, lua_sources, source_file


class Layout(unittest.TestCase):
    def test_unknown_experiment_or_incomplete_archive_is_not_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "unknown-27477013-112233"
            folder.mkdir()
            with self.assertRaisesRegex(ValueError, "Unknown experiment"):
                list(experiment_folders(root))
            folder.rename(root / "practice-27477013-112233")
            with self.assertRaisesRegex(ValueError, "Missing experiment manifest"):
                list(experiment_folders(root))

    def test_registered_commands_and_external_launcher(self):
        for command, module in COMMANDS.items():
            with self.subTest(command=command):
                self.assertEqual(Path(find_spec(module).origin), source_file(command + ".py"))
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", str(PROJECT / "ab.py"), "lua-sources"],
                cwd=tmp, check=True, stdout=subprocess.PIPE,
            )
            self.assertEqual(json.loads(result.stdout), lua_sources())
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_versioned_lua_is_addressed_only_by_logical_name(self):
        for key, path in lua_sources().items():
            self.assertEqual(source_file(key), Path(path))
            if Path(path).is_file():
                self.assertEqual(logical_name(Path(path)), key)
        for invalid in ("../config/pivot.json", "missing.py", "Lab/../README.md", str(PROJECT)):
            with self.subTest(name=invalid), self.assertRaises(ValueError):
                source_file(invalid)
        for schedule in ("evaluation", "vanguard", "pivot", "vanguardpivot"):
            for name, expected in load(source_file(schedule + ".json"))["files"].items():
                if "/" in name:
                    self.assertEqual(digest(source_file(name)), expected, name)

    def test_only_reviewed_source_hashes_can_reproduce_an_old_manifest(self):
        approved = load(source_file("analyzer_migration.json"))["files"]
        self.assertEqual(len(approved), 18)
        for key, hashes in approved.items():
            self.assertEqual(digest(source_file(key)), hashes["packaged"])
            self.assertEqual(original_digest(key, hashes["packaged"]), hashes["original"])
            self.assertEqual(original_digest(key, "unreviewed"), "unreviewed")
        saved = dict(data="measured", analyzer={k: p["original"] for k, p in approved.items()})
        rebuilt = dict(data="measured", analyzer={k: p["packaged"] for k, p in approved.items()})
        self.assertTrue(same_snapshot(saved, rebuilt))
        self.assertFalse(same_snapshot(saved, dict(rebuilt, data="changed")))
        self.assertFalse(same_snapshot(saved, dict(rebuilt, analyzer={})))
        rebuilt["analyzer"]["outlook.py"] = "unreviewed"
        self.assertFalse(same_snapshot(saved, rebuilt))

    def test_shared_storage_does_not_import_a_campaign(self):
        for module in (PROJECT / "autobound/core").glob("*.py"):
            tree = ast.parse(module.read_text(encoding="utf8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    self.assertFalse(node.module.startswith(("autobound.campaign", "autobound.studies",
                                                            "autobound.reports", "autobound.policy")))
                if isinstance(node, ast.Import):
                    self.assertTrue(all(not alias.name.startswith("autobound.") for alias in node.names))

    def test_development_guide_links_and_commands(self):
        for guide in [PROJECT / "README.md", *(PROJECT / "docs").glob("*.md")]:
            text = guide.read_text(encoding="utf8")
            for link in re.findall(r"\]\(([^)# ]+)", text):
                if not link.startswith(("https://","http://")):
                    self.assertTrue((guide.parent / link).exists(), (guide.name, link))
            for command in re.findall(r"-m autobound ([\w-]+)", text):
                if command != "--help":
                    self.assertIn(command.replace("-", "_"), COMMANDS)
            for command in re.findall(r'python[^\n"]* -c "([^"]+)"', text):
                for node in ast.walk(ast.parse(command)):
                    if isinstance(node, ast.ImportFrom):
                        self.assertIsNotNone(find_spec(node.module), (guide.name, node.module))
                    elif isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertIsNotNone(find_spec(alias.name), (guide.name, alias.name))
            self.assertNotRegex(text, r"python(?: -B)?(?: -X utf8)? (?:\.\\)?[a-z_]+\.py\b")
