"""Offline regression and failure controls for the Stage 1 focused studies."""

import io
import math
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from autobound.catalog import analyze, measure
from autobound.strategy import (
    balance,
    gatekeeper,
    openings,
    outlook,
    priorities,
    tactics,
    upgrades,
)
from autobound.strategy import stage_strategy as study
from autobound.workspace import PROJECT

BASE = PROJECT / "output" / "stage1-27477013"
JOBS = outlook.package(BASE)


def raw(kind):
    return study.stream(JOBS[kind] / "raw" / "results.jsonl.gz")


def panel(kind, key=None):
    return raw(kind)[2][key or kind]


def data(kind, name):
    return analyze.read(JOBS[kind] / (name + ".json"))


class TimingModel(unittest.TestCase):
    def test_continuity_and_inverse(self):
        c = (60, 0.06, 1e9)
        cap = 60 + math.log(1e9) / math.log1p(0.06)
        for t in (0, 3, 60, 60.00001, 376, cap - 0.001, cap, cap + 0.001, 500, 80000):
            with self.subTest(t=t):
                self.assertAlmostEqual(balance.ramp_time(balance.ramp_area(t, *c), *c), t, places=8)
        self.assertAlmostEqual((balance.ramp_area(cap + 5, *c) - balance.ramp_area(cap, *c)) / 1e9, 5)
        self.assertEqual(balance.ramp_area(100, 0, 0.1, 1), 100)
        self.assertEqual(balance.ramp_time(100, 0, 0.1, 1), 100)

    def test_reject_invalid_inputs(self):
        for fn in (balance.ramp_area, balance.ramp_time):
            for values in [
                (-1, 0, 0.06, 1),
                (10, -1, 0.06, 1),
                (10, 0, 0, 1),
                (10, 0, 0.06, 0.5),
                (math.inf, 0, 0.06, 1),
            ]:
                with self.assertRaises(ValueError):
                    fn(*values)
        for k, n in ((10, 9), (0, 0), (-1, 1)):
            with self.assertRaises(ValueError):
                tactics.interval(k, n)

    def test_no_anchor_no_prediction(self):
        for outcome in ("lost", "censored"):
            self.assertEqual(outlook.estimates({"outcome": outcome}, {}, []), [])
        self.assertEqual(outlook.estimates({"outcome": "won", "incoming": []}, {}, []), [])

    def test_no_infinite_rate_for_missing_payouts(self):
        row = data("tactics", "funding")[0]
        low, high = tactics.interval(0, row["trials"])
        self.assertLess(low, 1e-12)
        self.assertGreater(high, 0)
        self.assertLess(high, 0.001)
        req = tactics.requirements(data("tactics", "training"), [dict(row, rate=0)])
        self.assertIsNone(req[row["machine"]]["attempts"])


class MechanicsEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = BASE / data("strategy", "manifest")["catalog"]
        cls.catalog = measure.load_catalog(cls.cat)[1]

    def test_accounting(self):
        for name, plan, counts in [
            ("reference", panel("strategy", "route"), (146, 138, 28, 15)),
            ("distributed", panel("tactics", "spread"), (101, 93, 5, 4)),
        ]:
            with self.subTest(name=name):
                t = balance.cost(plan, self.catalog)
                self.assertEqual(
                    (t["grants"], t["donors"], t["prisms"], sum(t["pairs"].values())), counts
                )
                self.assertEqual((t["paid"], t["peak"], t["list_price"]), (8, 9, 77))

    def test_corrupt_training(self):
        for mutate in ("donor", "capacity", "duplicate", "level"):
            v = panel("tactics", "spread")
            if mutate == "donor":
                v["supply"]["D/prism"] += 1
            elif mutate == "capacity":
                v["paid"] = v["limit"] + 1
            elif mutate == "duplicate":
                v["gear"][-1] = v["gear"][0]
            else:
                v["units"][0]["final"]["imprints"][0]["level"] = 5
            with self.assertRaises(ValueError):
                balance.cost(v, self.catalog)

    def test_route_boundaries_and_cover(self):
        rows = data("strategy", "waves")["route"]
        self.assertEqual([r["wave"] for r in rows if r["jump"]], [581, 811, 935, 991])
        z = outlook.window(rows)
        self.assertEqual((z["wins"], z["first"], z["last"]), (11, 991, 1001))
        self.assertEqual((z["deaths"], z["replacements"], z["hurts"]), (0, 10, {"shadow": 7}))
        self.assertEqual(data("strategy", "waves")["lean"][0]["outcome"], "lost")
        self.assertEqual(outlook.window([]), {"wins": 0})

    def test_route_errors(self):
        for fault in ("jump", "missing", "carry", "currency", "door", "death"):
            run = panel("strategy", "route")
            battles = run["stages"]
            if fault == "jump":
                battles[3]["skipped"] = False
            elif fault == "missing":
                battles.pop()
            elif fault == "carry":
                battles[2]["assign"] = {}
            elif fault == "currency":
                battles[4]["preparation"]["coins"] += 1
            elif fault == "door":
                battles[-2]["door"]["pos"] = 0
            else:
                battles[4]["result"]["victory"] = False
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                balance.route_rows(run)

    def test_bad_missing_result_instead_of_win(self):
        run = panel("tactics", "spread")
        stage = run["stages"][0]
        del stage["result"]
        stage["mode"] = "battle"
        with self.assertRaisesRegex(ValueError, "early stop"):
            balance.route_rows(run)
        run["frame_limit"] = stage["t"]
        self.assertEqual(balance.route_rows(run)[0]["outcome"], "censored")
        stage["final"] = 0
        self.assertEqual(balance.route_rows(run)[0]["outcome"], "lost")

    def test_summon_and_damage_controls(self):
        r = data("strategy", "recruitment")
        self.assertEqual(r["limits"]["pair"]["followers"], 4)
        self.assertEqual(r["limits"]["one"]["followers"], 4)
        regular = r["cases"]["999/1000/attack"]
        plain = r["cases"]["999/1000/noAura"]
        self.assertLess(regular["after_aura"], plain["after_aura"])
        self.assertEqual(regular["shadow_base_attack"], plain["shadow_base_attack"])
        self.assertFalse(r["cases"]["1000/1010/attack"]["enters"])
        pairs = data("strategy", "damage")["pairs"]
        trace = pairs["full/416/24/2"]["trace"]
        self.assertEqual(trace["neighbor_hit"], 7.74e18)
        self.assertIn("neighbor_hit", pairs["low/416/36/2"]["trace"])
        self.assertNotIn("neighbor_hit", pairs["low/416/37/2"]["trace"])
        direct = data("strategy", "control")["bosses"]["970/blind"]
        self.assertEqual((direct["hits"], direct["summons"]), (0, 42))

    def test_openings_censoring_and_matching(self):
        d = data("openings", "contrasts")
        self.assertEqual(d["both"]["outcomes"], {"censored": 8})
        self.assertEqual(d["quake"]["outcomes"], {"censored": 8})
        self.assertEqual(d["stop"]["outcomes"], {"lost": 8})
        self.assertEqual(d["neither"]["outcomes"], {"lost": 8})
        q = panel("openings")
        q["217/stop"]["battle"]["foes"][0]["x"] += 1
        with self.assertRaisesRegex(ValueError, "enemies differ"):
            openings.normalized(q, self.catalog)
        q["217/quake"]["line"][0]["level"] += 1
        with self.assertRaisesRegex(ValueError, "another attribute"):
            openings.check_line(q["217/quake"])

    def test_preserve_guaranteed_and_other_grants(self):
        src = panel("tactics", "funding")["blast/A"]
        v = tactics.funded("blast/A", src)
        self.assertEqual((v["guaranteed"], v["natural_extra"]), (280, 2))
        src["receipts"] = {}
        with self.assertRaisesRegex(ValueError, "Missing payout"):
            tactics.funded("blast/A", src)

    def test_conditional_spending_counts_misses(self):
        q = tactics.funded("blast/D", panel("tactics", "funding")["blast/D"])
        s = outlook.conditional_spending(q)
        self.assertEqual((s["qualified"], s["observed_pairs"], s["kept_pairs"]), (1976, 53, 53))
        self.assertEqual(s["saved_gold"], 742000)
        self.assertAlmostEqual(s["forced_per_1000_gold"], 106000 / (4096 * 100 + 1976 * 350))
        self.assertGreater(s["forced_per_1000_gold"], s["original_per_1000_gold"])

    def test_gatekeeper_intervention(self):
        v = panel("gatekeeper")
        d = gatekeeper.normalized(v, self.catalog)
        self.assertEqual([x["wave"] for x in d["waves"]["gatekeeper"]], [1200])
        self.assertAlmostEqual(d["ceiling"]["fraction_remaining"], 0.730014524, places=7)
        self.assertEqual(len(d["setup"]["retained"]), 4)
        v["stages"][1]["intervention"] = True
        with self.assertRaisesRegex(ValueError, "assisted wave"):
            gatekeeper.normalized(v, self.catalog)

    def test_upgrades_are_local(self):
        v = panel("upgrades")
        q = upgrades.normalized(v, self.catalog)
        self.assertEqual([e["level"] for e in q["cohorts"]], [3, 3, 3, 3, 4, 5])
        v["increase"]["contacts"][1]["entry"]["9"]["dmg"] += 50000000
        self.assertGreater(upgrades.normalized(v, self.catalog)["audit"]["changed"], 0)


