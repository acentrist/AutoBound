"""Positive and negative transaction controls without a running game."""
import tempfile
import unittest
from pathlib import Path

from autobound.watch import lineup, receipts
from autobound.watch.controls import ROUTES, Screens, controller_routes
from autobound.watch.input_checks import ManualCores, Replacement, confirm, settlement


class Receipts(unittest.TestCase):
    def test_hammer_late_stop_needs_matching_reel_travel(self):
        info = dict(col=1, requested=6)
        for travel, at in [(60, 4), (64, 64), (66, 62)]:
            receipt = dict(info, at=at, actual=at, travel=travel)
            confirm("hammer_stop", info, receipt)
            for fault in [dict(travel=None), dict(travel=travel+1), dict(actual=0), dict(actual=65)]:
                with self.assertRaisesRegex(ValueError, "Wrong Hammer stop"):
                    confirm("hammer_stop", info, dict(receipt, **fault))

    def test_route_table_rejects_ambiguous_and_unassigned_commands(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            controller_routes({"shop": "spin", "field": "spin"}, {}, {})
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            controller_routes({"field": "spin"}, {"spin": "spin"}, {"spin": "target"})
        with self.assertRaisesRegex(ValueError, "Unassigned"):
            controller_routes({"field": "spin"}, {"battle": "battle"}, {})

    def test_retired_and_unknown_controls_are_unavailable_to_new_sessions(self):
        hold = dict(name="bulk_intake", control=dict(id="imprint_absorbAll_1", screen="modal", via="hold"), info={})
        for name in ("bulk_intake", "stone_close", "key", "imprint_select", "speed"):
            self.assertNotIn(name, ROUTES)
            with self.assertRaisesRegex(ValueError, "Wrong screen"):
                Screens().request(dict(hold, name=name))
        self.assertEqual(Screens(legacy=True).request(hold), ["activate"])
        with self.assertRaisesRegex(ValueError, "hold control"):
            Screens(legacy=True).request(dict(hold, control=dict(hold["control"], id="imprint_absorbAll_9")))

    def test_display_ignores_partial_tail_and_missing_files(self):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "progress.txt"
        self.assertIsNone(receipts.display_status(path))
        path.write_bytes(b"unfinished")
        self.assertIsNone(receipts.display_status(path))
        data = ("W1 | Loading\n"*1000 + "W22 | HP 7 | battle 2x\r\n").encode() + b"W23 | \xf0\x9f"
        path.write_bytes(data)
        display = receipts.display_status(path)
        self.assertEqual(display["line"], "W22 | HP 7 | battle 2x")
        self.assertGreaterEqual(display["updated_seconds_ago"], 0)
        self.assertEqual(path.read_bytes(), data)

    def test_deployment_edges_and_recovery_inset(self):
        for x, y in ((234, 174), (394, 244)):
            point = dict(x=x, y=y, id=3, role="support")
            confirm("place", dict(point, nominal=point), dict(point, x=x+15))
            with self.assertRaisesRegex(ValueError, "Placement mismatch"):
                confirm("place", dict(point, nominal=point), dict(point, x=x+16))
            with self.assertRaisesRegex(ValueError, "Unsafe receiver"):
                confirm("place", dict(point, role="separate"), point)
        for x, y in ((238, 178), (390, 240)):
            point = dict(x=x, y=y, id=3, role="separate")
            confirm("place", point, point)

    def test_special_wave_labels(self):
        self.assertEqual([lineup.encounter(w) for w in (1, 5, 10, 15, 40, 50, 100, 110, 150, 1000)],
                         ["ordinary", "judgement", "boss", "judgement", "boss", "boss",
                          "gatekeeper", "boss", "gatekeeper", "gatekeeper"])

    def test_nudge_waits_for_shift_and_handles_reverse(self):
        v = dict(view=dict(grid="WASMDHJAW"), choice=dict(kind="nudge", col=2, direction=1))
        confirm("nudge", v, dict(grid="WHSMAHJDW"))
        with self.assertRaisesRegex(ValueError, "Unsettled Nudge"):
            confirm("nudge", v, v["view"])
        v["choice"]["direction"] = -1
        confirm("nudge", v, dict(grid="WDSMAHJHW"))

    def test_nudge_and_torch_need_two_observations_and_unchanged_spin_counters(self):
        info = dict(view=dict(grid="MWWDDSWDA", torch=True), index=4, total=138, paid=3,
                    choice=dict(kind="nudge", col=2, direction=1))
        result = dict(grid="AHWHWWWHS", torch=dict(shift="MHWDWSWDA", mask="001010100"),
                      index=4, total=138, paid=3)
        confirm("nudge", info, result)
        for field in ("index", "paid", "total"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Nudge spin"):
                confirm("nudge", info, {**result, field: 0})
        for variant in (dict(grid="AHWHWWHHS"), dict(torch=dict(shift="HHWDWSWDA", mask="001010100")),
                        dict(torch=dict(shift="MHWDWSWDA", mask="000000000"))):
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                confirm("nudge", info, {**result, **variant})
        with self.assertRaisesRegex(ValueError, "Unsettled Nudge"):
            confirm("nudge", info, {k: v for k, v in result.items() if k != "torch"})

    def test_formation_on_expiry_and_free_unit(self):
        units = [dict(id=7, boss=True, tier="boss", follower=True, leaves=80),
                 dict(id=9, owner="W09", traits=[dict(id="32")], level=250, imprints=[]),
                 dict(id=4, follower=True),
                 dict(id=2, owner="A09", level=32, traits=[dict(id="14"), dict(id="32")],
                      imprints=[dict(id="overlord", level=3)]),
                 dict(id=3, symbol="A", grade="advanced", level=20, traits=[],
                      imprints=[dict(id="blind", level=4), dict(id="earthquake", level=1)])]
        info = dict(units=5, roster=units, paid=3, wave=80, gold=20, essence=2)
        values = dict(phantom=250, seraph=32, dual=1, followers=1, overlord=3, paid=3)
        receipt = dict(ids=[9, 4, 2, 3], fighters=3, lineup=values)
        self.assertEqual(lineup.inspect(info, receipt)["followers"], 1)
        with self.assertRaisesRegex(ValueError, "identities"):
            lineup.inspect(info, dict(receipt, ids=[9, 2, 4, 3]))
        with self.assertRaisesRegex(ValueError, "slot"):
            lineup.inspect(dict(info, paid=4), receipt)
        with self.assertRaisesRegex(ValueError, "Wrong observed formation"):
            lineup.inspect(info, dict(receipt, lineup=dict(values, dual=2)))

    def test_formation_envelope(self):
        desired = dict(id=32, role="seraph", x=362, y=209)
        goal = dict(desired, x=360, y=199, nominal=desired)
        got = dict(id=32, x=360, y=200)
        confirm("place", goal, got)
        for invalid in (dict(goal, y=225), dict(goal, role="carry"), dict(goal, x=403)):
            with self.assertRaisesRegex(ValueError, "outside formation"):
                confirm("place", invalid, got)
        with self.assertRaisesRegex(ValueError, "Placement mismatch"):
            confirm("place", goal, dict(got, y=215))

    def test_entry_positions_preserve_the_two_lines(self):
        info = dict(wave=1, roster=[dict(id=1, symbol="H"), dict(id=2, symbol="A")], positions=[
            dict(id=1, role="carry", x=394, y=209, placedX=394, placedY=209),
            dict(id=2, role="spare", x=304, y=209, placedX=304, placedY=209)])
        entries = [dict(id=1, x=394, y=209), dict(id=2, x=304, y=209)]
        actual = dict(ids=[1, 2], atEntry=entries)
        front, rear = lineup.positions(info, actual)
        self.assertEqual(front["entry_x"] - rear["entry_x"], 90)
        self.assertEqual(front["entry_shift"], 0)
        with self.assertRaisesRegex(ValueError, "entry positions"):
            lineup.positions(info, dict(actual, atEntry=entries[::-1]))
        with self.assertRaisesRegex(ValueError, "unit position"):
            lineup.positions(info, dict(actual, atEntry=[entries[0], dict(id=2, x=304)]))

    def test_report_distinguishes_an_equipped_mark_from_a_donor_signature(self):
        unit = dict(symbol="A", grade="prism", owner="A09", rank=3, level=84,
                    awakened=2, signature="blind",
                    imprints=[dict(id="overlord", level=3), dict(id="earthquake", level=1)])
        row = lineup.unit_details(unit)
        self.assertEqual((row["character"], row["level"], row["rank"], row["slots"]), ("Seraph", 84, 3, 5))
        self.assertEqual(row["imprints"], "Overlord Lv3 | Earthquake Lv1")
        self.assertEqual(row["awakenings"], 2)
        with self.assertRaisesRegex(ValueError, "form at entry"):
            lineup.unit_details(dict(unit, owner="W09"))
        with self.assertRaisesRegex(ValueError, "excess imprint"):
            lineup.unit_details(dict(unit, imprints=unit["imprints"] * 3))
        follower = lineup.unit_details(dict(follower=True, kind="Goblin"))
        self.assertEqual((follower["character"], follower["slots"], follower["level"]), ("Goblin", "", ""))

    def test_omen_and_hire_trait(self):
        view = dict(cards=[dict(sym="W", grade="normal", trait="14")], pos=1)
        got = dict(symbol="W", grade="normal", trait="14")
        for name in ("omen", "hire_pick"):
            confirm(name, view, got)
            with self.assertRaisesRegex(ValueError, "trait"):
                confirm(name, view, dict(got, trait="32"))

    def test_manual_sequence_and_consumption(self):
        log = ManualCores()
        log.arm("12", "W")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            log.arm("12", "W")
        log.arm("04", "A", opens=True)
        with self.assertRaisesRegex(ValueError, "Wrong manual symbol"):
            log.arm("04", "S", selects=True)
        with self.assertRaisesRegex(ValueError, "Unfinished"):
            log.arm("07", True)
        log.arm("04", "A", selects=True)
        log.arm("26", True)
        with self.assertRaisesRegex(ValueError, "order"):
            log.arm("07", True)
        info = dict(armed={"12": "W", "04": "A", "26": True}, grid="WASMDHJAW")
        with self.assertRaisesRegex(ValueError, "Unconfirmed"):
            log.accept("spin", dict(info, armed={}), {})
        with self.assertRaisesRegex(ValueError, "Missing manual symbol"):
            log.accept("spin", dict(info, grid="WWSMDHJWW"), {})
        log.accept("spin", info, {})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            log.arm("26", True)
        log.arm("12", "W")
        log.accept("spin", dict(info, armed={"12": "W"}), {})
        log.accept("battle", {}, {})
        log.arm("26", True)

    def test_actual_trait_and_awakening_progress(self):
        proposal = dict(cards=[dict(trait="11"), dict(trait="17")], pos=1, rank=2, id=1, traits=1,
                        form="H/normal/2.2")
        got = dict(id=1, rank=2, trait="11", traits=2, form=proposal["form"])
        confirm("promote", proposal, got)
        for change in [dict(trait="17"), dict(form="H/normal/2.1"), dict(traits=1), dict(rank=3)]:
            with self.assertRaisesRegex(ValueError, "promotion"):
                confirm("promote", proposal, dict(got, **change))
        before = dict(id=25, cards=["W10", "W02", "W04"], pos=2, stage=0)
        actual = dict(id=25, choice="W02", stage=1)
        confirm("awaken", before, actual)
        for change in [dict(id=24), dict(choice="W10"), dict(stage=0)]:
            with self.assertRaisesRegex(ValueError, "awakening"):
                confirm("awaken", before, dict(actual, **change))
        with self.assertRaisesRegex(ValueError, "awakening"):
            confirm("awaken", dict(before, pos=0), dict(actual, choice="W04"))

    def test_zero_gold_is_not_a_credit(self):
        base = dict(armed={}, gold=0, credits=0, price=0, paid=1, left=5, number=2, total=20)
        got = dict(active=True, gold=0, cost=0, extra=0, credits=0, paid=1)
        confirm("spin", base, got)
        final = dict(total=21, index=2, left=4, paid=1, grid="WWWWMAWWA")
        settlement((base, got, set()), final)
        with self.assertRaises(ValueError):
            confirm("spin", base, dict(got, paid=2))
        with self.assertRaises(ValueError):
            confirm("stone_spin", dict(base, stone="04"), got)
        with self.assertRaises(ValueError):
            settlement((base, got, set()), dict(final, total=20))

    def test_stone_keeps_ordinary_counters(self):
        base = dict(armed={}, gold=1, credits=1, price=0, paid=4, number=5, stone="04", total=53, left=2)
        got = dict(gold=1, active=True, credits=0, paid=4, cost=0, extra=0)
        final = dict(total=53, index=4, left=2, paid=4, grid="JAJAJAJAJ", stone="04")
        confirm("stone_spin", base, got)
        settlement((base, got, set()), final)
        for change in [dict(total=54), dict(index=5), dict(stone="10"), dict(left=1), dict(grid="AAA")]:
            with self.assertRaises(ValueError):
                settlement((base, got, set()), dict(final, **change))
        with self.assertRaises(ValueError):
            confirm("stone_spin", base, dict(got, credits=1))

    def test_discount_and_x2(self):
        base = dict(armed={"07": True, "26": True}, gold=550, price=100, paid=0, credits=0,
                    total=43, number=1, left=6)
        got = dict(active=True, gold=300, cost=50, extra=200, credits=0, paid=1)
        confirm("spin", base, got)
        for change in [dict(extra=0), dict(cost=0), dict(cost=150, gold=200), dict(gold=301), dict(paid=0)]:
            with self.assertRaises(ValueError):
                confirm("spin", base, dict(got, **change))
        final = dict(total=44, index=1, left=5, paid=1, grid="WWWWWWWWJ")
        settlement((base, got, {1, 2, 3}), final)
        with self.assertRaisesRegex(ValueError, "Hammer"):
            settlement((base, got, {1, 2}), final)

    def test_core_delivery_reroll_and_skip(self):
        hand = dict(cards=["01","15","21"], held=["10"], order=2, price=0, free=1, essence=3)
        after = dict(order=2, free=1, essence=3, held=["10"])
        info = dict(input=hand, choice=dict(kind="skip"))
        confirm("core_skip", info, after)
        for change in [dict(order=1), dict(held=["10","15"]), dict(free=0)]:
            with self.assertRaises(ValueError):
                confirm("core_skip", info, dict(after, **change))
        info["choice"] = dict(kind="select", pos=2, id="15")
        confirm("core_select", info, dict(after, held=["10","15"]))
        with self.assertRaises(ValueError):
            confirm("core_select", info, dict(after, held=["10","21"]))
        info["choice"] = dict(kind="reroll")
        confirm("core_reroll", info, dict(after, free=0, order=1))
        info["input"] = dict(hand, price=2, free=0)
        confirm("core_reroll", info, dict(after, free=0, order=1, essence=1))
        with self.assertRaisesRegex(ValueError, "payment"):
            confirm("core_reroll", info, dict(after, free=0, order=1, essence=2))

    def test_core_swap_tracks_discard_and_resumed_offer(self):
        items = ["10", "26", "04", "07", "15", "19", "22", "27"]
        hand = dict(cards=["01", "12", "21"], held=items, order=11)
        before = dict(input=hand, choice=dict(id="12", discard="10"))
        after = dict(input=dict(hand, held=items[1:]), choice=dict(id="12"))
        log = Replacement()
        log.accept("core_defer", before, {})
        with self.assertRaisesRegex(ValueError, "discarded core"):
            log.accept("inventory_open", dict(id="19"), {})
        for step in ("inventory_open", "core_confirm"):
            log.accept(step, dict(id="10"), {})
        with self.assertRaisesRegex(ValueError, "remaining inventory"):
            log.accept("core_discard", dict(id="10"), dict(remaining=items[:-1]))
        log.accept("core_discard", dict(id="10"), dict(remaining=items[1:]))
        with self.assertRaisesRegex(ValueError, "deferred hand"):
            log.accept("core_resume", dict(cards=hand["cards"][::-1]), {})
        with self.assertRaisesRegex(ValueError, "replacement card"):
            log.accept("core_select", dict(after, choice=dict(id="01")), {})
        log.accept("core_select", after, {})
        self.assertIsNone(log.expect)

    def test_intake_marks_and_roster_count(self):
        info = dict(receiver=19, victim=16, count=7, expected=51, marks=[dict(id="overlord", level=5)])
        ack = dict(id=19, count=6, level=51, marks=info["marks"])
        confirm("intake", info, ack)
        for change in [dict(id=16), dict(count=7), dict(level=50), dict(marks=[dict(id="overlord", level=4)])]:
            with self.assertRaisesRegex(ValueError, "Intake"):
                confirm("intake", info, dict(ack, **change))

    def test_locked_or_wrong_door(self):
        info = dict(cards=[dict(reward="gold"), dict(reward="core", locked=True), dict(reward="fate")], pos=1,
                    depth=1, gold=91, essence=12, late=False, complete=False, held=["15", "26"])
        receipt = dict(reward="gold", gold=1291, essence=12, hand=False)
        confirm("door", info, receipt)
        for pos, reward in [(2, "core"), (3, "fate"), (1, "essence"), (0, "gold")]:
            with self.assertRaises(ValueError):
                confirm("door", dict(info, pos=pos), dict(receipt, reward=reward))
        for change in [dict(gold=1290), dict(essence=13), dict(hand=True)]:
            with self.assertRaises(ValueError):
                confirm("door", info, dict(receipt, **change))
        info["cards"][1]["locked"] = False
        with self.assertRaisesRegex(ValueError, "priority"):
            confirm("door", info, receipt)
        confirm("door", dict(info, pos=2), dict(receipt, reward="core", hand=True, gold=91))
        full = dict(info, held="26 15 07 04 12 22 19 27".split(), complete=True)
        confirm("door", full, receipt)
        full["cards"][0]["reward"] = "essence"
        confirm("door", full, dict(receipt, reward="essence", gold=91, essence=20))
