"""Exercise the player ZIP in a directory outside the source checkout."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from autobound.checks.package_watch import pack
from autobound.core.records import digest, load
from autobound.watch import assemble


class PlayerPackage(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="AutoBound test ")))
        self.archive = self.root / "player.zip"
        self.summary = pack(self.archive)
        with zipfile.ZipFile(self.archive) as archive:
            self.assertIsNone(archive.testzip())
            archive.extractall(self.root)
        self.player = self.root / "AutoBound"
        self.manifest = load(self.player / "WatchPackage.json")

    def test_files_and_reproducible_exclusive_output(self):
        with self.assertRaises(FileExistsError):
            pack(self.archive)
        self.assertEqual(self.summary["sha256"], digest(self.archive))
        self.assertEqual(self.summary["sha256"], pack(self.root / "second.zip")["sha256"])
        self.assertEqual(self.manifest["build"], assemble.BUILD)
        self.assertEqual(len(self.manifest["files"]) + 1, self.summary["files"])
        for name, expected in self.manifest["files"].items():
            self.assertEqual(digest(self.player / name), expected, name)
            self.assertFalse({"tests", "studies", "runs", "raw", "experiments", "capture", "simulator"}
                             .intersection(Path(name).parts), name)
            self.assertNotIn(Path(name).suffix.lower(), {".exe", ".dll", ".dat", ".png", ".log", ".gz"})
        for name in ("AutoBound.cmd", "Resume.cmd", "README.md", "scripts/Watch.ps1", "scripts/Workspace.ps1"):
            self.assertIn(name, self.manifest["files"])

    def test_extracted_player_assembles_identical_lua(self):
        def python(*args):
            return subprocess.check_output([sys.executable, "-B", "-E", "-s", "-X", "utf8", *args], cwd=self.player)

        help_text = python("-m", "autobound", "--help")
        self.assertIn(b"watch", help_text)
        self.assertNotIn(b"expedition", help_text)
        options = python("-m", "autobound", "watch", "--help")
        self.assertIn(b"--no-pointer", options)
        self.assertNotIn(b"--no-bulk", options)
        self.assertIn(b"--resume", options)
        index = json.loads(python("ab.py", "lua-sources"))
        self.assertTrue(all(Path(path).is_relative_to(self.player.resolve()) for path in index.values()))
        self.assertEqual({key for key in index if key.startswith("Watch/")},
                         {*assemble.PLATFORM, *assemble.CONTROLS, assemble.TOML})
        fingerprints = json.loads(python("-c", """
import hashlib, json
from autobound.watch.assemble import compose
print(json.dumps([hashlib.sha256(compose(w, pointer=p)[0].encode()).hexdigest()
                  for w, p in [(0, True), (151, True), (3, True), (3, False)]]))
"""))
        self.assertEqual(self.manifest["program"], fingerprints[0])
        self.assertNotEqual(fingerprints[2], fingerprints[3])
        for i, (waves, pointer) in enumerate([(0, True), (151, True), (3, True), (3, False)]):
            program, _, _ = assemble.compose(waves, pointer=pointer)
            self.assertEqual(hashlib.sha256(program.encode()).hexdigest(), fingerprints[i])

    def test_missing_checkpoint_does_not_start_a_different_run(self):
        dest = self.root / "new run"
        result = subprocess.run([sys.executable, "-B", "-E", "-s", "-m", "autobound", "watch",
                                 "--assemble", str(dest), "--resume", "latest"], cwd=self.player, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"No private checkpoint", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        self.assertFalse(dest.exists())