class DecisionThresholds(unittest.TestCase):
    def test_damage_thresholds(self):
        levels = outlook.upgrade_table(
            analyze.read(BASE / data("strategy", "manifest")["catalog"] / "imprints.json")
        )
        self.assertAlmostEqual(priorities.crossover(levels, 3, 1)["required_new_damage_share"], 32 / 77)
        self.assertAlmostEqual(priorities.crossover(levels, 4, 2)["required_new_damage_share"], 0.5)
        with self.assertRaisesRegex(ValueError, "Additional follower slots"):
            priorities.crossover(levels, 2, 1)

    def test_cohort_attribution(self):
        rows = data("strategy", "waves")["route"]
        boss = next(r for r in panel("strategy", "route")["stages"] if r["w"] == 1000)
        result = priorities.cohorts(rows, boss)
        times = {t["before_wave"]: t for t in result["timing"]}
        self.assertEqual([r["first_retained"] for r in result["minions"]], [991, 996, 998, 999])
        self.assertGreater(times[998]["clipped_share_bounds"][0], 0.56)
        self.assertLess(times[999]["clipped_share_bounds"][1], 0.22)
        self.assertEqual(times[1000]["raw_share"], 0)
        for item in times.values():
            lo, hi = item["clipped_share_bounds"]
            self.assertLessEqual(0, lo)
            self.assertLessEqual(lo, item["raw_share"])
            self.assertLessEqual(item["raw_share"], hi)
            self.assertLessEqual(hi, 1)
        boss["assign"]["165"]["slot"] = boss["assign"]["159"]["slot"]
        with self.assertRaisesRegex(ValueError, "follower slot"):
            priorities.cohorts(rows, boss)

    def test_door_intersections(self):
        doors = data("strategy", "scaling")["doors"]
        result = {row["wave"]: priorities.door_ranges(row)["ranges"] for row in doors}
        self.assertEqual(result[980], [{"from": 0, "to": 1, "positions": [1, 3]}])
        self.assertEqual([row["positions"] for row in result[990]], [[3], [1]])
        self.assertAlmostEqual(result[990][0]["to"], 50 / 107)
        for menu in doors:
            intervals = result[menu["wave"]]
            self.assertEqual(intervals[0]["from"], 0.0)
            self.assertEqual(intervals[-1]["to"], 1.0)
            for r in intervals:
                for f in [r["from"], r["to"], (r["from"] + r["to"]) / 2]:
                    amin = min(c["atk"] for c in menu["choices"])
                    work = {c["pos"]: c["hp"] / ((1 - f) + f * c["atk"] / amin) for c in menu["choices"]}
                    self.assertTrue(
                        all(math.isclose(work[p], min(work.values())) for p in r["positions"])
                    )

    def test_wait_distribution(self):
        self.assertEqual(priorities.attempts([1, 1, 1]), {"mean": 3.0, "median": 3, "p90": 3})
        self.assertEqual(priorities.attempts([0.5]), {"mean": 2.0, "median": 1, "p90": 4})
        self.assertEqual(priorities.attempts([0.5, 0.5]), {"mean": 4.0, "median": 3, "p90": 7})
        with self.assertRaises(ValueError):
            priorities.attempts([0])
        rates = data("tactics", "funding")
        needs = data("tactics", "training")["pairs"]
        result = priorities.supply(rates, needs)
        for key, values in result.items():
            d = next(r for r in rates if r["machine"] == key and r["symbol"] == "D")
            delta = values["four_pairs"]["mean"] - values["one_D_in_hand"]["mean"]
            self.assertAlmostEqual(delta, d["trials"] / d["successes"])

    def test_priority_report(self):
        with redirect_stdout(io.StringIO()):
            report = priorities.run(BASE, verify=True)
        result = analyze.read(report)
        self.assertEqual(result["supply"]["blast"]["four_pairs"]["p90"], 370)
        items = result["items"]
        records = items["decoy"]
        self.assertEqual(len(records), 49)
        self.assertEqual(sum(r["follower_max"] > 0 for r in records), 14)
        self.assertFalse(any(r["wave"] == 1199 for r in records))
        self.assertEqual(items["guardian_totem_attack_query"]["without_minion"], 72)

    def test_decoy_uses_follower_hp(self):
        item = analyze.read(BASE / data("strategy", "manifest")["catalog"] / "items_stage1.json")["51"]
        battle = panel("gatekeeper")["stages"][1]
        record = priorities.decoy("gatekeeper", battle, item)
        self.assertEqual(record["dummy_max"], 16550336865795)
        self.assertEqual(record["paid_max"], 318)
        for x in battle["friends"].values():
            if x.get("isShadowMinion"):
                x["maxhp"] = 1
        with self.assertRaisesRegex(ValueError, "Decoy Dummy"):
            priorities.decoy("gatekeeper", battle, item)


