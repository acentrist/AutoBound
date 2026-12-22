"""Offline integrity checks. No game, Steam, network or Lua execution required."""
import sys
import tempfile
import unittest
from pathlib import Path

from autobound.workspace import PROJECT, source_file

sys.dont_write_bytecode = True
from autobound.catalog import analyze as app

BASE = PROJECT
BUILD = BASE / "output" / "build-27477013-a7026c71322c"

class CatalogChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=BUILD/"raw"/"tables.tsv"
        cls.manifest=app.read(BUILD/"manifest.json")
        raw,metadata=app.parse(cls.source)
        cls.data=app.normalize(raw,metadata)

    def test_input_fingerprints(self):
        self.assertEqual(app.digest(self.source),self.manifest["sha256"])
        # The original Windows catalog predates the switch to canonical LF.
        # Keep this immutable reader fixture and pin the live writer in the Lab pair.
        self.assertEqual(self.manifest["parser_sha256"],
                         "7d9d5d83244a88f045dd67b4018e469afc54b7def449c2c7e52ea75f7042061d")
        for f in ("observe.lua","lovely.toml"):
            self.assertEqual(app.digest(source_file("Catalog")/f),self.manifest["files"][f])

    def test_platform_independent_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"sample.json"
            app.write(path, {"key": "LÖVE"})
            self.assertNotIn(b"\r",path.read_bytes())
            self.assertEqual(app.read(path), {"key": "LÖVE"})

    def test_all_outputs(self):
        self.assertEqual(set(self.manifest["counts"]), set(self.data))
        for file,records in self.data.items():
            with self.subTest(file=file):
                self.assertEqual(app.read(BUILD/(file+".json")),records)
                self.assertEqual(self.manifest["counts"][file],len(records))

    def test_build_specific_coverage(self):
        for k,n in {"cores":48,"characters":148,"traits":32,"skills":125,"items_all":63,
                    "items_stage1":42,"quests":68,"imprints":33,"stones":15,
                    "awakenings":177,"awakening_owners":62,"wave_queries":1000}.items():
            self.assertEqual(len(self.data[k]),n)
        self.assertEqual(self.data["characters"]["CrownRevenant"]["name_en"],"Titan")
        self.assertEqual(self.data["characters"]["CrownRevenant"]["faction"],"abyss")
        self.assertEqual(self.data["characters"]["CrownRevenant"]["skill_ids"],["titans_gaze"])
        self.assertEqual(self.data["signature_queries"]["Joker"]["special"],"shrink")
        self.assertNotIn("12",self.data["items_stage1"])
        self.assertIn("49",self.data["items_stage1"])
        self.assertTrue(self.data["wave_queries"]["0040"]["isDoorWave"])
        self.assertFalse(self.data["wave_queries"]["0039"]["isDoorWave"])
        self.assertTrue(self.data["wave_queries"]["0100"]["isGatekeeperWave"])
        self.assertEqual(self.data["wave_queries"]["0131"]["eliteCount"],4)
        self.assertEqual(self.data["stones"]["08"]["probs"]["normal"],0)

    def test_bad_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"invalid.tsv"
            for rows in [b"slotbound_catalog\t1\t11.5\tLJ\nroot\tbad\t1\n",
                         b"slotbound_catalog\t1\t11.5\tLJ\nroot\tbad\t2\nend\t1\t1\n"]:
                p.write_bytes(rows)
                with self.assertRaises(ValueError):app.parse(p)

    def test_diff(self):
        changes=list(app.changes({"01":{"cost":2},"02":3},{"01":{"cost":4},"03":3}))
        self.assertEqual([r["op"] for r in changes],["change","remove","add"])
        self.assertEqual(changes[0]["path"],"/01/cost")
        sample=app.read(source_file("repeatability.json"))["runtime_observations"]
        self.assertEqual(len(sample),2)
        old=self.data["awakenings"]
        self.assertEqual(len(app.split_variations(old,old,sample)[1]),2)
        self.assertEqual(len(app.split_variations(old,{},sample)[0]),2)
        self.assertEqual(app.unescape("25%25%0A%09%250A"),"25%\n\t%0A")
if __name__=="__main__": unittest.main(verbosity=2)
