"""The supplied early battles can never enter the continuous sample."""
import copy
import os
import unittest
from pathlib import Path

from autobound.checks.expedition_preflight import validate
from autobound.core.records import digest, load
from autobound.policy import roster_index, roster_replay
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.studies import openingcase as oc


class Study(unittest.TestCase):
    def test_config_and_separation(self):
        meta=dict(study="openingcase",build="27477013",battle_limit=108000)
        meta["OpeningCase/supply.json"]=digest(oc.SOURCE)
        self.assertEqual(oc.config(meta),120)
        self.assertEqual(len(set(oc.design())),120)
        with self.assertRaisesRegex(ValueError,"Not a fixed-clock expedition"):
            validate(meta,{})
        with self.assertRaisesRegex(ValueError,"rescaling"):
            oc.config(dict(meta,clock="get:8"))

    def test_frozen_cases(self):
        c=load(oc.SOURCE)["cases"]
        self.assertEqual([x["wave"] for x in c["10"]["controls"]],[9,10])
        self.assertEqual([x["wave"] for x in c["20"]["controls"]],[19,20])
        self.assertEqual([len(c[i]["units"])for i in ("10","20")],[14,50])
        s=c["20"]["units"][28]
        self.assertEqual((s["symbol"],s["grade"],s["wave"]),("W","rare",11))
        for case in c.values():
            for w in case["waves"]:
                units={u["id"] for u in case["units"] if u["wave"]<=w["id"]}
                for x in case["steps"]:
                    if x["wave"]<=w["id"]:
                        self.assertIn(x["a"],units)
                        units.remove(x["d"])
                self.assertLessEqual(w["paid"],8)
                for q in case["controls"]:
                    if w["id"]==q["wave"]:
                        self.assertEqual({a["id"]for a in q["actors"]},units)

    def test_effects_compare_identical_labels_only(self):
        rows=[dict(arm=a,wave=w,label=l,won=a!="field",survivors=1,base_dropped=False,boss_left=50)
              for w,a,l in oc.design()]
        e=oc.effects(rows)
        self.assertEqual(e[1]["rescued"],12)
        self.assertEqual(e[0]["rescued"],0)
        with self.assertRaisesRegex(ValueError,"Incomplete case"):
            oc.effects(rows[:-1])

    def test_control_rejects_stat_change(self):
        c=load(oc.SOURCE)["cases"]["10"]["controls"][1]
        fight=dict(wave=10,arm="field",label=1,entered=True,pre=dict(slots=5,hp=c["hp"]),
                   held=c["held"],shield=c["shield"],equipment=c["equipment"],ticks=60,
                   field=c["actors"],fighters=copy.deepcopy(c["stats"]),combat=dict(foes=[dict(c["first"],boss=True)]),
                   event=dict(waveId=10,duration=.95,victory=True))
        fight["fighters"][0]["maxhp"]+=1
        with self.assertRaisesRegex(ValueError,"maxhp"):
            oc.record(fight,c)


DLL=Path(os.getenv("AUTOBOUND_LUA",LIBRARY))


@unittest.skipUnless(DLL.is_file(),"Requires the matching local LuaJIT library")
class BranchBudget(unittest.TestCase):
    def test_levels_use_only_observed_donors(self):
        vm=self.enterContext(Lua(DLL))
        vm.prepare()
        roster_replay.attach(vm,roster_index.load_book())
        vm.execute("""
        function budget(c)
           local T,C=Expedition.transfer,Expedition.choices
           local order={"majesty","earthquake","brace","lifesteal","bash","poison","shadow_clone","relentless","volley"}
           local function branch(case,horizon,arm)
              local live={}
              local function eat(i,j)
                 local a,d=assert(live[i]),assert(live[j])
                 local op,slot=C.imprint(a,T.signature(d),order,T.capacity(a))
                 live[i]=T.apply(a,d,op,slot)
                 live[j]=nil
              end
              for w=1,horizon do
                 for _,u in ipairs(case.units)do
                    if u.wave==w then
                       u.level=1;u.rank=1;u.imprints={};u.traits={u.trait};live[u.id]=u
                    end
                 end
                 for _,x in ipairs(case.steps)do
                    if x.wave==w then
                       if horizon>=19 and w>=11 and arm~="field"then
                          if x.d~=29 then eat(29,x.d) end
                       else eat(x.a,x.d);assert(live[x.a].level==x.level)end
                    end
                 end
                 local used=0
                 for _,u in pairs(live)do used=used+T.cost(u)end
                 assert(used<=8)
              end
              if arm=="promote"then
                 if horizon==9 then eat(6,12)end
                 eat(6,7)
              elseif arm=="retire"then eat(29,1)end
              return live
           end
           for _,w in ipairs({9,10})do
              assert(branch(c.cases["10"],w,"promote")[6].level==14)
              assert(branch(c.cases["10"],w,"field")[6].level==(w==9 and 10 or 12))
           end
           for _,w in ipairs({19,20})do
              local team=branch(c.cases["20"],w,"partner")
              assert(team[1].level==40 and team[29].level==(w==19 and 25 or 31))
              assert(branch(c.cases["20"],w,"retire")[29].level==(w==19 and 41 or 48))
              assert(branch(c.cases["20"],w,"field")[1].level==(w==19 and 76 or 86))
           end
        end""")
        vm.call("budget",load(oc.SOURCE))
