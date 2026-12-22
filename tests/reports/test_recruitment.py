"""Separate available inputs, transfers and the first live recruit."""

import unittest
from types import SimpleNamespace

from autobound.reports import recruitment


def archer(i, *marks):
    return {
        "id": i,
        "symbol": "A",
        "grade": "advanced",
        "imprints": [{"id": k, "level": 1} for k in marks],
    }


class Allocation(unittest.TestCase):
    def test_cap_and_distinct_recipients(self):
        before = archer(1, "blind")
        after = archer(1, "blind", "earthquake")
        seraph = {
            "id": 2,
            "owner": "A09",
            "symbol": "A",
            "grade": "prism",
            "imprints": [{"id": "earthquake", "level": 5}],
        }
        sample = {
            "field": [
                after,
                seraph,
                archer(3, "blind"),
                archer(4, "earthquake"),
                {"follower": True},
            ],
            "steps": [
                {
                    "kind": "intake",
                    "before": before,
                    "after": after,
                    "tag": "earthquake",
                },
                {
                    "kind": "intake",
                    "before": seraph,
                    "after": seraph,
                    "tag": "earthquake",
                },
                {"kind": "promotion"},
            ],
        }
        self.assertEqual(
            recruitment.markers(sample),
            {
                "archers": 3,
                "stun_archers": 2,
                "control_archers": 1,
                "stun_spent": 2,
                "stun_to_archer": 1,
                "stun_new_archer": 1,
                "stun_to_seraph": 1,
                "stun_capped": 1,
            },
        )

    def test_stop_at_first_recruit_and_censor_later_waves(self):
        observations = []
        for wave in range(1, 154):
            observations.append(
                {
                    "wave": wave,
                    "win": wave < 152,
                    "lost": 0,
                    "seraph": 1,
                    "task": "earthquake" if wave <= 4 else "recruits",
                    "target": "W" if wave <= 4 else "D",
                    "overlord": int(wave >= 5),
                    "recruits": int(wave == 6),
                    "stun_archers": 3,
                    "control_archers": 2,
                    "followers": int(wave >= 6),
                    "stun_to_seraph": 1,
                    "stun_to_archer": 0,
                    "stun_spent": 1,
                    "stun_capped": 1,
                    "stun_new_archer": 0,
                }
            )
        path = SimpleNamespace(
            rows=observations,
            id="test",
            cfg={"policy": "hammer", "label": 99, "waves": 1000},
        )
        x = recruitment.row(path)
        self.assertEqual(
            (x["through"], x["first_D_order"], x["overlord"], x["first_recruit"]),
            (151, 5, 5, 6),
        )
        self.assertEqual(
            (x["stun_to_seraph"], x["stun_capped"], x["wait_for_earthquake"]), (6, 6, 4)
        )
        self.assertTrue(x["perfect_151"])
        self.assertIsNone(x["first_problem"])
        self.assertFalse(x["joint_151"])
        self.assertEqual(x["first_gap"], "four followers")
        observations[149].update(followers=4)
        observations[150].update(control_archers=5)
        self.assertFalse(recruitment.row(path)["joint_151"])
        observations[150].update(followers=4)
        self.assertTrue(recruitment.row(path)["joint_151"])
        self.assertEqual(recruitment.row(path)["first_joint_formation"], 151)
        observations[2]["lost"] = 1
        self.assertFalse(recruitment.row(path)["joint_151"])
        observations[2]["lost"] = 0
        path.rows = observations[:4]
        x = recruitment.row(path)
        self.assertIsNone(x["first_recruit"])
        self.assertEqual((x["longest_wait"], x["stun_capped"]), (4, 4))
        self.assertFalse(x["perfect_151"])
