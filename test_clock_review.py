"""Reject clock exceptions while retaining their original labels and outcomes."""

import gzip
import unittest

import clock_review
import expedition
import private_study
from expedition_store import load, packed


class RejectedPanel(unittest.TestCase):
    def test_excluded_battles_fail_normal_clock(self):
        folder = private_study.ROOT / "clock_review-27477013-e63afe309566"
        info = load(folder / clock_review.OUTPUTS[0])
        self.assertFalse(info["eligible_for_clear"])
        self.assertEqual(
            info["rejected_panel"],
            load(expedition.HERE / "evaluation.json")["comparison"],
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
                r = expedition.parse_line(line)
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
