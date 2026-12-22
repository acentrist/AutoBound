"""Keep imprint changes separate from level gain and logged HP loss."""
import unittest

from autobound.reports import late_training as study
from autobound.reports.campaign_report import table


def observations(waves):
    for i in range(1, waves+1):
        before = dict(id=10, level=i+20, imprints=[dict(id="overlord", level=4 if i == 1 else 5)])
        after = dict(id=10, level=i+21, imprints=[dict(id="overlord", level=5)])
        yield dict(wave=i, steps=[dict(kind="intake", before=before, after=after)],
                   combat=dict(foes=[dict(hp=75), dict(hp=25)]),
                   fighters=[dict(id=10, atkPeriod=.2, maxhp=500)])


def metrics(n=120):
    return [dict(wave=i, encounter="gatekeeper" if i%50 == 0 else "ordinary",
                 win=True, observed=True, fraction=.5, damage=90, follower_damage=45,
                 seraph=10, seraph_level=i+21, seraph_kills=1, spins=3, persistent=1,
                 turnover=i%5 == 0, duration=i, lost=0, shield=False) for i in range(1, n+1)]


class LateTraining(unittest.TestCase):
    def test_endpoints_and_accounting(self):
        rows = metrics()
        log = study.Training(rows)
        self.assertEqual(len(list(log.observe(observations(len(rows))))), 120)
        first, end = log.windows()
        self.assertEqual((first["end"], first["changes"], first["intakes"]), (100, 1, 100))
        self.assertEqual((first["gate"], first["ordinary_samples"], first["seraph_gain"]), (100, 98, 100))
        self.assertEqual((end["start"], end["end"], end["changes"], end["wins"]), (101, 120, 0, 20))
        self.assertIsNone(end["gate_share"])
        self.assertEqual(end["recorded_to_hp"], .9)
        self.assertEqual(end["follower_to_hp"], .45)
        self.assertEqual(end["ordinary_median"], .5)
        tail = log.tail()
        self.assertEqual((tail["start"], tail["end"], tail["levels"]), (2, 120, 119))
        self.assertIn("119 more transfers", "\n".join(study.present(log.windows(), tail, table)))

    def test_unobserved_and_failed_battles(self):
        rows = metrics(3)
        rows[0]["observed"] = False
        rows[1]["win"] = False
        rows[2]["damage"] = 0
        log = study.Training(rows)
        list(log.observe(observations(3)))
        data, = log.windows()
        self.assertEqual(data["ordinary_samples"], 0)
        self.assertIsNone(data["ordinary_median"])
        self.assertIsNone(data["recorded_to_hp"])

    def test_partial_history_or_ambiguous_actor(self):
        log = study.Training(metrics(2))
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            list(log.observe(observations(1)))
        row = next(observations(1))
        row["fighters"] *= 2
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            study.measure(row, metrics(1)[0])
        row["fighters"] = []
        data = study.measure(row, dict(metrics(1)[0], seraph=None))
        self.assertIsNone(data["period"])
        self.assertEqual(data["leader_gain"], 0)
        row["steps"][0]["before"]["id"] = 3
        with self.assertRaisesRegex(ValueError, "Invalid transfer"):
            study.measure(row, dict(metrics(1)[0], seraph=None))
