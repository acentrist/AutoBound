"""Negative checks against the same raw, detached runs used for strategy work."""
import copy
import tempfile
import unittest
from pathlib import Path

from autobound.campaign import expedition as ex
from autobound.campaign import expedition_ledger as ledger
from autobound.campaign import expedition_store as store
from autobound.catalog.build import catalog_for
from autobound.core.records import load, parse_line, read_lines
from autobound.core.validation import Checks
from autobound.mechanics.slots.settlement import shift
from autobound.workspace import PROJECT

ROOT = PROJECT / "output" / "stage1-27477013" / "expeditions"
BRIDGE = ROOT / "expedition-27477013-8c2c2d07efa2"
BASE = ROOT / "expedition-27477013-d87da84679c6"


def review(records, catalog):
    return ex.Review(1, records[0]["value"], catalog)


class FirstTrip(unittest.TestCase):
    def test_credit_at_compacted_index_requires_unique_observed_owner(self):
        veteran = dict(id=1138, follower=True)
        second = dict(id=1323, follower=True)
        warrior = dict(id=1366, symbol="W", traits=[dict(id="31", value="+5")])
        new = dict(id=1385, follower=True)
        award = dict(amount=5, owner=1323)
        r = dict(wave=89, field=[veteran,second,warrior], entryIds=[1138,1323,1366],
                 finalRoster=[second,warrior,new], ticks=1055, credits=[award],
                 combat=dict(followers=[dict(new, initial=False, tick=923)]),
                 fighters=[veteran,second,dict(id=1366,sym="W",result=dict(_battleKills=1))])
        def check(row=r, payment=award, amounts=None):
            return ledger.compacted_bounty(row, payment, amounts or {1366:5})
        match = check()
        self.assertEqual((match["label"],match["owner"],match["departed"]),(1323,1366,1138))
        self.assertEqual(award["owner"],1323)
        self.assertIsNone(check(payment=dict(award,amount=9)))
        self.assertIsNone(check(amounts={1366:5, 999:5}))
        self.assertIsNone(check(payment=dict(award,owner=1138)))
        self.assertIsNone(check(dict(r, entryIds=[])))
        self.assertIsNone(check(dict(r, finalRoster=[warrior,second,new])))
        self.assertIsNone(check(dict(r, credits=[award,award])))
        self.assertIsNone(check(dict(r, combat=dict(followers=[]))))
        self.assertIsNone(check(dict(r, ticks=920)))
        self.assertIsNone(check(dict(r, fighters=r["fighters"][:-1])))
        self.assertIsNone(check(dict(r, entryIds=[1138,1323,1323,1366])))
        self.assertIsNone(check(dict(r, fighters=[veteran,second,dict(id=1366,sym="W",result={})])))
        self.assertIsNone(check(dict(r, fighters=[veteran,second,dict(id=1366,sym="A",result=dict(_battleKills=1))])))

    def test_stone_promotion_affects_slots_before_the_next_grant(self):
        from unittest.mock import patch

        from autobound.campaign import expedition_ledger
        def snapshot(n, slots):
            return dict(coins=500, jungsu=2, count=n, slots=slots)

        a, b = (dict(id=i, symbol="S", grade="advanced", traits=[]) for i in (1, 2))
        heavy = dict(a, traits=[dict(id="32")])
        free = dict(b, traits=[dict(id="14")])
        row = dict(openRoster=[], open=snapshot(0,0), calls=dict(battle=0), stones=[
            dict(before=snapshot(0,0), after=snapshot(1,2), used=True, joined=[a], draw=dict(members=[a])),
            dict(before=snapshot(1,2), after=snapshot(2,2), used=True, joined=[b], draw=dict(members=[b]))],
            steps=[dict(kind="promotion", before=a, after=heavy),
                   dict(kind="promotion", before=b, after=free)],
            spins=[], pre=snapshot(2,2), field=[heavy,free])
        with patch.object(expedition_ledger, "validate_ledger"):
            c = Checks()
            expedition_ledger.preparation(c, "stone", row, 8, [])
            self.assertFalse(c.failures)
            row["stones"][0]["after"]["slots"] = 1
            expedition_ledger.preparation(c, "stone", row, 8, [])
            self.assertEqual(c.failures["availability"], 1)

    def test_w1000_depends_only_on_the_verified_prefix(self):
        rows = [dict(victory=True, hp=7, clean=True) for _ in range(1000)]
        later = dict(victory=False, hp=0, clean=False)
        self.assertEqual(ex.milestone(rows + [later], 0), (True, True, True))
        self.assertEqual(ex.milestone(rows[:999], 0), (False, False, False))
        self.assertEqual(ex.milestone(rows + [later], 1), (False, False, False))
        rows[8]["victory"] = False
        rows[-1]["clean"] = False
        self.assertEqual(ex.milestone(rows, 0), (True, False, False))
        rows[-1] = later
        self.assertEqual(ex.milestone(rows, 0), (False, False, False))

    def test_defeat_or_operator_stop_after_goal(self):
        for aborted in (True, False):
            r = self.prefix(1)
            r.config = dict(r.config, policy="endurance", waves=1600)
            r.rows *= 1000
            r.last = dict(r.last, terminal=not aborted, hp=7 if aborted else 0)
            result = dict(config=r.config, waves=1000, terminal=not aborted, hp=r.last["hp"],
                          victory=aborted, randomCalls=r.rng)
            if aborted:
                result["error"] = "Cancelled by operator"
            else:
                r.rows.append(dict(victory=False, hp=0, clean=False))
                result["waves"] += 1
            summary = r.result(result)
            self.assertEqual(summary["audit"]["failed"], 0)
            self.assertEqual(summary["outcome"], "unresolved" if aborted else "defeat")
            self.assertTrue(summary["continuous_clear"] and summary["clean_clear"] and summary["all_waves_won"])

    def test_clock_budget_accounts_for_noncombat_work(self):
        row = {"ticks": 60000, "duration": 950, "combat": 75, "spin": 2}
        stats = store.throughput(row, 80)
        self.assertEqual(stats["other_wall_s"], 3)
        self.assertEqual(stats["ticks_per_second"], 800)
        self.assertEqual(stats["required_ticks_per_second"], round(60000 / 4.5, 1))
        self.assertIsNone(store.throughput(row, 85)["required_ticks_per_second"])
        with self.assertRaises(ValueError):
            store.throughput(row, 74)

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            stage = Path(work) / "capture"
            store.unpack(BRIDGE, Path(work))
            cls.catalog = catalog_for(load(stage / "files.json"))
            cls.records = []
            for row in read_lines(stage / "mods/waves.jsonl"):
                cls.records.append(row)
                if row["kind"] == "end":
                    break
            cls.waves = [x["value"] for x in cls.records if x["kind"] == "wave"]

    def prefix(self, count):
        r = review(self.records, self.catalog)
        for w in self.waves[:count]:
            r.wave(w)
        self.assertFalse(r.c.failures, r.c.examples[:2])
        return r

    def assert_detected(self, ordinal, mutate, suite):
        r = self.prefix(ordinal-1)
        bad = copy.deepcopy(self.waves[ordinal-1])
        mutate(bad)
        r.wave(bad)
        self.assertIn(suite, r.c.failures, r.c.examples[:2])

    def test_old_map_and_control(self):
        start = copy.deepcopy(self.records[0]["value"])
        start["geometry"]["bounds"][0] -= 1
        start["options"]["control"] = True
        self.assertGreaterEqual(ex.Review(1, start, self.catalog).c.failures["setup"], 2)

    def test_skip_rewind_or_replay_after_defeat(self):
        r = self.prefix(1)
        for off in (0, 2):
            with self.assertRaisesRegex(ValueError, "order"):
                r.wave(self.waves[off])
        r.last = dict(r.last, terminal=True)
        with self.assertRaisesRegex(ValueError, "order"):
            r.wave(self.waves[1])

    def test_separate_recovery_and_confirmation(self):
        r = self.prefix(20)
        self.assertEqual((r.first_hit["wave"], r.rows[-1]["hp"], r.totals["hp_lost"]), (18, 3, 5))
        self.assertFalse(r.rows[-1]["clean"])
        hidden = dict(config=r.config, waves=20, error="Battle timeout", terminal=False,
                      victory=True, hp=3, firstHit=r.first_hit)
        result = r.result(hidden)
        self.assertEqual(result["outcome"], "unresolved")
        self.assertIn("end", result["audit"]["failures"])  # The first-hit event was withheld.

    def test_recovery_does_not_hide_loss(self):
        self.assert_detected(18, lambda w: w.update(hpChanges={}), "health")
        self.assert_detected(20, lambda w: w["settle"].update(hp=7), "health")

    def test_timeout_does_not_count_as_a_defeat_or_win(self):
        r = self.prefix(17)
        partial = dict(self.waves[17], partial=True)
        r.signal = partial["hpChanges"][0]
        end = dict(config=r.config, waves=17, error="Battle timeout", terminal=False, victory=True,
                   hp=7, firstHit=r.signal)
        result = r.result(end, partial)
        self.assertEqual((result["outcome"], result["audit"]["failed"]), ("unresolved", 0))
        self.assertFalse(result["clean_clear"] or result["continuous_clear"])
        self.assertEqual(result["firstHit"]["wave"], 18)
        with self.assertRaisesRegex(ValueError, "Bad partial"):
            r.result(end, dict(partial, wave=19))

    def test_spending_before_acquisition(self):
        self.assert_detected(7, lambda w: next(x for x in w["steps"] if x.get("phase") == "draw4").update(phase="draw1"),
                  "availability")
        def shave_one_gold(w):
            w["spins"][0]["before"]["coins"] -= 1

        self.assert_detected(7, shave_one_gold, "availability")
        self.assert_detected(7, lambda w: next(x for x in w["steps"] if x["kind"] == "intake").update(cash=999),
                  "availability")

    def test_refused_spin(self):
        n = next(w["wave"] for w in self.waves if w["spins"] and not w["spins"][-1]["ok"])
        self.assert_detected(n, lambda w: w["spins"][-1].update(balance=999), "run_spin")

    def test_admission_inventory_timing(self):
        self.assert_detected(1, lambda w: w.update(entered=False), "continuity")
        self.assert_detected(1, lambda w: w.update(ticks=108001), "continuity")
        self.assert_detected(1, lambda w: w["pre"].update(slots=9), "roster")
        self.assert_detected(25, lambda w: w["equipment"].append(dict(id="01", level=1)), "run_shop")
        self.assert_detected(25, lambda w: w.update(source=24), "continuity")
        self.assert_detected(40, lambda w: w.pop("door"), "door")

    def test_early_horizon_and_identity(self):
        r = self.prefix(1)
        summary = r.result(dict(config=r.config, waves=1, victory=True, hp=7, terminal=False, randomCalls=r.rng))
        self.assertEqual(summary["outcome"], "invalid")
        self.assert_detected(1, lambda w: w["fighters"][0].update(id=12345), "roster")
        self.assert_detected(2, lambda w: w["openRoster"][0].update(id=87), "continuity")

    def test_empty_and_double_slots(self):
        self.assertEqual(ex.slot_count([dict(follower=True), dict(traits=[dict(id="14")]),
                                        dict(traits={}), dict(traits=[dict(id="32")])]), 3)


