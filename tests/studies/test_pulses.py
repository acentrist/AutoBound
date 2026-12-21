"""Check damage rounding, collisions and study provenance without a game process."""

import math
import unittest

from autobound.core.records import digest, load
from autobound.studies import pulses
from autobound.workspace import source_file


class NaturalHP(unittest.TestCase):
    def field(self):
        hp = float(2**64)
        events = [dict(owner=True, dot=True, burn=True, n=150, tick=i, time=i/60, mult=1)
                  for i in range(1, 4)]
        actions = [dict(before=hp, after=hp, loss=0, tick=i, ni=1, nh=1) for i in range(1, 4)]
        return dict(inputs=events, hits=list(events), defended=list(events), transactions=actions,
                    ticks=3, entry=0, exit=1, boss=dict(hp=hp, maxhp=hp), final=hp)

    def test_event_with_no_change_in_representable_health(self):
        rows, total = pulses.classify(self.field(), "W06")
        self.assertEqual((total, len(rows)), (3, 3))
        self.assertEqual(rows[0]["lost"], 0)
        self.assertEqual(rows[0]["hit"], 150)
        self.assertEqual(rows[0]["ulp"], math.ulp(2.0**64))

    def test_exclude_only_overlapping_inputs(self):
        r = self.field()
        r["inputs"].append(dict(owner=True, tick=2, n=1000, basicAttack=True))
        r["transactions"][1]["ni"] = 2
        rows, total = pulses.classify(r, "W06")
        self.assertEqual((total, [x["tick"] for x in rows]), (3, [1, 3]))

    def test_inconsistent_measurement(self):
        for field, attr, value in (("transactions", "loss", 1), ("transactions", "ni", 2),
                                   ("inputs", "n", 200), ("inputs", "mult", 5),
                                   ("transactions", "after", 0), ("hits", "tick", 5)):
            r = self.field()
            r[field][0][attr] = value
            with self.subTest(field=field, attr=attr), self.assertRaises(ValueError):
                pulses.classify(r, "W06")

    def test_separate_from_expeditions(self):
        meta = {p: digest(source_file(p)) for p in pulses.SOURCES}
        meta.update(study="pulses", build="27477013")
        self.assertEqual(pulses.config(meta), 15)
        for extra in ({"spec":"abc"}, {"study":"expedition"}, {"Clock/10_receipts.lua":"x"},
                      {"Pulses/90_clock.lua":"changed"}):
            with self.assertRaises(ValueError):
                pulses.config(meta | extra)

    def test_first_and_last_times_against_natural_boss_hp(self):
        root = pulses.private_study.ROOT / "pulses-27477013-8139125dac41"
        report = load(root / "measurement.json")
        self.assertFalse(report["eligible_for_clear"])
        measured = {(x["tag"], x["entry"]):x for x in report["summary"]}
        self.assertEqual(sum(x["isolated"] for x in measured.values()), 116)
        self.assertEqual({measured["poison", t]["median_loss"] for t in pulses.TIMES}, {49152})
        for tag in ("W06", "S02", "S07", "ruin"):
            first = measured[tag, 0]
            last = measured[tag, 416]
            self.assertEqual(first["isolated"], first["zero"])
            self.assertGreater(first["first_hit"], 0)
            self.assertEqual(last["first_hit"], 1_000_000_000 * first["first_defended"])
            self.assertLessEqual(abs(last["first_hit"] - last["first_loss"]), math.ulp(last["max_hp"]) / 2)
