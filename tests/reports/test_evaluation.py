import unittest
from types import SimpleNamespace

from autobound.checks import expedition_preflight
from autobound.core.records import load
from autobound.reports import evaluation
from autobound.workspace import source_file


def test_run(index, n, broken=None, eligible=None, outcome="horizon"):
    plan = load(source_file("evaluation.json"))
    values = [dict(wave=w, win=w!=broken, lost=0, eligible=w==eligible, encounter="ordinary")
              for w in range(1,n+1)]
    return SimpleNamespace(cfg=evaluation.decode(plan["opening"])[index-1], id=f"case/{index}", rows=values,
                           run={"outcome":outcome,"first":{"W09":5,"hammer":4}})


class Opening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = load(source_file("evaluation.json"))
        cls.starts = evaluation.decode(cls.plan["opening"])

    def test_schedule(self):
        self.assertEqual(len(self.starts),20)
        self.assertEqual(len({x["label"] for x in self.starts}),10)
        for i in range(0,20,2):
            x,y = self.starts[i:i+2]
            self.assertEqual(x["label"],y["label"])
            self.assertEqual({x["policy"],y["policy"]},{"seek","hammer"})
            self.assertTrue(x["waves"]==y["waves"]==151)
        self.assertEqual(len(evaluation.decode(self.plan["comparison"])),3)

    def test_vanguard_has_its_own_fixed_collector(self):
        plan=load(source_file("vanguard.json"))
        draws=evaluation.decode(plan["opening"])
        self.assertEqual([x["label"] for x in draws],[x["label"] for x in self.starts[::2]])
        self.assertTrue(all(x["policy"]=="vanguard" and x["waves"]==151 for x in draws))
        self.assertFalse({x["label"] for x in evaluation.decode(plan["pilot"])} & {x["label"] for x in draws})
        meta=dict(plan["files"],build=plan["build"],study="expedition",battle_limit=108000,spec=plan["opening"])
        self.assertEqual(expedition_preflight.validate(meta,self.plan),10)
        for key in ("combined.lua","roster.lua","Roster/30_plan.lua","Expedition/20_policy.lua"):
            with self.subTest(name=key),self.assertRaisesRegex(ValueError,"differs"):
                expedition_preflight.validate({**meta,key:"changed"},self.plan)
        path=test_run(1,5,broken=5,outcome="unresolved")
        path.cfg=draws[0]
        planned=evaluation.verify_panel(plan,"opening",meta,[path])
        panel=evaluation.score([path],plan,planned)
        self.assertEqual((panel[0]["started"],panel[0]["not_started"]),(1,9))
        text=evaluation.present([dict(schedule="vanguard",archive="case",groups=panel)],lambda h,r:["table"])
        self.assertIn("## Frozen Vanguard evaluation",text)

    def test_new_labels_and_combined_manifest(self):
        plan = load(source_file("vanguardpivot.json"))
        draws = evaluation.decode(plan["opening"])
        self.assertEqual([r["label"] for r in draws], list(range(5201, 5211)))
        self.assertTrue(all(r["policy"]=="vanguardpivot" and r["waves"]==151 for r in draws))
        self.assertFalse({r["label"] for r in draws} & {r["label"] for r in self.starts})
        meta = dict(plan["files"], build=plan["build"], spec=plan["opening"],
                    study="expedition", battle_limit=108000)
        self.assertEqual(expedition_preflight.validate(meta, self.plan), 10)
        for key in ("combined.lua","Clock/10_receipts.lua","Pivot/25_priorities.lua","boot_guard"):
            with self.subTest(key), self.assertRaises(ValueError):
                expedition_preflight.validate({**meta,key:"wrong"}, self.plan)
        ex = test_run(1, 5, outcome="unresolved")
        ex.cfg = draws[0]
        planned = evaluation.verify_panel(plan, "opening", meta, [ex])
        groups = evaluation.score([ex], plan, planned)
        self.assertEqual((groups[0]["unresolved"],groups[0]["not_started"]), (1,9))
        text = evaluation.present([dict(schedule="validation",archive="case",groups=groups)],lambda h,r:["table"])
        self.assertIn("## Vanguard and Pivot on new draws", text)

    def test_preflight_before_launch(self):
        f = dict(self.plan["files"],build="27477013",study="expedition",battle_limit=108000,
                 spec=self.plan["opening"])
        self.assertEqual(expedition_preflight.validate(f,self.plan),20)
        for spec in ("missing:2:1","verify:3:91","hammer:1:1001","seek:2:0","keep:01:50"):
            with self.assertRaises(ValueError):
                expedition_preflight.validate(dict(f,spec=spec),self.plan)
        with self.assertRaisesRegex(ValueError,"differs"):
            expedition_preflight.validate({**f,"Expedition/journey.patch":"bad"},self.plan)
        with self.assertRaisesRegex(ValueError,"build"):
            expedition_preflight.validate(dict(f,build="changed"),self.plan)

    def test_eligibility_and_shield_denominators(self):
        paths = [test_run(1,151,eligible=94),test_run(2,151,broken=61,eligible=91),
                 test_run(3,81,outcome="unresolved"),test_run(4,5,broken=5,outcome="defeat")]
        a,b = evaluation.score(paths,self.plan,self.starts)
        self.assertEqual((a["perfect"],b["perfect"],b["survived"]),(1,0,1))
        self.assertEqual((a["perfect_eligible"],b["perfect_eligible"]),(1,0))
        self.assertEqual((a["started"],a["not_started"],a["defeats"]),(2,8,1))
        self.assertEqual(b["milestones"]["50"],2)
        self.assertEqual(b["milestones"]["100"],0)
        self.assertEqual(b["unresolved"],1)
        self.assertEqual(b["attempts"][0]["first_bad"],61)
        self.assertIsNone(b["attempts"][0]["first_hp_drop"])
        self.assertTrue(evaluation.present([dict(schedule="opening",archive="case",groups=[a,b])],
                                           lambda head,rows: [str(x) for x in rows]))

    def test_different_spec_and_files(self):
        files = dict(self.plan["files"],build=self.plan["build"],spec=self.plan["opening"],battle_limit=108000)
        p = test_run(1,1,outcome="unresolved")
        self.assertEqual(evaluation.verify_panel(self.plan,"opening",files,[p]),self.starts)
        with self.assertRaisesRegex(ValueError,"order"):
            evaluation.verify_panel(self.plan,"opening",files,[test_run(2,1)])
        with self.assertRaisesRegex(ValueError,"truncated"):
            evaluation.verify_panel(self.plan,"opening",files,[test_run(1,151)])
        bad = dict(files)
        bad["Expedition/20_policy.lua"]="changed"
        with self.assertRaisesRegex(ValueError,"source"):
            evaluation.verify_panel(self.plan,"opening",bad,[p])
        with self.assertRaisesRegex(ValueError,"schedule"):
            evaluation.verify_panel(self.plan,"comparison",files,[p])
