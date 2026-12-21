"""Reject clock exceptions while retaining their original labels and outcomes."""

import gzip
import unittest

from autobound.campaign import expedition
from autobound.core.records import load, packed, parse_line
from autobound.studies import clock_review, private_study
from autobound.workspace import source_file


class RejectedPanel(unittest.TestCase):
    def test_expiring_boss_does_not_certify_mislabelled_actors(self):
        folder = private_study.ROOT / "clock_review-27477013-d512363d2f15"
        info = load(folder / clock_review.OUTPUTS[0])
        self.assertFalse(info["eligible_for_clear"])
        self.assertEqual(len(info["rejected_checks"]), 12)
        self.assertEqual([r["wave"] for r in info["admission_discrepancies"]], [80,100,110,70])
        self.assertEqual(sum(r["status"] == "invalid" for r in info["outcomes"]), 3)
        self.assertEqual(len(info["outcomes"]), 10)
        self.assertEqual(len(info["violations"]), 109)
        with gzip.open(folder / packed("mods/waves.jsonl"), "rt", encoding="utf-8") as reader:
            row = next(e["value"] for e in map(parse_line, reader)
                       if e["run"] == 3 and e["kind"] == "wave" and e["value"]["wave"] == 80)
        self.assertEqual(clock_review.admission_mismatch(3, row), info["admission_discrepancies"][0])
        row["fighters"][-1]["sym"] = "other"
        with self.assertRaises(ValueError):
            clock_review.admission_mismatch(3, row)

    def test_excluded_battles_fail_normal_clock(self):
        folder = private_study.ROOT / "clock_review-27477013-e63afe309566"
        info = load(folder / clock_review.OUTPUTS[0])
        self.assertFalse(info["eligible_for_clear"])
        self.assertEqual(
            info["rejected_panel"],
            load(source_file("evaluation.json"))["comparison"],
        )
        self.assertEqual([x["waves"] for x in info["outcomes"]], [145, 147, 149])
        self.assertTrue(
            all(
                x["status"] == "defeat" and x["decision"] is None
                for x in info["outcomes"]
            )
        )
        self.assertEqual(
            [(x["wave"], x["difference_in_updates"]) for x in info["violations"]],
            [(7, -4), (10, -4)],
        )
        caught = []
        with gzip.open(
            folder / packed("mods/waves.jsonl"), "rt", encoding="utf-8"
        ) as reader:
            for line in reader:
                r = parse_line(line)
                if r["run"] != 1:
                    break
                if r["kind"] != "wave":
                    continue
                if r["value"]["wave"] > 10:
                    break
                try:
                    expedition.fixed_clock(r["value"])
                except ValueError as exc:
                    self.assertIn("Battle clock drift", str(exc))
                    caught.append(r["value"]["wave"])
        self.assertEqual(caught, [7, 10])
