"""Exercise the live safety checks and the independent journal reader."""
import os
import tempfile
import unittest
from collections import Counter
from copy import deepcopy
from pathlib import Path

from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.policy.roster_index import lua_value
from autobound.watch import assemble, lineup, receipts
from autobound.watch.hold_checks import BulkIntake, Transfers
from autobound.watch.performance import Performance

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


def replay(case):
    proof = BulkIntake(case["info"])
    for frame, row in enumerate(case["steps"]):
        proof.step(row, frame)
    return proof.close(case["receipt"])


def journal(case, *, enabled=True, interrupt=False, button="imprint_absorbAll_7", toggles=()):
    options = dict(waves=0, inspect=False, build=assemble.BUILD, bulk=enabled)
    events = []

    def emit(kind, **data):
        n = len(events) + 1
        events.append(dict(kind=kind, data=data, wave=int(n > 3), frame=n, n=n, t=n))

    emit("boot", **options)
    emit("guard", identity="AutoBoundWatch")
    emit("start", wave=0, empty=True, stage=1, endless=True, machine="nudge", hp=7)
    preview = case["info"]["preview"]
    lock = dict(id="panel_lock", screen="field", via="lock")
    for action, (uid, protect) in enumerate(toggles, 1):
        info = dict(id=uid, enabled=protect, before=not protect, count=preview["count"])
        emit("request", action=action, name="absorb_lock", info=info, control=lock)
        for step in ("preview", "activate"):
            emit("delivery", action=action, step=step, control=lock)
        emit("accepted", action=action, name="absorb_lock",
             receipt=dict(id=uid, locked=protect, count=preview["count"]))
    first = len(toggles) + 1
    drag = dict(id="roster", screen="field", via="roster")
    hold = dict(id=button, screen="modal", via="hold")
    emit("request", action=first, name="absorb_drag", info=preview, control=drag)
    for step in ("lift", "move", "drop"):
        emit("delivery", action=first, step=step, control=drag)
    emit("accepted", action=first, name="absorb_drag",
         receipt={k: preview[k] for k in ("victim", "receiver", "signature")})
    emit("request", action=first+1, name="bulk_intake", info=case["info"], control=hold)
    emit("delivery", action=first+1, step="activate", control=hold)
    for row in case["steps"][:2] if interrupt else case["steps"]:
        emit("state", action=first+1, absorbed=row)
    if not interrupt:
        emit("accepted", action=first+1, name="bulk_intake", receipt=case["receipt"])
    result = dict(reason="operator", accepted=first if interrupt else first+1, isolated=True, closed=0)
    if interrupt:
        result["pending"] = "bulk_intake"
    emit("end", **result)
    return events, result, options


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class HoldEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        program = assemble.compose()[0]
        cls.testable = program.removesuffix("return true\n") + "TestWatch=Watch;TestExpedition=Expedition"

    def setUp(self):
        folder = Path(__file__).parent
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        vm = self.enterContext(Lua(DLL))
        vm.execute("package.loaded.lovely={mod_dir=" + lua_value(root.as_posix()) + "}")
        vm.execute((folder / "scene.lua").read_text(encoding="utf8"))
        vm.execute(self.testable)
        vm.execute((folder / "hold_field.lua").read_text(encoding="utf8"))
        self.vm = vm

    def run_case(self, key):
        return self.vm.read_json("testHoldEvidence", key)

    def test_verified_holds_report_only_the_observed_segment(self):
        case = self.run_case("ok")
        for interrupt in (True, False):
            events, result, options = journal(case, interrupt=interrupt)
            timing = Performance()
            report = receipts.verify(timing.track(events), result, options)
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                timing.export(root, report)
                self.assertTrue((root / "timing.json").exists())
                self.assertEqual((root / "holds.csv").exists(), not interrupt)
                self.assertEqual((root / "holds_by_size.csv").exists(), not interrupt)
            self.assertIsNone(timing.report()["holds"]["estimated_saved_s"])

    def test_recompute_locks_and_release_only_our_own_reserve(self):
        for fault in ("ok", "late", "changed", "missing"):
            with self.subTest(fault=fault):
                self.vm.call("testLocks", fault)

    def test_actual_order_and_currency(self):
        case = self.run_case("ok")
        self.assertEqual(replay(case), 6)
        self.assertEqual([row["victim"] for row in case["steps"]], [9, 14, 13, 12, 11, 10])
        self.assertEqual((case["receipt"]["gold"], case["receipt"]["essence"]), (375, 13))
        self.assertEqual(case["receipt"]["level"], 322)

    def test_time_is_charged_only_to_the_wave_that_delivered_each_group(self):
        case = self.run_case("mixed")
        totals = Transfers(True)
        start = dict(name="absorb_drag", info=case["info"]["preview"], at=10)
        totals.request(start)
        totals.accept(start, {}, 10.5)
        action = dict(name="bulk_intake", info=case["info"], at=10.6)
        totals.request(action)
        for frame, row in enumerate(case["steps"], 1):
            action["hold"].step(row, frame)
        totals.accept(action, case["receipt"], 14.2)
        first = totals.close_wave()
        self.assertEqual((first["groups"], first["grouped"], first["grouped_s"]), (1, 6, 4.2))
        self.assertEqual(totals.close_wave()["grouped"], 0)
        self.assertEqual(totals.report(None)["grouped"], 6)
        with self.assertRaisesRegex(ValueError, "Reused removed unit"):
            totals.request(start)

    def test_lock_ownership_and_cost(self):
        case = self.run_case("ok")
        toggles = [(9, True), (1, True), (9, False)]
        events, result, options = journal(case, toggles=toggles)
        metrics = receipts.verify(events, result, options)["absorption"]
        self.assertEqual((metrics["locks"], metrics["unlocks"], metrics["lock_s"]), (2, 1, 9))
        self.assertEqual(metrics["grouped_with_locks_s"], metrics["grouped_s"] + 9)
        events[6]["data"]["receipt"]["id"] = 10
        with self.assertRaisesRegex(ValueError, "Wrong lock receipt"):
            receipts.verify(events, result, options)
        for changes, reason in [
            ([(1, False)], "ownership"), ([(1, True), (1, True)], "ownership"),
            ([(9, True)], "still locked"), ([(11, True)], "Locked bulk donor"),
        ]:
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, reason):
                receipts.verify(*journal(case, toggles=changes))
        with self.assertRaisesRegex(ValueError, "ownership"):
            receipts.verify(*journal(case, toggles=toggles, enabled=False))

    def test_changed_preview_or_protection_blocks_delivery(self):
        for fault in ("unlock", "donor", "changed", "swapped", "queue", "stale", "earlyrare", "count", "busy"):
            with self.subTest(fault=fault):
                self.assertEqual(self.run_case(fault), {"refused": True})

    def test_grade_order_and_a_lunchbox_paid_at_actual_removal(self):
        case = self.run_case("mixed")
        self.assertEqual(replay(case), 6)
        self.assertEqual([s["victim"] for s in case["steps"]], [9, 11, 10, 13, 12, 14])
        self.assertEqual([s["level"] for s in case["steps"]], [312, 314, 316, 319, 327, 331])
        for edit, reason in [
            (lambda c: c["info"]["queue"].__setitem__(slice(-3, None), [14, 13, 12]), "grade order"),
            (lambda c: c["steps"][3].update(victim=14), "Unexpected bulk removal"),
            (lambda c: c["steps"][3].update(level=324), "outcome"),
            (lambda c: c["info"]["plan"]["rewards"][3].update(gain=3), "rewards"),
            (lambda c: c["info"]["roster"][11]["traits"][0].update(value="+6"), "reward"),
        ]:
            modified = deepcopy(case)
            edit(modified)
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                replay(modified)

    def test_one_missing_or_inconsistent_step_cannot_confirm_a_batch(self):
        for fault, error in {"many": "Unobserved", "loss": "Lost absorption lock",
                             "protected": "Protected unit", "order": "Different first", "level": "level",
                             "gold": "currency", "marks": "imprint", "identity": "Changed bulk roster",
                             "drift": "imprint", "early": "Incomplete"}.items():
            with self.subTest(fault=fault):
                self.assertIn(error, self.run_case(fault)["error"])

    def test_replay_rejects_partial_or_changed_proof(self):
        original = self.run_case("ok")
        for section, target, edit in [
            ("info", None, {"locked": []}), ("info", None, {"queue": [9, 10, 11, 12, 13, 15]}),
            ("info", "plan", {"gain": 5}), ("info", "plan", {"rewards": []}),
            ("info", "preview", {"effect": "replace"}), ("steps", 1, {"victim": 9}),
            ("steps", 1, {"victim": 15}), ("steps", 2, {"locked": []}), ("steps", 3, {"count": 60}),
            ("steps", 4, {"gold": 300}), ("steps", 5, {"level": 321}), ("steps", 5, {"essence": 11}),
            ("receipt", None, {"remaining": [1, 2, 3]}), ("receipt", None, {"marks": []}),
        ]:
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                case = deepcopy(original)
                dest = case[section]
                (dest if target is None else dest[target]).update(edit)
                replay(case)
        original["steps"].pop()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            replay(original)

    def test_one_native_command_can_account_for_multiple_donors(self):
        case = self.run_case("ok")
        report = receipts.verify(*journal(case))
        self.assertEqual(report["transactions"], {"absorb_drag": 1, "bulk_intake": 1})
        self.assertEqual(report["absorption"]["grouped"], 6)
        result = dict(hp=7, hpDrop=False, shield=False, elapsed=1, lost=0)
        row = lineup.close({"wave": 45}, result, [3], Counter(report["transactions"]), 15, grouped=6)
        self.assertEqual((row["actions"], row["intakes"]), (2, 6))
        events, result, options = journal(case, interrupt=True)
        summary = receipts.verify(events, result, options)
        self.assertEqual((summary["actions"], summary["absorption"]["grouped"]), (1, 0))
        progress = receipts.verify(events[:-1], None, options, progress=True)
        self.assertEqual((progress["pending"], progress["next_step"]), ("bulk_intake", "receipt"))
        self.assertEqual(progress["absorption"]["unfinished"], {"observed": 2, "remaining": 4})
        self.assertEqual(progress["absorption"], summary["absorption"])
        with self.assertRaisesRegex(ValueError, "Unrequested"):
            receipts.verify(*journal(case, enabled=False))
        with self.assertRaisesRegex(ValueError, "Unexpected hold"):
            receipts.verify(*journal(case, button="imprint_convert_6"))
        events, result, options = journal(case)
        events[-3]["data"]["action"] += 1
        with self.assertRaisesRegex(ValueError, "Unexpected hold step"):
            receipts.verify(events, result, options)