class IntegrityChecks(unittest.TestCase):
    def test_invalid_input_is_rejected(self):
        blob = raw("gatekeeper")[0]
        headers = blob.splitlines()
        self.assertEqual(len(headers), 3)
        examples = [
            b"",
            b"{}",
            blob[:-16],
            b"\n".join(headers[:-1]),
            b"\n".join(headers[:2] + headers[1:]),
            blob.replace(b'"stage":1', b'"stage":2', 1),
            blob.replace(b'"stage":1', b'"stage":1,"stage":1', 1),
            blob.replace(b'"stage":1', b'"stage":NaN', 1),
            blob.replace(b'"stage":1', b'"stage":1e500', 1),
            blob.replace(b'"gatekeeper"', b'"unplanned"', 1),
            blob.replace(b'"count":1}', b'"count":2}', 1),
            b"\n".join([headers[0], b'{"name":"gatekeeper","data":{"error":"oops"}}', headers[-1]]),
            b"\n".join([headers[0], b'{"name":"spread","data":{"x":1}}', headers[-1]]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "raw.jsonl"
            for i, content in enumerate(examples):
                self.assertNotEqual(blob, content)
                src.write_bytes(content)
                with self.subTest(case=i), self.assertRaises(ValueError):
                    study.stream(src)

    def test_reject_crossed_catalog(self):
        cat = BASE / data("strategy", "manifest")["catalog"]
        with self.assertRaisesRegex(ValueError, "Crossed Lua"):
            study.results(JOBS["gatekeeper"] / "raw/results.jsonl.gz", cat)

    def test_reject_mixed_modes(self):
        current = data("upgrades", "manifest")
        with self.assertRaisesRegex(ValueError, "same study"):
            study.changes(JOBS["strategy"], current, {})

    def test_reject_changed_code(self):
        cat = BASE / data("gatekeeper", "manifest")["catalog"]
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / cat.name
            shutil.copytree(cat, clone)
            meta = analyze.read(clone / "manifest.json")
            meta["files"]["combined.lua"] = "0" * 64
            analyze.write(clone / "manifest.json", meta)
            with self.assertRaisesRegex(ValueError, "assembly"):
                study.results(JOBS["gatekeeper"] / "raw/results.jsonl.gz", clone)

    def test_reject_edited_export(self):
        path = JOBS["upgrades"]
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / path.name
            shutil.copytree(path, clone)
            (clone / "cohorts.csv").write_bytes(b"edited")
            with self.assertRaisesRegex(ValueError, "files changed"):
                study.read_snapshot(clone)

    def test_offline_rebuild(self):
        with redirect_stdout(io.StringIO()):
            for name, path in JOBS.items():
                with self.subTest(name=name):
                    study.replay(path)
            target = outlook.run(BASE, verify=True)
        result = analyze.read(target / "decisions.json")
        self.assertEqual(result["review"], {})
        self.assertEqual(result["checks"], 376)
        self.assertEqual(result["pairs"]["distributed"]["leftover"], {"A": 1, "D": 1, "W": 1})
        row = next(q for q in result["forecast"] if q["wave"] == 1300)
        self.assertLess(row["renewed_seconds"], row["retained_seconds"])
        self.assertLess(row["renewed_pairs_seconds"], row["renewed_seconds"])
        self.assertLess(row["renewed_capped_levels_seconds"], row["renewed_pairs_seconds"])

    def test_review_stops_forecast(self):
        result = {
            "strategy": {
                "waves": data("strategy", "waves"),
                "audit": {"review": ["different multiplier"], "checks": 1, "changed": 1},
            }
        }
        out = outlook.derive(result, {})
        self.assertIn("strategy", out["review"])
        self.assertNotIn("forecast", out)

    def test_ambiguous_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for name in ("strategy-first", "strategy-second"):
                (path / name).mkdir()
                (path / name / "manifest.json").write_text("{}", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "found 2"):
                outlook.package(path)


if __name__ == "__main__":
    unittest.main()
