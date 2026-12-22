"""Replay multi-step choices through the native controller, including deliberate mismatches."""
import os
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from autobound.core.records import load, read_lines
from autobound.core.luajit import LIBRARY, LuaState, lua_value
from autobound.policy.menus import sources
from autobound.watch import assemble, receipts
from autobound.watch.performance import Performance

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
        with LuaState(DLL) as vm:
            vm.execute("package.loaded.lovely={mod_dir=" + lua_value(root.as_posix()) + "}")
            vm.execute((folder / "scene.lua").read_text(encoding="utf8"))
            chunk, options = self.chunk, self.options
            if name == "savedLock":
                ref = dict(after=1, hp=7, bytes=100, sha256="a"*64)
                slot = dict(stage=1, difficulty=3, wave=2,
                            state=dict(machine="nudge", battlefield=dict(baseHP=7)))
                record = dict(ref=ref, data=dict(state={}, slot=slot))
                program, options, _ = assemble.compose(continuation=record)
                chunk = program.removesuffix("return true\n") + "TestWatch=Watch;TestExpedition=Expedition"
            vm.execute(chunk)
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
        self.assertIn("Bought " + sources()["items_stage1"]["51"]["name_en"] + " Lv1 | 6 Essence left", self.progress)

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
        events, result, options = self.journal
        for event in events:
            if event["kind"] in ("request", "delivery"):
                c = event["data"]["control"]
                self.assertEqual(c, dict(id="nudge1", screen="field", via="target"))
                c.update(via="action", command="nudge1")
        with self.assertRaisesRegex(ValueError, "controller method"):
            receipts.verify(events, result, options)
        legacy = {k: v for k, v in options.items() if k not in ("controls", "absorption")}
        legacy["bulk"] = True
        events[0]["data"] = legacy
        self.assertEqual(receipts.verify(events, result, legacy)["transactions"], {"nudge": 1})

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

    def test_unused_nudge_needs_continuous_availability_and_never_repeats(self):
        self.assertEqual(self.play("unusedNudge")["transactions"], {"nudge_unused": 1})
        events, result, options = self.journal
        self.assertEqual(sum(e["kind"] == "delivery" for e in events), 1)
        self.assertIn("Skipping for this wave", self.progress)
        clock = Performance()
        receipts.verify(clock.track(events), result, options)
        self.assertEqual(set(clock.report()["actions"]), {"nudge_unused"})
        for key, value in (("elapsed", .1), ("frames", 42), ("before", {}), ("after", {})):
            altered = deepcopy(events)
            proof = next(e["data"]["receipt"]["unused"] for e in altered if e["kind"] == "accepted")
            proof[key] = value
            with self.assertRaisesRegex(ValueError, "Nudge"):
                receipts.verify(altered, result, options)
        again = deepcopy(next(e for e in events if e["kind"] == "request"))
        again.update(n=events[-1]["n"], frame=events[-1]["frame"]+1, t=events[-1]["t"]+.1)
        again["data"]["action"] = 2
        with self.assertRaisesRegex(ValueError, "Repeated unused Nudge"):
            receipts.verify(events[:-1] + [again], None, options, progress=True)

    def test_nudge_can_settle_late_but_any_transient_change_prevents_an_unused_receipt(self):
        self.assertEqual(self.play("unusedNudge", "delayed")["transactions"], {"nudge": 1})
        self.assertEqual(self.play("unusedNudge", "late", "Unexpected late Nudge")["actions"], 1)
        self.assertEqual(self.play("unusedNudge", "roster", "Field changed")["actions"], 0)
        for variant in ("animation", "board", "column", "money"):
            with self.subTest(variant=variant):
                self.assertEqual(self.play("unusedNudge", variant, "No receipt for nudge")["actions"], 0)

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
        self.assertEqual(result["absorption"]["individual"], 1)
        self.assertEqual(result["absorption"]["mode"], "individual")
        self.assertEqual(self.play("mergeByDrag", True, "preview differs")["actions"], 1)
        self.assertEqual(self.play("mergeByDrag", "hidden", "unit unavailable")["actions"], 1)
        self.assertEqual(self.play("mergeByDrag", "stop")["actions"], 1)

    def test_only_the_confirmed_donor_when_both_buttons_are_available(self):
        for available in (True, False):
            out = self.play("singleConversion", available)
            self.assertEqual(out["transactions"], {"absorb_drag": 1, "intake": 1})
            self.assertEqual(out["absorption"]["individual"], 1)
            self.assertNotIn("grouped", out["absorption"])
            self.assertIn("Converted | Seraph #2 Lv312", self.progress)
        self.assertEqual(self.play("mergeByDrag", "locked", "external lock")["actions"], 1)

    def test_previous_save_can_release_only_its_own_donor(self):
        out = self.play("savedLock")
        self.assertEqual(out["transactions"]["absorb_lock"], 1)
        self.assertEqual(out["absorption"]["unlocks"], 1)
        self.assertGreater(out["absorption"]["lock_s"], 0)
        self.assertEqual(self.play("savedLock", "stop")["actions"], 4)
        for fault, reason in (("stale", "Stale control"), ("wrong", "wrong lock"), ("lost", "No receipt"),
                              ("disabled", "Not ready"), ("other", "Not ready"), ("foreign", "external lock")):
            with self.subTest(fault=fault):
                self.assertEqual(self.play("savedLock", fault, reason)["actions"], 4)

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

    def test_protected_donor_refused_before_toggle_unlock_and_lift(self):
        for variant in ("phantom", "early", "seraph", "first_overlord", "support", "reserve", "wrong_reserve", "locked"):
            with self.subTest(variant=variant):
                why = {"support": "retained teammate", "wrong_reserve": "Wrong reserve donor"}.get(
                    variant, "protected fighter")
                self.assertEqual(self.play("protectedTransfer", variant, why)["actions"], 0)
                self.assertFalse(any(e["kind"] in ("request", "delivery") for e in self.journal[0]))

    def test_reversed_pair_or_last_frame_change_never_confirms(self):
        for variant in ("reversed", "reversed_late", "locked_late", "donor_removed", "other_mark", "other_slots"):
            with self.subTest(variant=variant):
                why = "preview differs" if variant == "reversed" else "Stale control for intake"
                out = self.play("mergeByDrag", variant, why)
                self.assertEqual(out["absorption"]["individual"], 0)
                self.assertFalse(any(e["kind"] == "delivery" and e["data"]["control"]["screen"] == "modal"
                                     for e in self.journal[0]))

    def test_player_cannot_drag_the_recipient_or_accept_its_imprint(self):
        result = self.play("mergeByDrag", "manual")
        self.assertEqual(result["transactions"], {"absorb_mode": 1, "absorb_drag": 1, "intake": 1})
        self.assertEqual(self.journal[1]["muted"]["input"], 2)
        request = next(e["data"]["info"] for e in self.journal[0]
                       if e["kind"] == "request" and e["data"]["name"] == "intake")
        self.assertEqual((request["receiver"], request["victim"]), (1, 2))

    def test_changed_or_newly_locked_donor_cannot_be_dropped(self):
        for variant in ("changed_donor", "locked_held"):
            with self.subTest(variant=variant):
                result = self.play("mergeByDrag", variant, "Stale control for absorb_drag")
                self.assertEqual(result["transactions"], {"absorb_mode": 1})
                self.assertFalse(any(e["kind"] == "delivery" and e["data"]["step"] == "drop"
                                     for e in self.journal[0]))

    def test_return_undropped_donor_then_separate_only_the_original_receiver(self):
        for variant in ("immediate", "after_move"):
            with self.subTest(variant=variant):
                out = self.play("crowdedTransfer", variant)
                self.assertEqual(out["transactions"], {"absorb_mode": 2, "absorb_drag": 2, "place": 1, "intake": 1})
                self.assertEqual(out["absorption"]["individual"], 1)
                self.assertIn("Returned donor", self.progress)
                data = [e["data"] for e in self.journal[0] if e["kind"] == "delivery"]
                self.assertEqual(sum(x["step"] == "return" for x in data), 1)
                self.assertEqual(sum(x["step"] == "drop" for x in data), 2)

    def test_separation_has_one_attempt_and_requires_the_unchanged_roster(self):
        for variant, why in (("repeat", "No matching absorption target"), ("altered", "Unconfirmed donor return"),
                             ("unrelated", "Interrupted receiver placement"),
                             ("moved", "Receiver placement missed"), ("changed", "Absorption changed")):
            with self.subTest(variant=variant):
                out = self.play("crowdedTransfer", variant, why)
                self.assertEqual(out["absorption"]["individual"], 0)
                self.assertNotIn("intake", out["transactions"])

    def test_return_cannot_replace_a_drop_or_authorize_a_different_transfer(self):
        self.play("crowdedTransfer", "after_move")
        events, result, options = self.journal
        clock = Performance()
        out = receipts.verify(clock.track(events), result, options)
        report = clock.report()
        self.assertEqual(report["actions"]["absorb_drag"]["count"], 2)
        self.assertEqual(report["transfers"]["insert"]["count"], 1)
        self.assertEqual(report["transfers"]["insert"]["total_s"], out["absorption"]["individual_s"])
        for error in ("drop", "third", "moved", "swap", "outside", "count", "second"):
            with self.subTest(error=error):
                altered = deepcopy(events)
                deliveries = [e["data"] for e in altered if e["kind"] == "delivery"]
                requests = [e["data"]["info"] for e in altered if e["kind"] == "request"]
                accepted = [e["data"]["receipt"] for e in altered if e["kind"] == "accepted"]
                if error == "drop":
                    deliveries[2]["step"] = "drop"
                elif error == "third":
                    accepted[0]["other"] = accepted[0]["receiver"]
                elif error == "moved":
                    requests[2]["id"] = accepted[0]["victim"]
                elif error == "swap":
                    requests[4]["expected"] += 1
                elif error == "outside":
                    requests[2]["y"] = accepted[2]["y"] = 777
                elif error == "count":
                    accepted[0]["count"] -= 1
                elif error == "second":
                    accepted[4]["returned"] = True
                with self.assertRaises(ValueError):
                    receipts.verify(altered, result, options)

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
