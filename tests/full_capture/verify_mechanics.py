"""Reparse a complete mechanics capture and compare the published evidence."""
from __future__ import annotations

import json
import tempfile
import unittest
from collections import Counter
from hashlib import sha256
from pathlib import Path

from autobound.catalog import analyze, measure, query
from autobound.mechanics.combat import auras
from autobound.workspace import source_file
from tests.full_capture import capture_folder


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = capture_folder()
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
