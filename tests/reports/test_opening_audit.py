import unittest

from autobound.reports import opening_audit as a
from autobound.workspace import PROJECT


class EarlyWaves(unittest.TestCase):
    def test_geometry_is_not_a_win_or_a_predicted_draw(self):
        self.assertTrue(a.geometry("WWADMAHSW"))
        self.assertFalse(a.geometry("WADWADWAD"))
        self.assertFalse(a.geometry("DAMHSMHSW"))
        self.assertFalse(a.geometry("WWWWWWWWW"))

    def test_eligibility_is_not_equipment_ownership(self):
        self.assertFalse(a.covers("38",dict(symbol="W",traits=[{"id":"26"}])))
        self.assertTrue(a.covers("32",dict(symbol="W",traits=[{"id":"26"}])))
        self.assertTrue(a.covers("38",dict(symbol="A",traits=[])))
        self.assertFalse(a.covers("32",dict(follower=True)))

    def test_seal_requires_a_matching_trace(self):
        q = dict(bloodline=True,sealBefore=dict(symbol="S"),forced=[[1,"S"],[3,"S"],[9,"S"],[7,"J"]])
        self.assertTrue(a.fixed(q))
        self.assertFalse(a.fixed(dict(q,bloodline=False)))
        self.assertFalse(a.fixed(dict(q,forced=[[1,"J"], [4,"J"], [7,"J"]])))
        self.assertFalse(a.fixed(dict(q,sealBefore={})))
        self.assertFalse(a.fixed({}))

    def test_earlier_alarm_must_be_a_winning_wave(self):
        def row(n,win,warn,hit):
            return dict(wave=n,victory=win,warn=warn,hit=hit,**dict.fromkeys(a.COLUMNS,0))
        loss = row(2,False,True,True)
        s=a.summarize([row(1,True,False,False),loss],25)
        self.assertEqual(s["first_problem"],2)
        self.assertIsNone(s["prior_warning"])
        s=a.summarize([row(1,True,True,False),loss],25)
        self.assertEqual(s["prior_warning"],1)
        self.assertFalse(a.summarize([],25)["perfect"])
        self.assertFalse(a.summarize([row(1,True,False,True)],1)["perfect"])

    def test_archived_openings(self):
        p=next(PROJECT.glob("output/stage1-*/expeditions/expedition-*-a8c08ddf23ed"))
        starts,waves=a.collect(p)
        self.assertEqual(len(starts),8)
        self.assertEqual(len(waves),147)
        self.assertEqual(sum(r["perfect"] for r in starts),1)
        self.assertEqual(next(r for r in starts if r["label"]==563)["first_problem"],25)
        self.assertEqual(sum(r["spins"] for r in starts),sum(x["spins"]for x in waves))
        self.assertTrue(all(r["seal_first"] <= r["seal_open"] for r in starts))
