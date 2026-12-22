"""Check a normal move, press and release per Hammer stop on recorded strips."""
import gzip
import json
import os
import tempfile
import unittest
from pathlib import Path

from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.policy.roster_index import lua_value
from autobound.watch import assemble
from tests.watch.test_reconstruction import SAMPLE

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


def observations():
    intents = {}
    with gzip.open(SAMPLE, "rt", encoding="utf8") as stream:
        for line in stream:
            event = json.loads(line)
            data = event["data"]
            if data.get("kind") != "spin":
                continue
            if event["kind"] == "request":
                intents[data["id"]] = data["proposal"]["plan"]["target"]
            elif event["kind"] == "accepted" and "hammer" in data["receipt"]:
                yield dict(strips=data["receipt"]["hammer"]["strips"], target=intents[data["id"]])


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Timing(unittest.TestCase):
    def setUp(self):
        program = assemble.compose()[0]
        target = Path(self.enterContext(tempfile.TemporaryDirectory()))
        folder = Path(__file__).parent
        self.vm = self.enterContext(Lua(DLL))
        self.vm.execute("package.loaded.lovely={mod_dir=" + lua_value(target.as_posix()) + "}")
        self.vm.execute((folder / "scene.lua").read_text(encoding="utf8"))
        self.vm.execute(program.removesuffix("return true\n") + "TestWatch=Watch")
        self.vm.execute((folder / "hammer.lua").read_text(encoding="utf8"))

    def test_real_strips_at_different_rates(self):
        cases = list(observations())
        self.assertEqual(len(cases), 134)
        for hz in (30, 60, 144):
            for i, view in enumerate(cases):
                with self.subTest(hz=hz, case=i):
                    out = self.vm.read_json("testHammer", dict(view, dt=1/hz, jitter=True))
                    self.assertEqual(len(out["stops"]), 3)
                    self.assertLess(out["seconds"], 8)
                    self.assertGreaterEqual(min(out["stops"]), 6)

    def test_three_simultaneous_first_choices(self):
        for hz in (15, 30, 60, 144):
            out = self.vm.read_json("testHammer", dict(strips=["A"*64]*3, target="A", dt=1/hz))
            self.assertLess(out["seconds"], 1)
            self.assertGreaterEqual(min(out["stops"]), 56)
