"""Offline regression tests. Use a local snapshot, never Steam or live input."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from collections import Counter
from hashlib import sha256
from pathlib import Path

from autobound.catalog import analyze, measure, query, review
from autobound.mechanics import rules
from autobound.mechanics.combat import auras
from autobound.mechanics.economy import sessions
from autobound.mechanics.slots import study, wheel
from autobound.workspace import source_file

WEIGHTS = dict(W=0.2, A=0.2, S=0.2, M=0.15, H=0.15, D=0.1)


class Rules(unittest.TestCase):
    def test_spin_cost_precedence(self):
        self.assertEqual(sessions.spin_price(251, leaf=True, rewind=True, miss=True, last=20), 30)
        self.assertEqual(sessions.spin_price(99, leaf=True, miss=True), 0)
        self.assertFalse(sessions.purchase(199, 6, 1, 100, double=True)["began"])
        self.assertFalse(sessions.purchase(299, 2, 0, 100, double=True, last_discount=50)["began"])
        self.assertEqual(sessions.purchase(250, 1, 0, 100, double=True, last_discount=50),
                         dict(began=True, paid=1, price=50, nextPrice=150, coins=0, credits=0,
                              remaining=0, multiplier=2))
        self.assertEqual(sessions.purchase(200, 6, 3, 100, double=True)["coins"], 0)
        self.assertEqual(sessions.purchase(0, 0, 1, 100)["credits"], 1)
        with self.assertRaises(ValueError):
            sessions.purchase(100, -1, 0, 100)

    def test_relative_fall_times(self):
        events = [{"t": 1, "actor": 1, "hp": 10}, {"t": 2, "actor": 1, "hp": 0},
                  {"t": 5, "actor": 2, "hp": 0}, {"t": 6, "actor": 1, "hp": 0},
                  {"t": 7, "actor": 2, "hp": 4}, {"t": 8, "actor": 1, "hp": 3}]
        self.assertEqual(auras.return_trace(dict(events=events)),
                         [dict(actor=2,hp=4,delay=2,attack=None), dict(actor=1,hp=3,delay=6,attack=None)])

    def test_jackpot_and_assignment(self):
        self.assertEqual(rules.payout("WJJJJJJJJ"), {"award": True, "prism": 6})
        self.assertEqual(rules.payout("JJJJJJJJJ"), {"award": True, "prism": None})
        self.assertFalse(rules.payout("WWWWWWWWW", 224)["award"])
        self.assertTrue(rules.payout("WWWWWWWWW", 225)["award"])
        self.assertEqual(rules.payout("WJJJJJJJJ", reverse=True)["prism"], 8)
        self.assertEqual(rules.evaluate(["Joker"]*9), rules.evaluate("J"*9))
        # All eight lines can win with distinct symbols on disjoint lines.
        lines, jackpot = rules.evaluate("WWJJJAWWJ")
        self.assertEqual(len(lines), 8)
        self.assertEqual(lines[2], "A")
        self.assertFalse(jackpot)
        self.assertFalse(rules.payout("WWJJJAWWJ")["award"])

    def test_boundaries(self):
        self.assertEqual(rules.growth(0), dict(hp=1, atk=1, aspd=1))
        self.assertAlmostEqual(rules.growth(30)["atk"]-rules.growth(29)["atk"], 0.005)
        self.assertAlmostEqual(rules.growth(200)["aspd"]-rules.growth(199)["aspd"], 0.0005)
        self.assertAlmostEqual(rules.absorb_gain(10, [1, 5], 2, "prism"), 20)
        self.assertEqual(rules.absorb_gain(3), 2)
        x = dict(hp=520, atk=72, aspd=2.6)
        y = x
        for i in range(1, 26):
            y = rules.after_absorb(y, i, i+1)
        self.assertEqual(y["hp"], 720)
        self.assertEqual(rules.after_absorb(x, 1, 26)["hp"], 715)
        for args in [(0,), (1, [6]), (1, [0])]:
            with self.assertRaises(ValueError):
                rules.absorb_gain(*args)
        with self.assertRaises(ValueError):
            rules.after_absorb(x, 30, 10)

    def test_grade(self):
        self.assertEqual(rules.grade_boost(1000, 1000, False, True, 3)[0], rules.BASE_GRADE)
        for phase, start in ((1, 80), (2, 70), (3, 60)):
            p, a, b = rules.grade_boost(20, start, True, True, phase)
            self.assertEqual((a, b), (20, start))
            self.assertAlmostEqual(p["rare"], 0.065)
            self.assertAlmostEqual(p["legendary"], 0.009)
        p, a, b = rules.grade_boost(500, 500, True, True, 3)
        self.assertAlmostEqual(p["normal"]+p["advanced"], 0)
        self.assertAlmostEqual(p["prism"], 0.001)
        self.assertAlmostEqual(sum(p.values()), 1)

    def test_prior_rows(self):
        from itertools import product
        from math import prod
        # Enumerate three labels independently. The two other labels denote
        # all Jokers and all non-target ordinary symbols.
        for p, j in [(0.25, 0), (0.147, .02), (.3, .65)]:
            pr = {"W": p, "J": j, ".": 1-p-j}
            a, b = 0., 0.
            for draw in product(pr, repeat=9):
                grid = "".join(draw)
                mass = prod(pr[x] for x in draw)
                if grid.count("W") >= 2:
                    a += mass
                elif any(grid[i:i+3].replace("J", "").startswith("W.") for i in (0, 3, 6)):
                    b += mass
            x, y = wheel.prior_blast(p, j)
            self.assertAlmostEqual(a, x)
            self.assertAlmostEqual(b, y)
        with self.assertRaises(ValueError):
            wheel.prior_blast(.7, .5)
        with self.assertRaises(ValueError):
            wheel.forecast(WEIGHTS, ["15", "39", "41"])

    def test_draw_model(self):
        self.assertAlmostEqual(rules.projected(WEIGHTS, "W", "A")["W"], 4/13)
        self.assertEqual(rules.projected(WEIGHTS, "W", "A")["A"], 0)
        reference = "04 07 12 13 15 19 22 39".split()
        x = study.opening(WEIGHTS, reference)
        self.assertAlmostEqual(x["direct"], 0.004028906963979111)
        self.assertAlmostEqual(x["combined"], x["direct"]+x["one_miss"]*(1+8/13)/9)
        self.assertLess(study.opening(WEIGHTS, reference, donor=False)["direct"], x["direct"])
        self.assertLess(study.opening(WEIGHTS, reference, ban=None)["direct"], x["direct"])
        self.assertAlmostEqual(study.target_lines(0, 0, 0.2, 0), 8*0.2**3)
        self.assertAlmostEqual(study.target_lines(9, 0, 0, 0), 8)
        self.assertAlmostEqual(study.target_lines(0, 9, 0.1, 0.01), 0)
        with self.assertRaises(ValueError):
            study.opening(WEIGHTS, ["25"])
        with self.assertRaises(ValueError):
            study.opening(WEIGHTS, reference, ban="W")

    def test_spore_and_gear(self):
        p = rules.prepared_weights(WEIGHTS, "W", "A", "W", 0.02)
        self.assertAlmostEqual(p["W"], 0.5299498377102391)
        self.assertEqual(p["A"], 0)
        self.assertAlmostEqual(sum(p.values()), 1)
        self.assertAlmostEqual(rules.prepared_weights(WEIGHTS, "S", None, "W", 0.02)["W"], 0.4/0.98)
        self.assertAlmostEqual(rules.prepared_weights(WEIGHTS, "S", "W", "W", 0.02)["S"], 4/13)
        self.assertEqual(rules.gear_level(2, 3, "BATTLE", 5, 0), dict(effective=4, bonus=2, maxed=False))
        self.assertEqual(rules.gear_level(3, 3, "TRAINING", 5, 0), dict(effective=3, bonus=0, maxed=True))
        self.assertEqual(rules.gear_level(1, 2, "BATTLE", 3, 3, True), dict(effective=1, bonus=0, maxed=False))
        with self.assertRaises(ValueError):
            rules.prepared_weights(WEIGHTS, spore="W", joker=0.9)

    def test_conditional_model(self):
        ids = "04 07 12 15 19 22 27 45".split()
        p = wheel.forecast(WEIGHTS, ids, blast=True)
        self.assertAlmostEqual(p["direct"], (0.5299498377102391*.98+.02)**5)
        self.assertAlmostEqual(p["queued"], p["win"]-p["direct"])
        self.assertAlmostEqual(sum(p["free"]), p["queued"])
        self.assertAlmostEqual(p["mean_draws"], sum(i*v for i, v in enumerate(p["free"])))
        self.assertAlmostEqual(p["combined"], p["direct"]+p["extra_step"])
        self.assertGreater(p["combined"], wheel.forecast(WEIGHTS, ids, blast=True, released=True)["combined"])
        self.assertLess(wheel.forecast(WEIGHTS, ids)["combined"], p["combined"])
        self.assertAlmostEqual(wheel.probabilities(WEIGHTS, "W", 0, 6)["direct"], 1)
        self.assertAlmostEqual(wheel.probabilities(WEIGHTS, "W", 0, 6)["queued"], 0)
        with self.assertRaises(ValueError):
            wheel.forecast(WEIGHTS, ["15", "45", "36"])
        with self.assertRaises(ValueError):
            wheel.forecast(WEIGHTS, ["13", "27"])

    def test_calendar(self):
        costs = dict(freePerWave=3, paidMaxPerWave=3, paidStartCost=100, paidCostStep=50)
        rows = study.calendar(["07", "14"], 0, [5]+[3]*11, costs)
        self.assertEqual(sum(v["spin_cost"]+v["first_bet"] for v in rows), 2650)
        self.assertEqual(sum(v["aligned"] for v in rows), 6)
        for n in (3, 6):
            self.assertFalse(any(v["aligned"] for v in study.calendar(["14"], 0, [n]*12, costs)))
        with self.assertRaises(ValueError):
            study.calendar([], 0, [7], costs)
        self.assertEqual(study.interval(0, 2000)["low"], 0)
        self.assertEqual(study.interval(2000, 2000)["high"], 1)

    def test_diagnostic_export_on_drift(self):
        records = [("meta", {"schema": 2}), ("quest_events", {"error": "renamed method"}),
                   ("new_suite", [1]), ("done", {"count": 2})]
        raw = b"\n".join(json.dumps(dict(name=k, data=v)).encode() for k, v in records)
        with tempfile.TemporaryDirectory() as root:
            out = Path(root)/"out"
            mods = Path(root)/"mods"
            mods.mkdir()
            (mods/"results.jsonl").write_bytes(raw)
            (mods/"tables.tsv").write_bytes(b"unrecognized")
            dest = review.retain(mods, "123", out, "mechanics")
            self.assertEqual(review.retain(mods, "123", out, "mechanics"), dest)
            self.assertEqual(measure.load_raw(dest/"results.jsonl.gz"), raw)
            meta = analyze.read(dest/"review.json")
            self.assertEqual(meta["status"], "UNVERIFIED")
            self.assertIn("core_spins", meta["lab"]["missing"])
            self.assertEqual(meta["lab"]["errors"], {"quest_events": "renamed method"})
            self.assertEqual(meta["lab"]["unknown"], ["new_suite"])
            self.assertFalse(list(out.glob("mechanics-*")))

    def test_recover_flushed_suites(self):
        lines = [{"name":"meta", "data":{"schema":2}}, {"name":"wave_income", "data":[1]},
                 {"name":"road", "data":{"mixed/11":{"error":"No batch"}}}]
        raw = b"".join(json.dumps(row).encode()+b"\n" for row in lines) + b'{"name":"partial"'
        with tempfile.TemporaryDirectory() as root:
            mods = Path(root)/"mods"
            mods.mkdir()
            (mods/"results.jsonl.tmp").write_bytes(raw)
            result = review.retain(mods, "4459590", Path(root)/"out", "incomplete")
            review_data = analyze.read(result/"review.json")
            self.assertEqual(review_data["incomplete_streams"], ["results.jsonl"])
            self.assertEqual(review_data["lab"]["readable"], ["meta", "wave_income"])
            self.assertFalse(review_data["lab"]["footer_present"])
            self.assertIn("line 4", review_data["lab"]["errors"])
            self.assertEqual(review_data["lab"]["errors"]["road/mixed/11"], "No batch")
            self.assertEqual(measure.load_raw(result/"results.jsonl.gz"), raw)
            with self.assertRaises(ValueError):
                measure.parse(raw)

    def test_sequence_interruption(self):
        data = (b'{"name":"road","data":{"left/11":{"rows":[{"a":"{}"}]},'
                b'"right/22":{"error":"unexpected state"},"right/33":{"rows":[{"id":')
        note = review.inspect(data)
        self.assertEqual(note["partial_sequences"]["line 1"]["readable"], ["left/11"])
        self.assertEqual(note["partial_sequences"]["line 1"]["errors"], {"right/22":"unexpected state"})
        self.assertIn("road", note["missing"])
        self.assertNotIn("road", note["readable"])
        self.assertFalse(note["footer_present"])
        with self.assertRaises(ValueError):
            measure.parse(data)

    def test_parser_rejects_invalid_input(self):
        for bad in (b"", b"{}", b"[]", b'{"name":1,"data":[]}', b'{"name":"x","name":"x","data":0}',
                    b'{"name":"x","data":NaN}', b'{"name":"x","data":1e400}',
                    b'{"name":"x","data":{"$nonfinite":"inf"}}',
                    b'{"name":"meta","data":{}}', b'{"name":"../../x","data":[]}',
                    b'{"name":"x","data":{"error":"failed"}}'):
            with self.subTest(stream=bad):
                with self.assertRaises(ValueError):
                    measure.parse(bad)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        explicit = os.getenv("AUTOBOUND_MECHANICS")
        if explicit:
            cls.folder = Path(explicit).resolve()
        else:
            cls.folder = query.newest()
        cls.manifest = analyze.read(cls.folder/"manifest.json")
        cls.raw = measure.load_raw(cls.folder/"raw"/"results.jsonl.gz")
        cls.meta, cls.records = measure.parse(cls.raw)
        cls.catalog_dir = cls.folder.parent/cls.manifest["catalog"]
        cls.source, cls.catalog = measure.load_catalog(cls.catalog_dir)
        cls.data = measure.normalize(cls.records, cls.catalog)

    def test_source_and_output_fingerprints(self):
        self.assertEqual(sha256(self.raw).hexdigest(), self.manifest["raw_sha256"])
        self.assertEqual(analyze.digest(source_file("analyze.py")), self.source["parser_sha256"])
        self.assertEqual(self.meta["catalog_sha256"], self.source["sha256"])
        self.assertEqual(set(self.manifest["lab"]), {p.name for p in source_file("Lab").glob("*.lua")})
        for k, v in self.manifest["lab"].items():
            self.assertEqual(analyze.digest(source_file("Lab")/k), v)
            self.assertEqual(v, self.source["files"]["Lab/"+k])
        for k, v in self.manifest["analyzer"].items():
            self.assertEqual(analyze.digest(source_file(k)), v)
        self.assertEqual(set(self.manifest["files"]), set(self.data))
        for k, v in self.manifest["files"].items():
            with self.subTest(group=k):
                path = self.folder/(k+".json")
                self.assertEqual(analyze.digest(path), v)
                self.assertEqual(analyze.read(path), self.data[k])

    def test_audits(self):
        self.assertGreater(self.data["audit"]["checks"], 120000)
        self.assertEqual(self.data["audit"]["failed"], 0, self.data["audit"]["examples"][:3])
        diff = measure.differences(self.folder, self.data)
        self.assertFalse(diff["changed"])
        self.assertFalse(diff["observations"])
        self.assertEqual(len(self.data["core_pairs"]["pairs"]), 1064)
        self.assertEqual(len(self.data["item_pairs"]), 820)
        self.assertEqual(len(self.data["peddler_samples"]), 47)
        self.assertEqual(Counter(v["rank"] for v in self.data["forms"].values()), {1: 31, 2: 62, 3: 62})
        self.assertEqual(len(self.data["prism_five"]), 12)

    def test_reject_incomplete_or_mixed_capture(self):
        lines = self.raw.splitlines(keepends=True)
        with self.assertRaises(ValueError):
            measure.parse(b"".join(lines[:-1]))
        with self.assertRaises(ValueError):
            measure.parse(b"".join(lines[:2]+lines[1:]))
        invalid = dict(self.meta, catalog_sha256="f"*64)
        with tempfile.TemporaryDirectory() as root:
            raw = Path(root)/"altered.jsonl"
            raw.write_bytes(json.dumps(dict(name="meta", data=invalid)).encode()+b"\n"+b"".join(lines[1:]))
            with self.assertRaisesRegex(ValueError, "different captures"):
                measure.publish(raw, self.catalog_dir, Path(root))
            self.assertFalse(list(Path(root).glob("mechanics-*")))

    def test_change_classification(self):
        changed = dict(self.data)
        changed["forms"] = dict(self.data["forms"])
        code = "W/prism/3.1.1"
        changed["forms"][code] = dict(changed["forms"][code], maxhp=0)
        changed["combat_samples"] = dict(self.data["combat_samples"])
        del changed["combat_samples"][code]
        diff = measure.differences(self.folder, changed)
        self.assertEqual(sorted(diff["changed"]), ["forms"])
        self.assertEqual(sorted(diff["observations"]), ["combat_samples"])
        rejected = measure.audit(changed, self.catalog)
        self.assertGreater(rejected["failed"], 0)
        self.assertIn("forms", rejected["failures"])

    def test_exact_losing_board_mass(self):
        for label, row in self.data["recovery_profiles"].items():
            with self.subTest(profile=label):
                rates = row["given_loss"]
                self.assertAlmostEqual(row["loss"]+row["any_win"], 1)
                self.assertAlmostEqual(row["loss"], row["no_legal_correction"]+row["legal_correction"])
                self.assertAlmostEqual(sum(row["correction_candidate_count_given_loss"].values()), 1)
                self.assertAlmostEqual(sum(rates[f"candleColumns{i}"] for i in range(4)), 1)
                self.assertAlmostEqual(rates["downWithJoker"], 1-rates["candleColumns0"])
                self.assertLessEqual(rates["candleRandomColumn"], rates["downWithJoker"])
                self.assertLessEqual(rates["lampFangCube"], rates["anyFixed"])
                self.assertAlmostEqual(rates["up"], rates["down"])
                self.assertAlmostEqual(rates["cycleUp"], rates["cycleDown"])
        bare = self.data["recovery_profiles"]["bare"]
        self.assertAlmostEqual(bare["any_win"], self.data["slot_distribution"]["any_win"])
        self.assertAlmostEqual(bare["given_loss"]["fang"], .51294, places=5)
        self.assertAlmostEqual(bare["given_loss"]["candleRandomColumn"], .40742, places=5)

    def test_setup_denominators(self):
        for name, record in self.data["setup_trials"].items():
            result = self.data["trial_rates"]["setup_trials"][name]
            overall = result["overall"]["total"]
            self.assertEqual(overall["trials"], record["trials"])
            self.assertEqual(overall["count"], record["active"]["total"]+record["fallback"]["total"])
            self.assertLessEqual(overall["low"], overall["rate"])
            self.assertGreaterEqual(overall["high"], overall["rate"])
            if result["machine"] == "blast":
                self.assertEqual(result["when_blast_started"]["total"]["trials"], record["blasts"])
                self.assertEqual(result["when_no_blast"]["total"]["trials"], record["trials"]-record["blasts"])
            else:
                self.assertIsNone(result["when_blast_started"])
                self.assertIsNone(result["when_no_blast"])

    def test_settled_spins(self):
        d = self.data
        self.assertEqual(d["assist_gates"]["blast"]["initial"]["blast"], "need_spin")
        self.assertEqual(d["assist_gates"]["nudge"]["initial"]["nudge"], "need_spin")
        self.assertEqual(d["clock_settlement"]["clock"]["otherWave"]["cost"], 75)
        self.assertFalse(d["paid_steps"]["WWJJJAWWJ"][1]["award"])
        self.assertEqual(d["paid_steps"]["WJJJJJJJJ"][1]["prism"], 6)
        self.assertEqual(len(d["paid_steps"]["WJJJJJJJJ"][1]["spawn"]), 2)
        self.assertNotIn("prism", d["paid_steps"]["JJJJJJJJJ"][1])
        for target, table in d["spore_carry"].items():
            self.assertEqual(table["same"]["active"], target)
            self.assertNotIn("active", table["win"])
        for name, x in d["session_rates"].items():
            with self.subTest(session=name):
                t = x["step"]
                self.assertEqual(t["trials"], x["trials"])
                self.assertEqual(t["count"], x["first"]+x["torch"]+x["nudge"])
                self.assertEqual(x["multiplier_sum"], t["count"]*(2 if "07" in x["ids"] else 1))
                self.assertEqual(x["blast_uses"], x["spore"]["count"])
                if x["machine"] == "blast" and not x["second"]:
                    self.assertFalse(x["blast_uses"])
        self.assertIn("session_reference", d["reference"]["core:15"]["evidence"])

    def test_team_effects(self):
        ledger = self.catalog["imprints"]
        self.assertEqual(auras.majesty(ledger, dict(attack=159, cap=469235), [5,3]),
                         dict(attack=92, cap=258079))
        self.assertEqual(auras.ruin(ledger, 72, 3, 100), 5)
        self.assertEqual(auras.ruin(ledger, 88, 5, 100), 11)
        with self.assertRaises(ValueError):
            auras.ruin(ledger, 88, 5, 250)
        self.assertEqual(auras.recovery(ledger, 72, 520, 5, 0),
                         dict(hp=416, atk=100, undying=False, revived=True))
        self.assertEqual(auras.recovery(ledger, 72, 520, 5, 5),
                         auras.recovery(ledger, 72, 520, 0, 5))
        r = self.data["aura_rules"]["revival"]
        self.assertEqual(len(r), 12)
        self.assertEqual(r["M10"]["revival"]["0"][0]["delay"], 272)
        self.assertEqual(r["A10"]["revival"]["0"][0]["delay"], 102)
        self.assertEqual(r["W09"]["revival"]["2"], r["W09"]["revival"]["1"])
        self.assertEqual(r["W09"]["revival"]["1"][1]["hp"], 312)
        self.assertEqual(r["W09"]["revival"]["1"][1]["delay"], 101)

    def test_search_and_references(self):
        lib = query.Library(self.folder)
        self.assertEqual(len(lib.index), 1876)
        self.assertEqual(lib.get("upgrade", "CommAnd limIt II")["id"], "maxunit2")
        self.assertEqual(lib.get("form", "W09")["name"], "Phantom")
        self.assertEqual(lib.get("form", "W09"), lib.get("form", "W/prism/3.1.1"))
        self.assertNotEqual(lib.get("awakening", "W09")["name"], "Phantom")
        self.assertEqual(lib.get("form", "W09", details=True)["data"]["combat"]["primary"], "flash_barrage")
        self.assertEqual(lib.get("core", "Bloodline Seal")["id"], "15")
        self.assertEqual(lib.get("stone", "TwinStone", True)["data"]["stone_spins"]["lines"], {"2": 100})
        self.assertTrue(lib.get("wave", "100")["data"]["definition"]["gatekeeper"])
        self.assertEqual(len(lib.search(kind="item")), 42)
        self.assertFalse(lib.search("does not exist"))
        for x in ("lab/../file.json#", "lab/x.tsv#", "../../escape.json#"):
            with self.assertRaises(ValueError):
                query.resolve(x, lib.load)

    def test_event_boundaries(self):
        d = self.data
        on = d["nudge_effects"]["all"]
        self.assertEqual([x["first"]["gold"] for x in on["lost"]], [50, 50, 0, 50])
        self.assertTrue(on["paid"][0]["first"]["crest"])
        self.assertFalse(on["paid"][0]["event"]["newRewardWinningLines"])
        self.assertEqual([x["first"]["gold"] for x in on["joker"]], [0]*4)
        self.assertEqual(d["quest_windows"]["nudge"]["C14"], [[1, 5]])
        self.assertFalse(d["echo_usage"]["nudge"]["15"]["open"]["selected"])
        self.assertEqual(d["echo_usage"]["blast"]["30"]["open"]["used"], [2, 2, 0])
        self.assertEqual(d["quest_events"]["quests"]["B19"]["blast"]["same"], [0, 0])
        self.assertEqual(d["quest_events"]["quests"]["B19"]["blast"]["mixed"], [1, 1])
        self.assertEqual(d["quest_events"]["quests"]["B18"]["nudge"]["same"], [1, 1])

    def test_consistent_joins(self):
        forms = self.data["forms"]
        self.assertEqual(forms["W/prism/3.1.1"]["owner"], "W09")
        self.assertEqual(forms["W/prism/3.1.1"]["primary"], "flash_barrage")
        self.assertEqual(self.data["prism_five"]["W09"]["actor"]["maxhp"], 720)
        self.assertEqual(set(self.catalog["imprints"])-set(self.data["imprint_paths"]), {"fortify", "amplify"})
        self.assertEqual(self.data["slot_distribution"]["represented_boards"], 7**9)
        self.assertAlmostEqual(self.data["slot_distribution"]["any_win"], 0.22740518028906256)
        self.assertAlmostEqual(self.data["slot_distribution"]["jackpot"], 1.61388671875e-6)
        self.assertEqual(self.data["jackpot_payout"]["cases"]["WWJJJAWWJ"]["award"], False)


if __name__ == "__main__":
    unittest.main()
