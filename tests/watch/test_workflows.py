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

    def play(self, name, variation=False, error=None, *, bulk=True):
        folder = Path(__file__).parent
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        with Lua(DLL) as vm:
            vm.execute("package.loaded.lovely={mod_dir=" + lua_value(root.as_posix()) + "}")
            vm.execute((folder / "scene.lua").read_text(encoding="utf8"))
            if bulk:
                chunk, options = self.chunk, self.options
            else:
                program, options, _ = assemble.compose(bulk=False)
                chunk = program.removesuffix("return true\n") + "TestWatch=Watch;TestExpedition=Expedition"
            vm.execute(chunk)
            vm.execute((folder / "hold_field.lua").read_text(encoding="utf8"))
            vm.execute((folder / "workflows.lua").read_text(encoding="utf8"))
            vm.execute(f"testInteraction({lua_value(name)},{lua_value(variation)})")
        result = load(root / "result.json")
        events = list(read_lines(root / "watch.jsonl"))
        self.journal = events, result, options
        self.progress = (root / "progress.txt").read_text(encoding="utf8")
        if error:
            self.assertEqual(result["reason"], "blocked")
            self.assertIn(error, result["detail"])
            self.diagnostic = load(root / "blocked.json")
        else:
            self.assertEqual(result["reason"], "operator", (result, events[-2:]))
        return receipts.verify(events, result, options)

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
        self.assertIn("Bought " + assemble.labels()["item"]["51"] + " Lv1 | 6 Essence left", self.progress)

    def test_current_unwanted_or_sold_shop_stock_can_stay_closed(self):
        for state in ("unchanged", "sold"):
            with self.subTest(state=state):
                self.assertEqual(self.play("previewShop", state)["actions"], 0)
                skips = [e["data"]["shopSkipped"] for e in self.journal[0] if "shopSkipped" in e["data"]]
                self.assertEqual([s["cycle"] for s in skips], [0])
                skips[0]["cycle"] += 1
                with self.assertRaisesRegex(ValueError, "shop preview"):
                    receipts.verify(*self.journal)

    def test_redraw_new_balance_or_uncertain_stock_opens_the_shop(self):
        for state in ("funds", "manual", "free", "paid", "stale", "absent", "incomplete",
                      "unknown", "transition", "animating"):
            with self.subTest(state=state):
                self.assertEqual(self.play("previewShop", state)["transactions"], {"shop_open": 1})

    def test_shop_does_not_buy_a_replaced_preview(self):
        self.assertEqual(self.play("previewShop", "updated")["transactions"],
                         {"shop_open": 1, "shop_close": 1})

    def test_no_skip_button(self):
        self.assertEqual(self.play("constrainedCore")["transactions"], {"core_select": 1})
        self.assertEqual(self.play("constrainedCore", True)["transactions"], {"core_park": 1})

    def test_every_three_card_nudge_hand_without_skip_or_redraw(self):
        self.assertEqual(self.play("everyOpeningHand")["actions"], 0)

    def test_stone_precedence_and_free_spin(self):
        out = self.play("spinStone")
        self.assertEqual(out["spin_gold"], 0)
        self.assertEqual(list(out["transactions"]), ["stone_open", "stone", "stone_spin"])

    def test_nudge(self):
        self.assertEqual(self.play("tryNudge")["transactions"], {"nudge": 1})

    def test_nudge_waits_for_pre_spin_and_column_but_not_summon_messages(self):
        self.assertEqual(self.play("tryNudge", "banner")["transactions"], {"nudge": 1})

    def test_one_nudge_then_a_torch_reroll(self):
        self.assertEqual(self.play("torchNudge")["transactions"], {"nudge": 1})
        for fault, text in [("missing", "Unexpected Torch"), ("protected", "Protected Torch cell"),
                            ("counter", "Nudge spin changed")]:
            with self.subTest(fault=fault):
                self.assertEqual(self.play("torchNudge", fault, text)["actions"], 0)

    def test_checked_spin_waits_for_counters_without_spending_twice(self):
        report = self.play("deferredSpin")
        self.assertEqual(report["transactions"], {"spin": 1})
        self.assertEqual(report["spin_gold"], 100)
        for case, text in [("double", "Unexpected spin"), ("charge", "Unexpected spin"),
                           ("timeout", "Unsettled reel sequence")]:
            with self.subTest(case=case):
                self.assertEqual(self.play("deferredSpin", case, text)["actions"], 1)
                self.assertEqual(self.diagnostic["spinCounters"]["index"], 0)

    def test_unacknowledged_nudge_keeps_both_observations(self):
        result = self.play("tryNudge", True, "No receipt for nudge")
        self.assertEqual(result["actions"], 0)
        first, after, last = (self.diagnostic[k] for k in ("nudgeBefore", "nudgeAfter", "nudgeTimeout"))
        self.assertLess(first["frame"], after["frame"])
        self.assertLess(after["frame"], last["frame"])
        self.assertEqual(first["grid"], last["grid"])
        self.assertFalse(after["active"])

    def test_observed_discounts(self):
        self.assertEqual(self.play("checkDiscount")["actions"], 0)

    def test_already_armed_and_changed_wallet(self):
        out = self.play("armSpin")
        self.assertEqual(out["spin_gold"], 300)
        self.assertEqual(out["transactions"], {"arm": 3, "core_symbol": 1, "spin": 1})
        self.assertEqual(self.play("armSpin", True, "Spin changed")["actions"], 3)

    def test_resumed_inventory_must_be_visible_and_still_in_the_same_slot(self):
        self.assertEqual(self.play("armSpin", "slide")["transactions"]["arm"], 3)
        self.assertEqual(self.play("armSpin", "swapped", "Equipped core changed")["actions"], 0)

    def test_only_held_unit_disappears_from_controller_targets(self):
        self.assertEqual(self.play("placeLastUnit")["transactions"], {"place": 1})
        self.assertEqual(self.play("placeLastUnit", "hidden")["actions"], 0)
        for step, error in [("shop", "Lost control"), ("replaced", "Stale control"), ("released", "Lost control")]:
            with self.subTest(step=step):
                self.assertEqual(self.play("placeLastUnit", step, error)["actions"], 0)

    def test_intake(self):
        result = self.play("mergeByDrag")
        self.assertEqual(result["actions"], 3)
        self.assertIn("Slayer #1 | Relentless Lv1 | insert", self.progress)
        self.assertEqual(result["absorption"]["individual_reasons"], {"insert": 1})
        self.assertEqual(result["absorption"]["individual_with_hold_control"], {})
        self.assertEqual(self.play("mergeByDrag", True, "preview differs")["actions"], 1)
        self.assertEqual(self.play("mergeByDrag", "hidden", "unit unavailable")["actions"], 1)
        self.assertEqual(self.play("mergeByDrag", "stop")["actions"], 1)

    def test_protect_whole_group_then_release_only_the_reserve(self):
        out = self.play("protectTransfers")
        self.assertEqual(out["transactions"], {"absorb_lock": 9})
        metrics = out["absorption"]
        self.assertEqual((metrics["locks"], metrics["unlocks"]), (8, 1))
        self.assertGreater(metrics["lock_s"], 0)
        self.assertEqual(self.play("protectTransfers", "offline")["actions"], 0)
        out = self.play("protectTransfers", "hidden")
        self.assertEqual(out["absorption"]["locks"], 0)
        self.assertEqual(out["absorption"]["skipped"], {"lock": 1})
        self.assertEqual(self.play("protectTransfers", "stop")["actions"], 0)

    def test_a_changed_or_unconfirmed_lock_cannot_authorize_a_hold(self):
        for fault, reason in [("stale", "Stale control"), ("wrong", "wrong lock"), ("lost", "No receipt")]:
            with self.subTest(fault=fault):
                self.assertEqual(self.play("protectTransfers", fault, reason)["actions"], 0)

    def test_native_lock_targets_only_a_visible_matching_badge_and_restores_draw(self):
        self.assertEqual(self.play("nativeLock")["transactions"], {"absorb_lock": 2})
        for fault in ("disabled", "other"):
            self.assertEqual(self.play("nativeLock", fault)["absorption"]["skipped"], {"lock": 1})
        self.assertEqual(self.play("nativeLock", "stop")["actions"], 0)

    def test_native_hold_only_keeps_absorb_down_until_both_controls_close(self):
        self.assertEqual(self.play("heldTransfers", "native")["absorption"]["grouped"], 10)
        self.assertEqual(self.play("heldTransfers", "native-stop")["actions"], 1)
        self.assertEqual(self.play("heldTransfers", "native-missing")["absorption"]["individual"], 1)
        for fault, why in (("native-wrong", "Wrong hold badge"), ("native-refused", "Native hold did not start")):
            self.assertEqual(self.play("heldTransfers", fault, why)["actions"], 1)

    def test_hold_commits_once_or_falls_back_before_delivery(self):
        out = self.play("heldTransfers")
        self.assertEqual(out["transactions"], {"absorb_drag": 1, "bulk_intake": 1})
        self.assertEqual(out["absorption"]["grouped"], 10)
        self.assertIn("Held absorb | 10 conversions | Lv330", self.progress)
        self.assertEqual(self.play("heldTransfers", "late")["absorption"]["grouped"], 10)
        for fault in ("hidden", "changed", "unlocked", "off"):
            with self.subTest(fault=fault):
                out = self.play("heldTransfers", fault, bulk=fault != "off")
                self.assertEqual(out["transactions"], {"absorb_drag": 1, "intake": 1})
                self.assertEqual(out["absorption"]["mode"], "individual" if fault == "off" else "hold")
                reason = "button" if fault == "hidden" else "eligibility"
                self.assertEqual(out["absorption"]["skipped"], {} if fault == "off" else {reason: 1})
                reason = "disabled" if fault == "off" else reason
                self.assertEqual(out["absorption"]["individual_reasons"], {reason: 1})
                self.assertEqual(out["absorption"]["individual_with_hold_control"],
                                 {} if fault == "hidden" else {reason: 1})

    def test_stale_hold_partial_and_wrong_donor_cannot_retry(self):
        for fault, why in [("stale", "Stale control"), ("interrupted", "Incomplete bulk"),
                           ("wrong", "Protected unit"), ("stop", None)]:
            with self.subTest(fault=fault):
                out = self.play("heldTransfers", fault, why)
                self.assertEqual(out["transactions"], {"absorb_drag": 1})
                self.assertEqual(out["absorption"]["grouped"], 0)

    def test_visible_hold_does_not_override_first_donor_group_size_or_cost(self):
        for fault, reason in (("first", "first Bloodline"), ("few", "fewer than 4 compatible"),
                              ("cost", "lock cost")):
            with self.subTest(fault=fault):
                out = self.play("heldTransfers", fault)
                self.assertEqual(out["transactions"], {"absorb_drag": 1, "intake": 1})
                self.assertEqual(out["absorption"]["individual_with_hold_control"], {reason: 1})
                self.assertEqual(out["absorption"]["skipped"], {})
                self.assertIn(f"Single | Seraph #2 Lv312 | {reason}", self.progress)
                if fault == "cost":
                    self.assertIn("10 donors, 8 new locks, 2 expected releases", self.progress)
                    record = next(e["data"]["receipt"] for e in self.journal[0]
                                  if e["kind"] == "accepted" and e["data"]["name"] == "intake")
                    cost = record["lockEstimate"]
                    self.assertEqual(cost, dict(donors=10, locks=8, releases=2))
                    for key, invalid in (("donors", 3), ("donors", 12), ("locks", 1),
                                         ("releases", 9), ("releases", True)):
                        record["lockEstimate"] = {**cost, key: invalid}
                        with self.assertRaisesRegex(ValueError, "lock estimate"):
                            receipts.verify(*self.journal)
                    record.pop("lockEstimate")
                    self.assertEqual(receipts.verify(*self.journal), out)

    def test_offset_and_delayed_contact_use_one_lift_and_one_confirmed_intake(self):
        for variant in ("offset", "arrival"):
            with self.subTest(variant=variant):
                self.assertEqual(self.play("mergeByDrag", variant)["transactions"],
                                 {"absorb_mode": 1, "absorb_drag": 1, "intake": 1})

    def test_missing_or_wrong_contact_never_drops(self):
        for variant, contacts in [("miss", 0), ("another", 1)]:
            with self.subTest(variant=variant):
                out = self.play("mergeByDrag", variant, "No matching absorption target")
                self.assertEqual(out["transactions"], {"absorb_mode": 1})
                self.assertEqual(self.diagnostic["unmatched"]["contacts"], contacts)

    def test_promotion_and_awakening(self):
        out = self.play("rankAndAwaken")
        self.assertEqual(out["transactions"], {"promote": 2, "awaken": 1})
        self.assertIn("Promoted to Seraph", self.progress)
        self.assertIn("Awakening 1 | Long Reach", self.progress)
        for step, error in [("class", "Wrong class"), ("trait", "Wrong promotion"), ("awakening", "Wrong awakening")]:
            with self.subTest(step=step):
                self.play("rankAndAwaken", step, error)

    def test_wait_for_second_awakening_before_moving_the_roster(self):
        out = self.play("chainedAwakening")
        self.assertEqual(out["transactions"], {"promote": 2, "awaken": 2})
        timed_out = self.play("chainedAwakening", True, "Waiting for awakening offer")
        self.assertEqual(timed_out["transactions"], {"promote": 2, "awaken": 1})
