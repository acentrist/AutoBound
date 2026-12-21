"""Assemble the real watch chunk and run it against a tiny deterministic frame fixture."""
import os
import re
import tempfile
import unittest
from pathlib import Path

from autobound.core.records import load, read_lines
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.policy.roster_index import lua_value
from autobound.watch import assemble, receipts

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


class WatchBoundary(unittest.TestCase):
    def test_only_the_event_path(self):
        program, cfg, files = assemble.compose()
        self.assertEqual(cfg["waves"], 0)
        self.assertFalse(cfg["trace"])
        self.assertFalse(cfg["inspect"])
        self.assertNotIn("Expedition/24_hammer.lua", files)
        self.assertTrue(all(not k.startswith(("Practice/", "Lab/", "Clock/", "Sprint/")) for k in files))
        for pattern in (r"slot:", r"\bb:", r"\blove\.(mousepressed|update|mousemoved|keypressed|mousereleased)\b",
                        r"love\.timer\.(?!getTime)", r"math\.random", r"\bdebug\.", r"hitTest",
                        r"requestHammerFateStop", r"__slotRequest", r"battleFastForwardLevel\s*=[^=]",
                        r"(?:u|donor|host)\.[xy]\s*=[^=]", r"love\.mouse\.", r"setPosition\("):
            self.assertIsNone(re.search(pattern, program), pattern)
        self.assertEqual(program.count("love.event.push("), 1)

    def test_invalid_horizon(self):
        for n in (-1, 10000, 3.5, True):
            with self.assertRaisesRegex(ValueError, "horizon"):
                assemble.compose(n)


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Scene(unittest.TestCase):
    def session(self, inspect):
        program, options, _ = assemble.compose(2, inspect=inspect)
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        source = Path(__file__).with_name("scene.lua").read_text(encoding="utf8")
        with Lua(DLL) as v:
            v.execute("package.loaded.lovely={mod_dir=" + lua_value(root.as_posix()) + "}")
            v.execute(source)
            v.execute(program)
            v.execute("testFrames()")
        events = list(read_lines(root / "watch.jsonl"))
        result = load(root / "result.json")
        self.assertNotEqual(result["reason"], "blocked", (result, events[-4:]))
        self.waves = []
        return receipts.verify(events, result, options, self.waves)

    def test_full_flow_and_second_wave(self):
        report = self.session(False)
        self.assertEqual(report["reason"], "horizon")
        self.assertEqual(report["waves"], 2)
        self.assertEqual((report["observed_wins"], report["observed_losses"], report["without_result"]), (1, 0, 1))
        self.assertEqual(report["last_3x"], 2)
        self.assertEqual([r["result"] for r in self.waves], ["win", "unknown"])
        self.assertEqual([r["purchases"] for r in self.waves], [0, 1])
        self.assertTrue(all(r["native_3x"] and r["spins"] == r["paid"] == 1 for r in self.waves))
        actions = report["transactions"]
        self.assertEqual(actions["shop_buy"], 1)
        self.assertEqual(actions["spin"], 2)
        self.assertEqual(actions["speed"], 2)
        self.assertEqual(actions["hire_pick"], 1)

    def test_inspection_only(self):
        r = self.session(True)
        self.assertEqual(r["reason"], "inspected")
        self.assertEqual(r["actions"], 0)
        self.assertFalse(self.waves)
