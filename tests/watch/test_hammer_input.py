"""Check one native request and receipt per Hammer stop on recorded strips."""
import gzip
import json
import os
import tempfile
import unittest
from pathlib import Path

from autobound.core.luajit import LIBRARY, LuaState, lua_value
from tests.watch import replay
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
        program = replay.compose()[0]
        target = Path(self.enterContext(tempfile.TemporaryDirectory()))
        folder = Path(__file__).parent
        self.vm = self.enterContext(LuaState(DLL))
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

    def test_missed_first_pass_still_stops_each_reel_once(self):
        late = 0
        for view in observations():
            out = self.vm.read_json("testHammer", dict(view, dt=1/5, jitter=True, slow=True))
            self.assertEqual(len(out["stops"]), 3)
            self.assertTrue(all(1 <= stop <= 64 for stop in out["stops"]))
            self.assertLess(out["seconds"], 12)
            late += bool(out.get("late"))
        self.assertGreater(late, 0)
