"""Private save envelopes, file integrity and data-only Lua round trips."""
import hashlib
import json
import os
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from autobound.core.records import load, read_lines
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.policy.roster_index import lua_value
from autobound.watch import assemble, checkpoints
from autobound.workspace import source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


class Checkpoints(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.mods = self.root / "mods"
        self.mods.mkdir()
        self.slot = self.mods / "checkpoint-7.json"
        grid = {f"#{i}": {"#1": "W", "#2": "Joker", "#3": "A"} for i in (1, 2, 3)}
        unit = dict(sym="W", grade="rare", rank=1, absorbLV=5, absorbLocked=True)
        data = dict(machine="nudge", endless={"seed": 31}, slot={"grid": grid},
                    economy=dict(coins=375, jungsu=3, freeSpinCredits=0, spinsLeft=6),
                    battlefield=dict(baseHP=7, rosterUnits={"#1": unit}))
        native = dict(version=1, difficulty=3, wave=8, stage=1, state=data)
        native.update({"#4": 1, "##2": "text"})
        row = dict(id=14, symbol="W", rank=1, grade="rare", level=5)
        state = dict(seed=31, field=dict(wave=7, pressure=False, units=[row]), grid="WJAWJAWJA",
                     owned=[14], last=21, detail=[dict(locked=True)], gold=375, essence=3, credits=0, spins=6)
        self.saved = dict(schema=1, build=assemble.BUILD, stage=1, endless=True, machine="nudge",
                          after=7, hp=7, state=state, slot=native)
        self.ref = self.save(self.saved)

    def save(self, record):
        data = json.dumps(record).encode()
        self.slot.write_bytes(data)
        return dict(after=7, hp=7, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))

    def test_read_only_the_last_committed_file(self):
        (self.mods / "checkpoint-8.json.tmp").write_bytes(b"{")
        (self.mods / "checkpoint-8.json").write_bytes(b"{}")
        self.assertEqual(checkpoints.read_checkpoint(self.root, self.ref, assemble.BUILD), self.saved)
        self.slot.write_bytes(b"x" * self.ref["bytes"])
        with self.assertRaisesRegex(ValueError, "digest"):
            checkpoints.read_checkpoint(self.root, self.ref, assemble.BUILD)
        self.slot.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "truncated"):
            checkpoints.read_checkpoint(self.root, self.ref, assemble.BUILD)

    def test_reject_wrong_stage_machine_wave_and_malformed_index(self):
        for key, value in {"schema": 2, "stage": 2, "endless": False, "machine": "blast", "after": 8,
                           "hp": 5, "slot": {}, "build": "other"}.items():
            with self.subTest(key), self.assertRaisesRegex(ValueError, "Wrong private checkpoint"):
                ref = self.save({**self.saved, key: value})
                checkpoints.read_checkpoint(self.root, ref, assemble.BUILD)
        for index in ("#-0", "#abc", "#1.5", "#12345678901234567", "#01"):
            with self.subTest(index), self.assertRaisesRegex(ValueError, "index"):
                checkpoints.slot_literal({index: 1})

    def test_a_private_checkpoint_must_be_linked_to_the_correct_session(self):
        manifest = dict(options=dict(build=assemble.BUILD), mode="watch", game={"test": "fixture"})
        (self.root / "manifest.json").write_text(json.dumps(manifest))
        report = dict(reason="operator", observed_losses=0, checkpoint=self.ref, checkpoint_owned=[14])
        source = checkpoints.continuation(self.root, report, assemble.BUILD, 8)
        program, options, _ = assemble.compose(8, continuation=source)
        self.assertEqual(options["resume"], self.ref)
        self.assertNotIn("slot", options["resume"])
        self.assertIn('Watch.privateSlot={["#2"]="text",[4]=1,', program)
        with self.assertRaisesRegex(ValueError, "inspect"):
            assemble.compose(8, inspect=True, continuation=source)
        for change, target in (({"reason": "defeat"}, 0), ({"observed_losses": 1}, 8),
                               ({"reason": "unsealed", "terminal": True}, 8),
                               ({"checkpoint": None}, 8), ({"checkpoint_owned": []}, 8), ({}, 7), ({}, 3)):
            with self.subTest(change=change, target=target), self.assertRaises(ValueError):
                checkpoints.continuation(self.root, dict(report, **change), assemble.BUILD, target)

    def test_a_new_digest_does_not_hide_a_different_native_field(self):
        for path, value in (("slot.version", 2), ("slot.stage", 2), ("slot.difficulty", 1), ("slot.wave", 7),
                            ("slot.state.machine", "blast"), ("slot.state.endless.seed", 55),
                            ("slot.state.economy.coins", 380), ("slot.state.battlefield.baseHP", 6),
                            ("slot.state.battlefield.rosterUnits.#1.absorbLocked", False),
                            ("slot.state.battlefield.rosterUnits.#1.rank", 2), ("state.grid", "A" * 9),
                            ("state.last", 10), ("state.owned", [11]), ("state.owned", [14, 14]),
                            ("state.field", {}), ("slot.state.slot.grid", {})):
            record = deepcopy(self.saved)
            target = record
            *prefix, field = path.split(".")
            for key in prefix:
                target = target[key]
            target[field] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                checkpoints.read_checkpoint(self.root, self.save(record), assemble.BUILD)

    def test_latest_stays_within_the_launchers_private_folder(self):
        with self.assertRaisesRegex(ValueError, "No private checkpoint"):
            checkpoints.latest(self.root)
        for name in ("watch-main", "watch-incomplete", "unrelated"):
            directory = self.root / name
            (directory / "mods").mkdir(parents=True)
            (directory / "manifest.json").write_text("{}")
            suffix = ".tmp" if name == "watch-incomplete" else ""
            (directory / "mods" / ("checkpoint-8.json" + suffix)).write_text("{}")
        self.assertEqual(checkpoints.latest(self.root), self.root / "watch-main")

    @unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
    def test_complete_replacement_and_sparse_round_trip(self):
        path = lua_value(self.mods.as_posix())
        with Lua(DLL) as vm:
            vm.execute(f"package.loaded.lovely={{mod_dir={path}}};Watch={{build='{assemble.BUILD}'}}")
            vm.execute("""
            love={timer={getTime=function()return 0 end},data={
               hash=function(k,bytes)assert(k=="sha256");return bytes end,
               encode=function()return string.rep("0",64)end}}
            """)
            vm.execute(source_file("Watch/00_journal.lua").read_text(encoding="utf8") + "\n" +
                       source_file("Watch/06_checkpoint.lua").read_text(encoding="utf8"))
            vm.execute("""
            Watch.isolated=true;Watch.hp=7;Watch.check=function()assert(Watch.isolated)end
            value={[0]={x=1},[79]="wide",["#79"]="literal",["79"]="string",[-2]=false,empty={}}
            Watch.closed=5;Watch.storeCheckpoint(value,{})
            Watch.closed=6;Watch.pending={};assert(not pcall(Watch.storeCheckpoint,value,{}));Watch.pending=nil
            local cycle={};cycle[1]=cycle;assert(not pcall(Watch.storeCheckpoint,cycle,{}))
            """)
            self.assertTrue((self.mods / "checkpoint-5.json").is_file())
            vm.execute("Watch.storeCheckpoint(value,{})")
            self.assertFalse((self.mods / "checkpoint-5.json").exists())
            file = self.mods / "checkpoint-6.json"
            receipt = list(read_lines(self.mods / "watch.jsonl"))[-1]
            self.assertEqual(receipt["kind"], "checkpoint")
            self.assertEqual(receipt["data"]["bytes"], file.stat().st_size)
            data = load(file)["slot"]
            data['"] = 0 } rogue = 1 --'] = '"] = 0 } rogue = 2 --'
            vm.execute("restored=" + checkpoints.slot_literal(data))
            vm.execute("""
            assert(rogue==nil and restored[0].x==1 and restored[79]=="wide"and restored["#79"]=="literal"
                   and restored["79"]=="string"and restored[-2]==false and not next(restored.empty))
            """)
