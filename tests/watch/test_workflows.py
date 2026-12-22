"""Replay multi-step choices through the native controller, including deliberate mismatches."""
import os
import tempfile
import unittest
from pathlib import Path

from autobound.core.records import load, read_lines
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.policy.roster_index import lua_value
from autobound.watch import assemble, receipts

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Workflows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        program, cls.options, _ = assemble.compose()
        cls.chunk = program.removesuffix("return true\n") + "TestWatch=Watch;TestExpedition=Expedition"

    def play(self, name, variation=False, error=None):
        folder = Path(__file__).parent
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        with Lua(DLL) as vm:
            vm.execute("package.loaded.lovely={mod_dir=" + lua_value(root.as_posix()) + "}")
            vm.execute((folder / "scene.lua").read_text(encoding="utf8"))
            vm.execute(self.chunk)
            vm.execute((folder / "workflows.lua").read_text(encoding="utf8"))
            vm.execute(f"testInteraction({lua_value(name)},{lua_value(variation)})")
        result = load(root / "result.json")
        events = list(read_lines(root / "watch.jsonl"))
        if error:
            self.assertEqual(result["reason"], "blocked")
            self.assertIn(error, result["detail"])
        else:
            self.assertEqual(result["reason"], "operator", (result, events[-2:]))
        return receipts.verify(events, result, self.options)

    def test_full_hand_and_changed_deferred_cards(self):
        result = self.play("replaceCore")
        self.assertEqual(list(result["transactions"]), ["core_defer", "inventory_open", "core_confirm",
                         "core_discard", "core_resume", "core_select", "core_skip"])
        self.assertEqual(self.play("replaceCore", True, "Deferred offer changed")["actions"], 4)
        self.assertEqual(self.play("replaceCore", "other", "Wrong core discarded")["actions"], 3)

    def test_reroll_discount_then_exit(self):
        out = self.play("rerollShop")
        self.assertEqual(out["shop_essence"], 5)
        self.assertEqual(out["actions"], 4)

    def test_stone_precedence_and_free_spin(self):
        out = self.play("spinStone")
        self.assertEqual(out["spin_gold"], 0)
        self.assertEqual(list(out["transactions"]), ["stone_open", "stone", "stone_spin"])

    def test_nudge(self):
        self.assertEqual(self.play("tryNudge")["transactions"], {"nudge": 1})

    def test_observed_discounts(self):
        self.assertEqual(self.play("checkDiscount")["actions"], 0)

    def test_already_armed_and_changed_wallet(self):
        out = self.play("armSpin")
        self.assertEqual(out["spin_gold"], 300)
        self.assertEqual(out["transactions"], {"arm": 3, "core_symbol": 1, "spin": 1})
        self.assertEqual(self.play("armSpin", True, "Spin changed")["actions"], 3)

    def test_intake(self):
        self.assertEqual(self.play("mergeByDrag")["actions"], 3)
        self.assertEqual(self.play("mergeByDrag", True, "preview differs")["actions"], 1)

    def test_promotion_and_awakening(self):
        out = self.play("rankAndAwaken")
        self.assertEqual(out["transactions"], {"promote": 2, "awaken": 1})
        for step, error in [("class", "Wrong class"), ("trait", "Wrong promotion"), ("awakening", "Wrong awakening")]:
            with self.subTest(step=step):
                self.play("rankAndAwaken", step, error)
