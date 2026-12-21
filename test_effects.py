import copy
import unittest

import effects
import status_index
from roster_index import load_book


class EvidencePlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = load_book()

    def test_scope(self):
        self.assertEqual([len(x) for x in effects.DESIGN.values()], [60, 12, 4])
        settings = {
            k: effects.digest(effects.HERE / k)
            for k in ("Strategy/00_setup.lua", *effects.SOURCES)
        }
        settings["study"] = "effects"
        self.assertEqual(effects.config(settings), 76)
        with self.assertRaises(ValueError):
            effects.config(dict(settings, clock="native:3"))

    def test_every_imprint_and_skill_has_a_record(self):
        rows = status_index.catalog(self.book)
        self.assertEqual(len(rows), 158)
        self.assertEqual(sum(bool(r["direct_donor"]) for r in rows), 31)
        at = {r["id"]: r for r in rows}
        self.assertEqual(at["blind"]["direct_donor"], "A/advanced")
        self.assertEqual(at["deadly_bullet"]["source_forms"], "Deadeye")
        self.assertIsNone(at["deadly_bullet"]["direct_donor"])
        self.assertIn("Outlaw", at["savage_slash"]["source_forms"])
        self.assertEqual(at["majesty"]["effect"], "enemy max HP and attack")
        changed = copy.deepcopy(self.book)
        changed["imprints"]["unknown"] = []
        with self.assertRaises(ValueError):
            status_index.catalog(changed)

    def test_awakening_ids_are_not_class_or_equipment_ids(self):
        rows = status_index.support(self.book)
        self.assertEqual(len(rows), 219)
        at = {(r["kind"], r["id"]): r for r in rows}
        self.assertEqual(len(at), len(rows))
        self.assertEqual(at["awakening", "D15"]["source_codes"], "D05 D06")
        self.assertIn("12%", at["awakening", "D15"]["last"])
        self.assertEqual(at["awakening", "A04"]["name"], "Focus Fire")
        self.assertEqual(at["item", "44"]["name"], "Necklace of Unity")
        self.assertEqual(at["item", "10"]["effect"], "root")

    def test_surplus_conversions(self):
        phantom = {
            "owner": "W09",
            "id": 71,
            "imprints": [
                {"id": k, "level": 3}
                for k in ("majesty", "poison", "volley", "lifesteal", "earthquake")
            ],
        }
        step = {
            "kind": "intake",
            "request": "convert",
            "victim": {
                "id": 110,
                "rank": 1,
                "level": 1,
                "symbol": "A",
                "grade": "prism",
            },
            "before": {"owner": "A09", "imprints": [], "level": 330},
            "after": {"owner": "A09", "imprints": [], "level": 339},
            "tag": "timeless",
            "sealBefore": {"used": 151},
            "sealAfter": {"used": 151},
        }
        row = {
            "wave": 151,
            "field": [phantom],
            "openRoster": [phantom],
            "steps": [step],
        }
        self.assertEqual(
            list(status_index.spare(row, self.book)),
            [
                {
                    "id": 110,
                    "wave": 151,
                    "signature": "timeless",
                    "family": "A/prism",
                    "forgone": 9,
                }
            ],
        )
        for kwargs in (
            {"request": "replace"},
            {"sealBefore": {}},
            {"victim": dict(step["victim"], rank=2)},
            {"victim": dict(step["victim"], grade="normal"), "tag": "volley"},
        ):
            self.assertEqual(
                list(
                    status_index.spare(
                        dict(row, steps=[dict(step, **kwargs)]), self.book
                    )
                ),
                [],
            )
        audit = status_index.StatusAudit()
        list(audit.observe([dict(row, wave=149), row]))
        (option,) = audit.opportunities()
        self.assertEqual(option["original_seraph_levels"], 9)
        self.assertIsNone(option["fifth"])

    def test_poison_power_and_pulse_fraction_are_separate(self):
        row = {
            "wave": 900,
            "field": [
                {"id": 71, "owner": "W09", "imprints": [{"id": "poison", "level": 3}]}
            ],
            "combat": {"foes": [{"boss": True, "hp": 4.2666323357920845e17}]},
        }
        audit = status_index.StatusAudit()
        list(audit.observe([row]))
        (pulse,) = audit.pulses
        self.assertEqual((pulse["raw_pulse"], pulse["raw_max"]), (20625, 25781))
        self.assertLess(pulse["fraction"], 5e-14)
