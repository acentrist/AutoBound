"""Run the Windows player with only PowerShell and Windows on PATH."""
import csv
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from autobound.core.luajit import LuaState, lua_value
from autobound.core.records import digest, load, read_lines, write
from autobound.watch import assemble, checkpoints, player_inputs, receipts
from autobound.watch.performance import Performance
from autobound.workspace import PROJECT
from tests.watch import test_legacy_transfers, test_scene, test_workflows


class Inputs(unittest.TestCase):
    def test_player_inputs_match_the_reviewed_checkout(self):
        for path, expected in player_inputs.artifacts().items():
            self.assertEqual(path.read_bytes(), expected, "Refresh with python -m autobound player-inputs --write")


@unittest.skipUnless(os.name == "nt" and shutil.which("pwsh") and test_scene.DLL.is_file(),
                     "Needs Windows, pwsh and LuaJIT")
class Player(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="AutoBound (player) ")))
        self.spec = load(PROJECT / "runtime/inputs.json")

    def shell(self, command):
        shell = Path(shutil.which("pwsh"))
        system = Path(os.environ["SystemRoot"])
        path = os.pathsep.join(map(str, (shell.parent, system / "System32", system)))
        env = dict(os.environ, PATH=path, AUTOBOUND_ROOT=str(PROJECT))
        prelude = r"""
$ErrorActionPreference = 'Stop'
if (Get-Command python,python3,py,uv,dotnet -ErrorAction SilentlyContinue) { throw 'Unexpected dependency' }
$watch = Join-Path $env:AUTOBOUND_ROOT 'scripts\Watch.ps1'
"""
        result = subprocess.run([str(shell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", prelude + command],
                                cwd=self.work, capture_output=True, encoding="utf8", errors="replace", env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def stage(self, name, events, result, options, saved=None):
        # The Lua fixture supplies a dummy hash. Substitute the digest of the real test bytes.
        path = self.work / name
        mods = path / "mods"
        code = mods / assemble.MOD
        code.mkdir(parents=True)
        for source in ("watch.lua", "lovely.toml"):
            (code / source).write_text("-- test fixture\n", encoding="utf8")
        write(path / "manifest.json", dict(schema=1, mode="watch", options=options, game=self.spec["game"],
                                           program=digest(code / "watch.lua"), patch=digest(code / "lovely.toml")))
        if saved:
            slot = mods / saved.name
            shutil.copyfile(saved, slot)
            ref = next(e["data"] for e in reversed(events) if e["kind"] == "checkpoint")
            ref["sha256"] = digest(slot)
        if result:
            write(mods / "result.json", result)
        journal = b"".join(json.dumps(e, allow_nan=False).encode() + b"\n" for e in events)
        (mods / "watch.jsonl").write_bytes(journal)
        return path

    def scene(self, name, defeat=False):
        scene = test_scene.Scene()
        self.addCleanup(scene.doCleanups)
        if defeat:
            scene.test_game_over_ends_an_uncapped_run_once_without_restart_or_new_save()
        else:
            scene.session(False)
        ref = next(e["data"] for e in reversed(scene.events) if e["kind"] == "checkpoint")
        return self.stage(name, scene.events, scene.result, scene.options, scene.root / f"checkpoint-{ref['after']}.json")

    def compare(self, folder):
        clock, waves, units = Performance(), [], []
        expected = receipts.audit(folder, waves, units, performance=clock)
        self.assertEqual(load(folder / "session.json"), expected)
        self.assertEqual(load(folder / "timing.json"), clock.report())
        for name, rows in (("waves.csv", waves), ("formation.csv", units)):
            path = folder / name
            if not rows:
                self.assertFalse(path.exists())
                continue
            with path.open(encoding="utf8", newline="") as stream:
                actual = list(csv.DictReader(stream))
            self.assertEqual(len(rows), len(actual))
            for row, other in zip(rows, actual):
                self.assertEqual(list(row), list(other))
                for key, value in row.items():
                    if type(value) is float:
                        self.assertAlmostEqual(float(other[key]), value)
                    else:
                        self.assertEqual(other[key], str(value), key)

    def test_replay_actions_and_reports(self):
        self.scene("victory")
        self.scene("defeat", defeat=True)
        old = test_legacy_transfers.HistoricalTransfers.recorded()
        self.stage("previous-group", *test_legacy_transfers.journal(old, toggles=((9, True), (1, True), (9, False))))
        self.stage("previous-interrupted", *test_legacy_transfers.journal(old, interrupt=True))
        test_workflows.Workflows.setUpClass()
        for case in (("spinStone",), ("tryNudge",), ("torchNudge",), ("unusedNudge",), ("unusedNudge", "delayed"),
                     ("armSpin",), ("deferredSpin",), ("mergeByDrag",), ("mergeByDrag", "manual"), ("rankAndAwaken",),
                     ("chainedAwakening",), ("crowdedTransfer", "after_move"), ("savedLock",), ("singleConversion", True),
                     ("placeLastUnit",), ("replaceCore",), ("rerollShop",), ("previewShop", "unchanged"),
                     ("replaceCore", True, "Deferred offer changed")):
            workflow = test_workflows.Workflows()
            self.addCleanup(workflow.doCleanups)
            workflow.play(*case)
            self.stage("-".join(map(str, case)), *workflow.journal)
        self.shell(r"""
. (Join-Path $env:AUTOBOUND_ROOT 'scripts\Player.ps1')
foreach ($case in Get-ChildItem -Directory) {
    Write-Host $case.Name
    $null = $player.Report($case.FullName, $false)
}
""")
        for case in self.work.iterdir():
            with self.subTest(case.name):
                self.compare(case)

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_resume_and_interruption(self):
        session = self.scene("original")
        slot = session / "mods/checkpoint-2.json"
        original = digest(slot)
        history = session / "mods/watch.jsonl"
        log = history.read_bytes()
        (session / "mods/result.json").unlink()
        history.write_bytes(b"".join(log.splitlines(keepends=True)[:-1]) + b'{"data":"\xe2\x82')
        self.shell(r"""
$status = & $watch -Progress original | ConvertFrom-Json
if ($status.reason -ne 'unsealed' -or $status.checkpoint.after -ne 2) { throw 'Uncommitted progress' }
& $watch -AssembleOnly -RunDir 'next run' -Resume original
""")
        self.assertFalse((session / "session.json").exists())
        self.assertEqual(digest(slot), original)
        source = checkpoints.continuation(session, receipts.audit(session, progress=True), assemble.BUILD, 0)
        expected, settings, _ = assemble.compose(continuation=source)
        run = self.work / "next run"
        self.assertEqual((run / "mods/AutoBound/watch.lua").read_bytes(), expected.encode())
        self.assertEqual(load(run / "manifest.json")["options"], settings)

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_resume_rejects_defeat_corruption_or_wrong_delivery(self):
        self.scene("defeat", defeat=True)
        bad = self.scene("damaged") / "mods/checkpoint-2.json"
        bad.write_bytes(bad.read_bytes()[:-1] + b"?")
        log = self.scene("mismatch") / "mods/watch.jsonl"
        data = [json.loads(line) for line in log.read_bytes().splitlines()]
        next(e for e in data if e["kind"] == "delivery")["data"]["control"]["id"] = "wrong"
        log.write_bytes(b"".join(json.dumps(e).encode() + b"\n" for e in data))
        out = self.shell(r"""
foreach ($case in 'defeat', 'damaged', 'mismatch', '') {
    $rejected = $false
    try { & $watch -AssembleOnly -RunDir output -Resume $case }
    catch { $rejected = $true; Write-Host $_.Exception.Message }
    if (!$rejected -or (Test-Path -LiteralPath output)) { throw "Unexpected fallback for $case" }
}
$rejected = $false
try { & $watch -Verify mismatch } catch { $rejected = $true }
if (!$rejected -or (Test-Path -LiteralPath 'mismatch\session.json')) { throw 'Invalid report published' }
""")

        for reason in ("defeated run", "digest mismatch", "Unexpected delivery"):
            self.assertIn(reason, out)

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_update_policy_and_recorded_build(self):
        # Never change the Steam install. The alternate library contains only test copies.
        library = self.work / "example library/steamapps"
        game = library / "common/Slotbound"
        game.mkdir(parents=True)
        for name in self.spec["game"]:
            shutil.copyfile(assemble.DEFAULT_GAME / name, game / name)
        app = self.spec["app"]
        updated = str(int(self.spec["build"]) + 1)
        manifest = library / f"appmanifest_{app}.acf"
        manifest.write_text(f'"appid" "{app}"\n"installdir" "Slotbound"\n"buildid" "{updated}"\n"StateFlags" "4"\n')
        steam = self.work / "Steam/steamapps"
        steam.mkdir(parents=True)
        (steam / "libraryfolders.vdf").write_text(f'"path" {json.dumps(str(library.parent))}\n', encoding="utf8")
        self.scene("before")
        out = self.shell(r"""
$game = '.\example library\steamapps\common\Slotbound'
& $watch -AssembleOnly -SteamExe "$PWD\Steam\steam.exe" -RunDir metadata -Waves 2
Add-Content -LiteralPath "$game\Slotbound.dat" -Value 'content update'
& $watch -AssembleOnly -GameDir $game -RunDir content -Resume before
function Assert-RejectedInstallation {
    $rejected = $false
    try { & $watch -AssembleOnly -GameDir $game -RunDir rejected }
    catch { $rejected = $true; Write-Host $_.Exception.Message }
    if (!$rejected -or (Test-Path -LiteralPath rejected)) { throw 'Unexpected assembly' }
}
$acf = (Get-ChildItem -LiteralPath '.\example library\steamapps' -Filter '*.acf').FullName
$original = Get-Content -LiteralPath $acf -Raw
Set-Content -LiteralPath $acf -Value ($original.Replace('"StateFlags" "4"', '"StateFlags" "2"'))
Assert-RejectedInstallation
Set-Content -LiteralPath $acf -Value ($original.Replace('"Slotbound"', '"Other"'))
Assert-RejectedInstallation
$catalog = (Get-Content -LiteralPath metadata\manifest.json -Raw | ConvertFrom-Json).catalog
Set-Content -LiteralPath $acf -Value ($original.Replace(([int]$catalog+1).ToString(), $catalog))
Assert-RejectedInstallation
Set-Content -LiteralPath $acf -Value $original
$archive = Join-Path $game 'Slotbound.dat'
$originalHeader = Get-Content -LiteralPath $archive -AsByteStream -TotalCount 1
function Set-TestHeader([byte]$Byte) {
    $file = [IO.File]::OpenWrite((Resolve-Path -LiteralPath $archive).Path)
    try { $file.WriteByte($Byte) } finally { $file.Dispose() }
}
Set-TestHeader 0
Assert-RejectedInstallation
Set-TestHeader $originalHeader
Add-Content -LiteralPath "$game\love.dll" -Value 'unknown engine'
Assert-RejectedInstallation
""")
        self.assertIn("newer than catalog", out)
        for folder in ("metadata", "content"):
            info = load(self.work / folder / "manifest.json")
            self.assertEqual(info["catalog"], self.spec["build"])
            self.assertEqual(info["options"]["build"], updated)
            self.assertEqual(info["game"]["Slotbound.dat"] == self.spec["game"]["Slotbound.dat"], folder == "metadata")
        self.assertEqual(info["options"]["resume"]["after"], 2)
        # Exercise a new build ID through the generated program, journal and native checkpoint.
        run = self.work / "metadata"
        mods = run / "mods"
        with LuaState(test_scene.DLL) as vm:
            vm.execute("package.loaded.lovely={mod_dir=" + lua_value(mods.as_posix()) + "}")
            vm.execute(Path(test_scene.__file__).with_name("scene.lua").read_text(encoding="utf8"))
            vm.execute("initialSpeed=3")
            vm.execute((mods / "AutoBound/watch.lua").read_text(encoding="utf8"))
            vm.execute("testFrames()")
        events = list(read_lines(mods / "watch.jsonl"))
        ref = next(e["data"] for e in reversed(events) if e["kind"] == "checkpoint")
        slot = mods / "checkpoint-2.json"
        self.assertEqual(load(slot)["build"], updated)
        ref["sha256"] = digest(slot)
        (mods / "watch.jsonl").write_bytes(b"".join(json.dumps(e).encode() + b"\n" for e in events))
        summary = json.loads(self.shell("& $watch -Verify metadata"))
        self.assertEqual(summary["checkpoint"], ref)
