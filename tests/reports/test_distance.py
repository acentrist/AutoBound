"""Verify reporting of closed milestones, later stops and record timing."""
import unittest
from types import SimpleNamespace
from xml.etree import ElementTree

from autobound.reports import campaign_report, distance, gate_plot, handoff
from autobound.workspace import OUTPUT


def fixture(n=1001):
    rows = [dict(wave=i, win=True, hp=7, lost=0, combat=8, duration=100, shield=False) for i in range(1, n+1)]
    run = dict(waves=n, elapsed=n*10+30, outcome="unresolved", error="abc.lua:21: Cancelled by operator\ntrace",
               continuous_clear=n>=1000, clean_clear=n>=1000, all_waves_won=n>=1000, audit=dict(failed=0))
    return SimpleNamespace(id="example/1", cfg=dict(policy="endurance", label=9, waves=1700), run=run,
                           rows=rows, times=[10*i for i in range(1, n+1)], partial_wave=n+1)


class Distance(unittest.TestCase):
    def test_long_chart_has_legible_ticks(self):
        gates = [dict(wave=i, fraction=.75, followers_to_hp=.71, wall=i, duration=i*8)
                 for i in range(100, 1750, 50)]
        chart = ElementTree.fromstring(gate_plot.svg(gates))
        labels = [el.text for el in chart.findall(".//{*}text") if el.text]
        self.assertIn("W1700", labels)
        self.assertLessEqual(len([x for x in labels if x.startswith("W") and x[1:].isdecimal()]), 26)
        self.assertLessEqual(len([x for x in labels if x.endswith("s") and x[:-1].isdecimal()]), 6)

    def test_operator_stop(self):
        x = distance.summary(fixture())
        self.assertEqual((x["first_1000"], x["mark_1000"], x["mark_final"], x["elapsed"]),
                         ("perfect", 10000, 10010, 10040))
        self.assertEqual((x["last_victory"], x["partial"], x["final"]), (1001, 1002, "operator stop"))
        lines = distance.present([x], campaign_report.table, campaign_report.elapsed)
        self.assertIn("10.00×", " ".join(lines))
        self.assertNotIn("abc.lua", " ".join(lines))

    def test_timeout_before_goal_and_unrecognized_error(self):
        p = fixture(999)
        p.run["error"] = "Battle timeout"
        x = distance.summary(p)
        self.assertEqual((x["first_1000"], x["partial"], x["final"]), ("unverified", 1000, "time limit"))
        self.assertIsNone(x["mark_1000"])
        p.run["error"] = "Unexpected callback\nCancelled by operator"
        self.assertEqual(distance.summary(p)["final"], "unresolved")

    def test_late_defeat_and_recovery(self):
        p = fixture(1005)
        p.rows[-1].update(win=False, hp=0, lost=7)
        p.partial_wave = None
        p.run.update(outcome="defeat")
        del p.run["error"]
        x = distance.summary(p)
        self.assertEqual((x["first_1000"], x["final"], x["last_victory"]), ("perfect", "defeat", 1004))
        p.rows[91].update(lost=1)
        with self.assertRaisesRegex(ValueError, "Perfect mark"):
            distance.summary(p)
        p.run.update(clean_clear=False)
        x = distance.summary(p)
        self.assertEqual((x["first_1000"], x["consecutive_wins"], x["consecutive_undamaged"]),
                         ("clear", 1004, 91))

    def test_bad_clock_or_audit(self):
        p = fixture()
        p.times[-1] += 100
        with self.assertRaisesRegex(ValueError, "timing"):
            distance.summary(p)
        p.run["audit"]["failed"] = 1
        with self.assertRaisesRegex(ValueError, "Invalid expedition"):
            distance.summary(p)

    def test_actual_1000_checkpoint(self):
        p = OUTPUT / "stage1-27477013/expeditions/expedition-27477013-69f2f1cd19b5"
        a = next(x for x in handoff.attempts(p) if x.id.endswith("/3"))
        x = distance.summary(a)
        self.assertEqual((x["last_victory"], x["consecutive_undamaged"], x["first_1000"]),
                         (1000, 1000, "perfect"))
        self.assertEqual(x["final"], "scheduled horizon")
        self.assertLessEqual(x["mark_1000"], x["elapsed"])
        self.assertAlmostEqual(x["elapsed"], 15604, delta=1)