class FollowerTests(unittest.TestCase):
    def case(self):
        field = [dict(follower=True, id=i, stats=dict(atk=120), base=dict(atk=100)) for i in range(4)]
        arrived = dict(field[0], id=4)
        trace = [dict(x, initial=True, tick=0) for x in field] + [dict(arrived, initial=False, tick=128)]
        return dict(openRoster=field, field=field, finalRoster=[*field[1:], arrived], ticks=156,
                    combat=dict(followers=trace))

    def test_replacement_and_unobserved_body(self):
        row = self.case()
        c = Checks()
        change = ledger.follower_history(c, "turnover", row)
        self.assertFalse(c.failures)
        self.assertEqual(change, dict(at_cap=True, left=[0], stayed=[1, 2, 3], added=[4], new=[4]))
        row["combat"]["followers"].pop()
        ledger.follower_history(c, "missing", row)
        self.assertTrue(c.failures["followers"])

    def test_late_recruit_is_invalid(self):
        row = self.case()
        row["combat"]["followers"][-1]["tick"] = 157
        c = Checks()
        ledger.follower_history(c, "after", row)
        self.assertTrue(c.failures["followers"])


class EvidenceTests(unittest.TestCase):
    def test_strict_input(self):
        for bad in ('{"a":1,"a":2}', "NaN", "-Infinity", "1e999", '{"$nonfinite": "inf"}'):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                parse_line(bad)

    def test_tail_never_certified(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "waves.jsonl"
            for partial in (b'{"wave":1000', b'{"class":"\xe2\x82', b'{"class":"\xf0\x9f'):
                p.write_bytes(b'{"wave":999}\r\n' + partial)
                self.assertEqual(list(read_lines(p, tail=True)), [dict(wave=999)])
                with self.assertRaisesRegex(ValueError, "Incomplete"):
                    list(read_lines(p))
            p.write_bytes(b'{"wave":999}\n{"class":"\xe2\x82"}\n')
            with self.assertRaises(UnicodeDecodeError):
                list(read_lines(p, tail=True))

    def test_stale_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            store.unpack(BASE, p)
            self.assertEqual(len(store.progress(p)), 2)
            summary = ex.inspect(p, quiet=True)
            self.assertEqual(summary, load(BASE / "report.json"))
            with (p / "capture/mods/Catalog/observe.lua").open("ab") as out:
                out.write(b"\n-- changed\n")
            with self.assertRaisesRegex(ValueError, "Driver changed"):
                ex.inspect(p, quiet=True)

    def test_hash_check(self):
        m = load(BASE / "manifest.json")
        for part in ("tables", "inputs"):
            with self.subTest(part=part), self.assertRaisesRegex(ValueError, "changed"):
                v = copy.deepcopy(m)
                if part == "tables":
                    v[part]["waves.csv"] = "0" * 64
                else:
                    v[part]["files.json"]["gzip"] = "1" * 64
                store.verify_inputs(BASE, v)

    def test_prediction_is_not_a_receipt(self):
        # W21 in the first Hammer panel. The first reel refreshed cells before settling.
        strips = [
            "HSWWWMMHWAWDAMADWHDWDHWWMMWAHHWHMAAHAAWMDDHMWAAWMWHMAHAAAAWHHHAM",
            "WHMMAMAMDHAAMDHADMAMAWADADHMWMWMMWMHHAHHMMHHAAWWMAMDWDDWAWHAHAWH",
            "HHMWWAMHMHMWHWMHHAMWMDDHDAHHAHWAMWHMHWHWAAWDAWWWHWHHWWAHWAAHWMWD"]
        actual = [dict(shift(t), tick=t, speed=8, accel=.12, period=64) for t in (460, 130, 137)]
        for a in actual:
            a["pos"] = a.pop("position")
        hammer = dict(strips=strips, actual=actual, stops=[3, 47, 46], intent="WWWWWWWMW", lines=6, symbol="W")
        stage = dict(code="WWWMWWWMW", calls=[dict(line=1, sym="W")])
        spin = dict(armedHammer=True, mods=dict(hammerFate=True), ok=True, hammer=hammer, stages=[stage])
        c = Checks()
        ex.audit_hammer(c, "changed", spin)
        self.assertFalse(c.failures, c.examples)
        stage["calls"][0]["sym"] = "A"
        actual[1]["tick"] = 4
        ex.audit_hammer(c, "forged", spin)
        self.assertGreaterEqual(c.failures["hammer"], 2)


if __name__ == "__main__":
    unittest.main()
