import copy
import unittest
from types import SimpleNamespace
from xml.etree import ElementTree

from autobound.reports import campaign_report as report
from autobound.reports import gate_plot, handoff
from autobound.strategy import hammer_odds
from autobound.workspace import PROJECT


def eligible_pair():
    h = dict(id=71, owner="W09", level=737, traits=[], imprints=[dict(id="majesty", level=5)])
    a = dict(id=201, owner="A09", level=3000, traits=[],
             imprints=[dict(id="majesty", level=4), dict(id="overlord", level=2)])
    return h, a


def paired_row(arm):
    hero, a = eligible_pair()
    roster = [hero, a]
    d = dict(before=dict(slots=2), arm=arm, victim=71, receiver=201, roster=roster, equipment=[],
             held=["26"], step=0, calls=4200, grid="AAJAJAAAA")
    step = dict(reason="handoff", kind="intake", victim=hero, before=a)
    promoted = copy.deepcopy(a)
    promoted["imprints"][0]["level"] = 5
    return dict(wave=99, field=roster if arm == "keep" else [promoted], transition=d,
                steps=[] if arm=="keep" else [step], equipment=[], held=["26"], timing=dict(combat=2.2),
                calls=dict(open=3900, shop=3902, spins=4100, ready=4202))


class Transition(unittest.TestCase):
    def test_fraction_rounded_near_full(self):
        self.assertEqual(gate_plot.share(.9999907337), "99.999%")
        self.assertNotIn("100",report.pct(.999999991))
        self.assertEqual(report.pct(1), "100.0%")

    def test_chart_uses_first_joint_majority(self):
        rows = [dict(wave=100+50*i,fraction=share,followers_to_hp=share-.1,wall=i+2,duration=50*(i+1))
                for i,share in enumerate((.2,.55,.65,.85))]
        svg = gate_plot.svg(rows)
        self.assertEqual(ElementTree.fromstring(svg).get("viewBox"),"0 0 1120 808")
        self.assertIn("50% at W200",svg)
        self.assertIn("75.00%",svg)
        self.assertNotIn("script",svg)
        with self.assertRaisesRegex(ValueError,"increase"):
            gate_plot.svg(list(reversed(rows)))

    def test_fallen_actor_who_stands_at_settlement(self):
        h,a = eligible_pair()
        roster = [h,a,dict(id=202,owner="A03"),dict(id=301,follower=True)]
        fighters = [dict(id=u["id"],result={"_battleDeaths":n,"alive":i==0})
                    for i,(u,n) in enumerate(zip(roster,[1,0,1,1]))]
        row = dict(field=roster,fighters=fighters,event=dict(allyDeaths=3))
        self.assertEqual(handoff.survival(row),
                         dict(hero_deaths=1,seraph_deaths=0,other_paid_deaths=1,follower_deaths=1,
                              hero_standing=1,seraph_standing=0,death_difference=0))
        row["event"]["allyDeaths"] += 1
        self.assertEqual(handoff.survival(row)["death_difference"],1)

    def test_gate_uses_two_denominators_and_dates(self):
        foe = dict(boss=True, kind="shaman", hp=100, dmg=5, first=4, exposed=0)
        row = dict(wave=200, event=dict(victory=True,duration=75),ticks=5000,timing=dict(combat=1),
                   hosts=["a","b"],field=[dict(id=4,follower=True),dict(id=5,follower=True)],
                   fighters=[dict(id=4,dmg=30),dict(id=5,dmg=45)],final=dict(hp=7),
                   combat=dict(foes=[foe],damage={"follower":{"clipped":40},"paid":{"clipped":20},
                               "unknown":{"clipped":5}},checks=4,miss=3,casts=1,taken={}))
        rec = handoff.gate_record(row,{4:176,5:199})
        self.assertEqual((rec["stale"],rec["fresh"],rec["joined"],rec["follower_attack"]),(24,1,"176 199",75))
        self.assertAlmostEqual(rec["fraction"],40/65)
        self.assertEqual(rec["logged_to_hp"],.65)
        self.assertEqual(rec["followers_to_hp"],.4)
        self.assertIsNone(rec["after_lock_gap"])
        foe["lock"] = 105
        self.assertEqual(handoff.gate_record(row,{4:150,5:198})["after_lock_gap"],0)
        with self.assertRaisesRegex(ValueError,"predate"):
            handoff.gate_record(row,{4:200,5:199})
        row["combat"]["foes"].append(foe)
        self.assertIsNone(handoff.gate_record(row,{}))

    def test_rare_card_search(self):
        self.assertEqual(hammer_odds.opportunities(3, 2), (4, 3))
        self.assertEqual(hammer_odds.opportunities(2, 2), (3, 0))
        self.assertEqual(hammer_odds.opportunities(3, 0), (3, 3))
        self.assertEqual(hammer_odds.opportunities(99, 0), (5, 10))
        self.assertEqual(hammer_odds.reach(0.5, 2), 0.75)
        result = hammer_odds.redraw_comparison(.05, .1)
        s = result["break_even"]
        p = hammer_odds.reach(.05,2)
        self.assertAlmostEqual(p+(1-p)*s*.1, result["wait"]*s)
        self.assertGreater(result["wait"], result["now"])

    def test_no_downgrade(self):
        hero, a = eligible_pair()
        self.assertTrue(handoff.eligible([hero, a]))
        a["imprints"][0]["level"] = 3
        self.assertFalse(handoff.eligible([hero, a]))
        a["imprints"] = [dict(id="majesty", level=5)]
        self.assertFalse(handoff.eligible([hero, a]))

    def test_preview_does_not_transfer_five_imprints(self):
        h,a = eligible_pair()
        h["grade"] = a["grade"] = "prism"
        grades = {"majesty":"prism"}
        h["traits"] = [{"id":"12","value":"+2"}, {"id":"32"}]
        p = handoff.transfer_preview([h,a], grades)
        self.assertEqual((p["majesty"],p["updated"],p["freed"]), (4,5,2))
        self.assertEqual(p["gain"], 1+737//3+5+4+2)
        self.assertAlmostEqual(p["attack"], p["gain"]/(3000+228))
        a["imprints"][0]["level"] = 5
        h["traits"].append({"id":"14"})
        capped = handoff.transfer_preview([h,a], grades)
        self.assertEqual(capped["gain"]-p["gain"], 8)
        self.assertEqual((capped["updated"],capped["freed"]), (5,0))
        self.assertIsNone(handoff.transfer_preview([h], grades))
        self.assertEqual(len(a["imprints"]), 2)

    def test_current_decision_does_not_enter_the_key(self):
        keep, take = paired_row("keep"), paired_row("absorb")
        handoff.verify_fork(keep, "keep")
        handoff.verify_fork(take, "absorb")
        self.assertEqual(handoff.fingerprint(keep, True), handoff.fingerprint(take, True))
        self.assertNotEqual(handoff.fingerprint(keep), handoff.fingerprint(take))
        take["calls"]["ready"] += 5
        self.assertEqual(handoff.fingerprint(keep, True), handoff.fingerprint(take, True))
        take["transition"]["roster"][1]["traits"].append(dict(id="14"))
        self.assertNotEqual(handoff.fingerprint(keep, True), handoff.fingerprint(take, True))
        with self.assertRaisesRegex(ValueError, "displacement"):
            handoff.verify_fork(take, "absorb")

    def test_unknown_transfer(self):
        bad = paired_row("absorb")
        bad["steps"][0]["reason"] = "capacity"
        with self.assertRaisesRegex(ValueError, "receipt"):
            handoff.verify_fork(bad, "absorb")
        bad = paired_row("absorb")
        bad["field"][0]["imprints"][0]["level"] = 4
        with self.assertRaisesRegex(ValueError, "Majesty"):
            handoff.verify_fork(bad, "absorb")

    def test_repeat_required(self):
        keep = SimpleNamespace(id="keep", arm="keep", cfg={"label": 1}, root="same",
                               program="1", fork=4, trace=["same","a","b","c"], breakpoint="foo", rows=[{}, {}, {}])
        absorb = copy.deepcopy(keep)
        absorb.arm="absorb"
        absorb.id="take"
        absorb.trace[2]="trait"
        result = handoff.contrast(keep, absorb)
        self.assertEqual((result["matched"], result["first_difference"]), (False, 2))
        absorb.trace=keep.trace
        absorb.breakpoint="bar"
        self.assertEqual(handoff.contrast(keep, absorb)["status"], "decision_mismatch")
        absorb.fork=None
        self.assertEqual(handoff.contrast(keep, absorb)["status"], "not_eligible")

    def test_aggregate_identity(self):
        root = PROJECT / "output/stage1-27477013/expeditions"
        paths = list(handoff.attempts(root / "expedition-27477013-8c2c2d07efa2"))
        a, b = [x.summary() for x in paths]
        self.assertEqual((a["totals"]["end"],b["totals"]["end"]), (192,25))
        self.assertEqual(a["totals"]["first_hit"], 18)
        self.assertEqual(a["totals"]["win"], sum(x["win"] for x in a["blocks"]))
        self.assertFalse(any(x["continuous"] for x in (a,b)))
        cohort = report.aggregate(paths)[0]
        self.assertEqual((cohort["starts"],cohort["defeats"],cohort["last"]), (2,2,192))
        milestones = {x["wave"]:x for x in cohort["milestones"]}
        self.assertEqual(milestones[150]["starts"], 2)
        self.assertEqual(milestones[150]["perfect"], 0)
        self.assertNotIn(500, milestones)

    def test_shield_and_recovery_are_not_perfect(self):
        def path(loss, hit):
            waves=[dict(lost=int(i==hit),win=i!=loss) for i in range(1,11)]
            return SimpleNamespace(cfg=dict(waves=10),rows=waves,run=dict(outcome="horizon"))
        checks = [path(3,None),path(4,4),path(None,None),path(9,None)]
        checks[-1].rows.pop()
        checks[-1].run["outcome"]="unresolved"
        result = report.stages(checks)[0]
        self.assertEqual(result,dict(wave=10,starts=4,reached=3,won=3,undamaged=2,
                                     perfect=1,unresolved_before=1))


if __name__ == "__main__":
    unittest.main()
