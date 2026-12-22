"""Keep the supplied handoff separate from earned campaigns."""
import copy
import os
import unittest
from pathlib import Path

from autobound.checks.expedition_preflight import validate
from autobound.core.records import digest, load
from autobound.policy import roster_replay
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.studies import relaycase as rc


class Relay(unittest.TestCase):
    def setUp(self):
        self.c=load(rc.SOURCE)
        self.p=rc.verify_supply(self.c)

    def test_protocol(self):
        meta=dict(study="relaycase",build="27477013",battle_limit=108000)
        meta["Succession/supply.json"]=digest(rc.SOURCE)
        self.assertEqual(rc.config(meta),7)
        with self.assertRaisesRegex(ValueError,"Rescaled"):
            rc.config(dict(meta,clock="native:3"))
        with self.assertRaisesRegex(ValueError,"Not a fixed-clock"):
            validate(meta,{})
        self.c["cases"][1]["arm"]="keep"
        with self.assertRaisesRegex(ValueError,"order"):
            rc.verify_supply(self.c)

    def test_donor_cannot_be_reused(self):
        row=next(x for x in self.c["waves"] if x["transfers"])
        row["transfers"].append(row["transfers"][0])
        with self.assertRaisesRegex(ValueError,"identities"):
            rc.verify_supply(self.c)

    def test_receiver_must_have_arrived(self):
        row=next(x for x in self.c["waves"] if x["transfers"])
        row["transfers"][0][0]=201
        with self.assertRaisesRegex(ValueError,"identities"):
            rc.verify_supply(self.c)

    def test_check_baseline(self):
        c=self.c
        baseline=copy.deepcopy(c["stats"])
        rc.check_stats(baseline,c["before"]["actors"],c,False)
        for k in ("maxhp","dmg","atkPeriod","x","absorbLV"):
            with self.subTest(field=k),self.assertRaisesRegex(ValueError,k):
                u=copy.deepcopy(baseline)
                u[1][k]+=1
                rc.check_stats(u,c["before"]["actors"],c,False)

    def test_fork(self):
        c=self.c["before"]
        state=dict(hp=c["hp"],coins=c["coins"],jungsu=c["essence"],finished=113,slots=8)
        actors=c["actors"]
        before=dict(seed=1171,actors=actors,gear=c["gear"],held=c["held"],grants=1717,
                    intakes=1709,state=state,receiver=201,victim=71)
        op=dict(seed=1172,steps={})
        trial=dict(before=before,arm="keep",after=actors,intervention=op)
        self.assertEqual(rc.intervention(trial,self.c,self.p),actors)
        old,hero=rc.handoff.fighter(actors,"A09"),rc.handoff.fighter(actors,"W09")
        new=dict(old,level=4182)
        step=dict(kind="intake",before=old,victim=hero,after=new,tag="majesty",action="max",preview=263,bonus=8)
        op["steps"]=[step]
        with self.assertRaisesRegex(ValueError,"Unexpected intervention"):
            rc.intervention(trial,self.c,self.p)
        trial.update(arm="absorb",after=[new if u==old else u for u in actors if u!=hero])
        self.assertEqual(len(rc.intervention(trial,self.c,self.p)),7)
        step["preview"]=262
        with self.assertRaisesRegex(ValueError,"intake"):
            rc.intervention(trial,self.c,self.p)

    def test_repeat_must_match_content(self):
        first=[dict(wave=114,gameplay="A"),dict(wave=115,gameplay="B")]
        self.assertIsNone(rc.mismatch(first,first,["gameplay"]))
        self.assertEqual(rc.mismatch(first,first[:-1],["gameplay"]),115)
        self.assertEqual(rc.mismatch(first,[dict(wave=114,gameplay="Z")],["gameplay"]),114)


DLL=Path(os.getenv("AUTOBOUND_LUA",LIBRARY))


@unittest.skipUnless(DLL.is_file(),"Requires the matching local LuaJIT library")
class Intake(unittest.TestCase):
    def test_independent_reconstruction(self):
        vm=self.enterContext(Lua(DLL))
        vm.prepare()
        roster_replay.attach(vm,rc.load_book())
        vm.execute("""
        function restore(c)
           local T,B=Expedition.transfer,Expedition.book
           local units,serial={},0
           for w,row in ipairs(c.waves)do
              for _,g in ipairs(row.grants)do
                 serial=serial+1
                 units[serial]={id=serial,symbol=g[1],grade=g[2],level=g[3],rank=1,
                                imprints={},traits={{id=g[4],value=g[5]}}}
              end
              for _,x in ipairs(row.transfers)do
                 local u=T.apply(units[x[1]],units[x[2]],x[4],x[5])
                 assert(u.level==x[3],"Donor "..x[2].." level mismatch")
                 units[x[1]]=u;units[x[2]]=nil
                 for _,p in ipairs(c.promotions)do
                    if p.id==x[1] and p.rank>u.rank and u.level>=B.ranks[u.grade][tostring(p.rank)] then
                       u.rank=p.rank;u.traits[#u.traits+1]=p.trait
                    end
                 end
              end
              local paid=0
              for _,u in pairs(units)do paid=paid+T.cost(u)end
              assert(paid<=8,"Capacity W"..w)
           end
           for _,a in ipairs(c.before.actors)do
              local u=assert(units[a.id])
              assert(u.level==a.level and u.rank==a.rank and #u.traits==#a.traits and #a.imprints==#u.imprints)
              for i,x in ipairs(a.imprints)do assert(u.imprints[i].id==x.id and u.imprints[i].level==x.level)end
           end
           local next,receipt=T.apply(units[201],units[71])
           assert(next.level==4182 and receipt.preview==263 and receipt.conversion==8)
        end""")
        vm.call("restore",load(rc.SOURCE))
