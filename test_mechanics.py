"""Offline regression tests. Use a local snapshot, never Steam or live input."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import tempfile
import unittest

import analyze
import measure
import rules
import study


HERE = Path(__file__).resolve().parent
WEIGHTS = dict(W=0.2, A=0.2, S=0.2, M=0.15, H=0.15, D=0.1)


class Rules(unittest.TestCase):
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
            supplied = sorted((HERE/"output").glob("mechanics-27477013-*/manifest.json"))
            if not supplied:
                raise RuntimeError("Reference data missing. Set AUTOBOUND_MECHANICS to the matching directory.")
            cls.folder = supplied[-1].parent
        cls.manifest = analyze.read(cls.folder/"manifest.json")
        cls.raw = measure.load_raw(cls.folder/"raw"/"results.jsonl.gz")
        cls.meta, cls.records = measure.parse(cls.raw)
        cls.catalog_dir = cls.folder.parent/cls.manifest["catalog"]
        cls.source, cls.catalog = measure.load_catalog(cls.catalog_dir)
        cls.data = measure.normalize(cls.records, cls.catalog)

    def test_source_and_output_fingerprints(self):
        self.assertEqual(sha256(self.raw).hexdigest(), self.manifest["raw_sha256"])
        self.assertEqual(self.meta["catalog_sha256"], self.source["sha256"])
        self.assertEqual(set(self.manifest["lab"]), {p.name for p in (HERE/"Lab").glob("*.lua")})
        for k, v in self.manifest["lab"].items():
            self.assertEqual(analyze.digest(HERE/"Lab"/k), v)
            self.assertEqual(v, self.source["files"]["Lab/"+k])
        for k, v in self.manifest["analyzer"].items():
            self.assertEqual(analyze.digest(HERE/k), v)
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
