"""Ensure timing estimates use only the declared earlier waves."""
import math
import unittest
from copy import deepcopy
from types import SimpleNamespace

from autobound.core.records import load
from autobound.reports import gate_forecast as gf
from autobound.strategy.balance import ramp_area, ramp_time


class Outlook(unittest.TestCase):
    def setUp(self):
        self.plan=load(gf.PLAN)
        self.window=deepcopy(self.plan["gates"])
        self.earlier=[dict(wave=w,duration=220+.3*(w-500)) for w in range(500,750,50)]
        self.base=[dict(x,win=True,entry=4) for x in self.earlier+self.window]

    def test_registered_forecasts_and_clock(self):
        cases=gf.analyze(self.base)
        projected=[x for x in cases if x["kind"]=="forecast"]
        self.assertEqual([(x["wave"],x["anchor"],x["observed"]) for x in projected],
                         [(950,900,None),(1000,900,None)])
        self.assertAlmostEqual(projected[0]["renewed"],357.06,places=2)
        self.assertAlmostEqual(projected[1]["renewed"],372.10,places=2)
        self.assertEqual(next(x["wave"] for x in cases if x["over_cap"]),1150)
        self.assertGreater(cases[-1]["tick_budget"],108000)
        for t in (0,60,140,390,415.649,480,1930):
            self.assertAlmostEqual(t,ramp_time(ramp_area(t,*self.plan["clock"]),*self.plan["clock"]))

    def test_w950_does_not_leak_into_w1000(self):
        a=gf.analyze(self.base)
        b=gf.analyze(self.base+[dict(wave=950,duration=830,win=True),dict(wave=1000,duration=2,win=False)])
        self.assertEqual([r["renewed"] for r in a],[r["renewed"] for r in b])
        self.assertGreater(next(x["error"] for x in b if x["wave"]==950),400)
        self.assertIsNone(next(x["observed"] for x in b if x["wave"]==1000))
        self.assertIn("## How long can followers keep pace?",
                      gf.present(dict(attempt="trial/3",rows=b),lambda a,b:["table"]))

    def test_require_consecutive_data_and_right_attempt(self):
        with self.assertRaisesRegex(ValueError,"window"):
            gf.predict(self.window[1:],1000,self.plan)
        with self.assertRaisesRegex(ValueError,"consecutive"):
            gf.predict(self.window,900,self.plan)
        path=SimpleNamespace(id="panel/2",cfg=dict(policy="hammer",label=947),gate_log=self.base)
        self.assertIsNone(gf.for_panel([path]))
        path.id="panel/3"
        self.assertEqual(gf.for_panel([path])["attempt"],"panel/3")
        self.base[-1]["follower_attack"]=0
        with self.assertRaisesRegex(ValueError,"reference"):
            gf.for_panel([path])

    def test_scaling_is_integrated_before_clipping(self):
        clock=self.plan["clock"]
        rate=(self.plan["hp"]/self.plan["attack"])**50
        result=gf.predict(self.window,950,self.plan)
        nxt=gf.predict(self.window,1000,self.plan)
        self.assertAlmostEqual(ramp_area(nxt["renewed"],*clock)/ramp_area(result["renewed"],*clock),rate)
        self.assertAlmostEqual(nxt["renewed"]-result["renewed"],math.log(rate)/math.log1p(.06),places=3)
        self.assertGreater(nxt["held"],nxt["renewed"])
