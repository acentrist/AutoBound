"""Check the same command line and assembly used by a normal clone."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from autobound.cli import COMMANDS
from autobound.core.records import digest, load
from autobound.watch import assemble
from autobound.workspace import PROJECT


class Checkout(unittest.TestCase):
    def setUp(self):
        self.outside = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="AutoBound (test) ")))

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", "-E", "-s", "-X", "utf8", str(PROJECT / "ab.py"), *args],
                              cwd=self.outside, capture_output=True, text=True, encoding="utf8")

    def test_same_commands_from_an_unrelated_directory(self):
        result = self.cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in ("watch", "check-release", "browse"):
            self.assertIn(command, result.stdout)
        watch = self.cli("watch", "--help")
        self.assertEqual(watch.returncode, 0, watch.stderr)
        for flag in ("--assemble", "--resume", "--speed", "--skip-stand"):
            self.assertIn(flag, watch.stdout)
        for flag in ("--progress", "--verify", "--normal", "--fast"):
            self.assertNotIn(flag, watch.stdout)
        self.assertFalse(list(self.outside.iterdir()))

    def test_command_help_never_opens_an_experiment(self):
        for name in COMMANDS:
            with self.subTest(name=name):
                result = self.cli(name.replace("_", "-"), "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout.lower())
        self.assertFalse(list(self.outside.iterdir()))

    def test_player_does_not_load_campaign_or_replay(self):
        probe = """
import sys
import autobound.watch.watch
assert 'autobound.catalog.measure' not in sys.modules
from autobound.watch.assemble import compose
compose()
blocked = ('autobound.campaign', 'autobound.studies', 'autobound.policy.policy_replay')
unexpected = [name for name in sys.modules if name.startswith(blocked)]
assert not unexpected, unexpected
"""
        result = subprocess.run([sys.executable, "-B", "-E", "-s", "-X", "utf8", "-c", probe], cwd=PROJECT,
                                capture_output=True, text=True, encoding="utf8")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_incomplete_source_never_starts_a_fresh_run(self):
        (self.outside / "incomplete").mkdir()
        result = self.cli("watch", "--assemble", "new run", "--resume", "incomplete")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unrecognized arguments", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.outside / "new run").exists())

    @unittest.skipUnless(shutil.which("pwsh"), "Needs pwsh")
    def test_unverified_loader_is_rejected_before_extraction(self):
        (self.outside / "unknown.zip").write_bytes(b"unexpected file")
        script = """
$ErrorActionPreference = 'Stop'
. (Join-Path $env:AUTOBOUND_TEST_ROOT 'scripts/Lovely.ps1')
Expand-AutoBoundLovely -ZipPath ./unknown.zip -Destination ./winmm.dll
"""
        result = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", script],
                                env=dict(os.environ, AUTOBOUND_TEST_ROOT=str(PROJECT)), cwd=self.outside,
                                capture_output=True, text=True, encoding="utf8")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unexpected Lovely archive", result.stderr)
        self.assertFalse((self.outside / "winmm.dll").exists())

    @unittest.skipUnless(os.name == "nt" and shutil.which("pwsh") and
                         (assemble.DEFAULT_GAME / "lua51.dll").is_file(), "Needs Windows, pwsh and Slotbound")
    def test_assembly_only_leaves_the_game_closed(self):
        run = self.outside / "new run"
        subprocess.run(["pwsh", "-NoProfile", "-File", str(PROJECT / "scripts/Watch.ps1"),
                        "-AssembleOnly", "-RunDir", str(run), "-Waves", "3"],
                       cwd=self.outside, capture_output=True, check=True)
        manifest = load(run / "manifest.json")
        program, options, pieces = assemble.compose(3)
        source = run / "mods" / assemble.MOD / "watch.lua"
        self.assertEqual(manifest["program"], digest(source))
        self.assertEqual(source.read_bytes(), program.encode())
        self.assertEqual(manifest["options"], options)
        self.assertEqual(manifest["files"], pieces)
        self.assertFalse((run / "winmm.dll").exists())
        self.assertFalse((run / "mods/watch.jsonl").exists())
