"""Regression tests for the W165 material deadlock and the isolated overlay."""

import os
import unittest
from pathlib import Path

from autobound.checks import expedition_preflight
from autobound.core.records import digest, load
from autobound.policy import policy_replay
from autobound.workspace import source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", policy_replay.LIBRARY))


class Deployment(unittest.TestCase):
    def test_schedule_keeps_the_hammer_labels(self):
        from autobound.reports import evaluation
        plan = load(source_file("pivot.json"))
        original = load(source_file("evaluation.json"))
        template = evaluation.decode(original["opening"])[::2]
        self.assertEqual(evaluation.decode(plan["opening"]), [dict(x,policy="pivot") for x in template])
        self.assertEqual(plan["pilot"],"pivot:1193:165,pivot:947:165")
        files = dict(plan["files"], spec=plan["opening"], study="expedition", build=plan["build"],
                     battle_limit=plan["battle_limit"])
        self.assertEqual(expedition_preflight.validate(files,original), 10)
        for key in ("boot_guard","combined.lua","Pivot/10_route.lua","Expedition/20_policy.lua"):
            with self.subTest(field=key),self.assertRaises(ValueError):
                expedition_preflight.validate({**files,key:"other"},original)

    def test_isolated_overlay(self):
        study = load(source_file("evaluation.json"))
        files = {"study": "expedition", "spec": "pivot:1193:165"}
        for k in ("Pivot/10_route.lua", "Pivot/20_adapter.lua"):
            files[k] = digest(source_file(k))
        self.assertEqual(expedition_preflight.validate(files, study), 1)
        for override in (
            {"spec": "pivot:1193:165,hammer:947:10"},
            {"spec": "hammer:947:165"},
            {"Pivot/10_route.lua": "invalid"},
            {"clock": "get:8"},
        ):
            with self.assertRaises(ValueError):
                expedition_preflight.validate({**files, **override}, study)


@unittest.skipUnless(DLL.is_file(), "Use Slotbound's lua51.dll")
class Routing(unittest.TestCase):
    def setUp(self):
        self.vm = self.enterContext(policy_replay.Lua(DLL))
        self.vm.prepare()
        self.vm.execute("""
        P=Expedition.policy
        function make(id,s,g,n,sig)
           return {id=id,symbol=s,grade=g,level=n,signature=sig,rank=n==1 and 1 or 3,traits={},imprints={}}
        end
        h=make(1,"W","prism",682,"majesty");h.owner="W09"
        h.imprints={{id="brace",level=5},{id="bash",level=5},{id="volley",level=5},
                    {id="poison",level=3},{id="transfer",level=4}}
        b=make(2,"A","prism",151,"timeless");b.owner="A09"
        b.imprints={{id="transfer",level=4},{id="volley",level=5},{id="timeless",level=1},
                    {id="majesty",level=5},{id="relentless",level=2}}
        v={limit=8,used=9,units={h,b},harvest=true,guard=true,bastion=true,knight=true,gold=500,price=100}
        for i=3,7 do
           local a=make(i,"A","advanced",17,"blind")
           a.imprints={{id="blind",level=3},{id="bash",level=2}}
           v.units[i]=a
        end
        w=make(8,"W","normal",1,"brace")
        d=make(9,"W","legendary",1,"earthquake")
        v.units[8],v.units[9]=w,d
        """)

    def test_original_condition_and_repair(self):
        self.vm.execute("""
        local t=P.roster(v)
        assert(t.task=="earthquake" and t.saved.W==w)
        assert(P.absorb(v,t,d.id,false).receiver==b.id)
        """)
        self.vm.pivot()
        self.vm.execute("""
        local t=P.roster(v)
        assert(t.task=="first_recruit" and not t.saved.W and t.free==1)
        local act=P.absorb(v,t,d.id,false)
        assert(act.victim==9 and act.receiver==3)
        local op,pos=Expedition.choices.imprint(v.units[3],d.signature,act.imprints,2)
        assert(op=="replace" and pos==2)
        v.units[3].imprints[2]={id="earthquake",level=1}
        assert(P.absorb(v,P.roster(v),d.id,false).receiver==4)
        assert(P.count(h,"earthquake")==0 and P.count(b,"earthquake")==0)
        b.imprints[3]={id="overlord",level=1}
        assert(P.roster(v).task=="earthquake")
        for i=4,7 do v.units[i].imprints[2]={id="earthquake",level=1} end
        assert(P.absorb(v,P.roster(v),d.id,false).receiver==1)
        """)

    def test_endurance_lifts_the_three_follower_limit(self):
        self.vm.pivot()
        self.vm.vanguard()
        self.vm.priorities()
        self.vm.endurance()
        self.vm.execute("""
        local V=Expedition.vanguard
        v.context=V.context(70,{})
        for i=3,7 do v.units[i].owner="A03" end
        b.imprints[3]={id="overlord",level=2}
        v.units[10]=make(10,"D","normal",1,"relentless")
        local t=V.roster(v)
        assert(t.task=="earthquake" and t.target=="W")
        for i=3,4 do v.units[i].imprints[2]={id="earthquake",level=1} end
        t=V.roster(v)
        assert(t.task=="recruits" and t.saved.D.id==10 and not t.saved.W and t.free==0)
        assert(t.target=="D" and V.spin(v,t).donor==10)
        b.imprints[3].level=3
        t=V.roster(v)
        assert(t.task=="earthquake" and t.saved.W and t.target=="W")
        """)

    def test_reserve_budget_and_majestic_backup(self):
        self.vm.pivot()
        self.vm.execute("""
        local x=make(10,"D","normal",1,"relentless")
        v.units[10]=x;v.used=10
        local t=P.roster(v)
        assert(t.free==0 and t.saved.D==x and t.keep[10]=="seal")
        assert(P.spin(v,t).donor==x.id and P.spin(v,t).target=="D")
        x.traits={{id="32"}}
        assert(not P.roster(v).saved.D)
        x.traits={{id="14"},{id="32"}}
        t=P.roster(v)
        assert(t.free==1 and t.saved.D==x)
        local prism=make(11,"W","prism",1,"majesty")
        v.units[11]=prism
        local a=P.absorb(v,P.roster(v),11,false)
        assert(a.receiver==1)
        b.imprints[4].level=4
        assert(P.absorb(v,P.roster(v),11,false).receiver==2)
        """)

    def test_never_consume_followers_or_change_opening(self):
        self.vm.pivot()
        self.vm.execute("""
        v.units[10]={id=10,follower=true}
        h.level=30
        local t=P.roster(v)
        assert(t.task=="foundation" and P.absorb(v,t,10,false)==nil)
        assert(P.absorb(v,t,9,false).receiver==1)
        """)

    def test_post_150_priority_keeps_control_and_respects_automatic_intakes(self):
        self.vm.pivot()
        self.vm.vanguard()
        self.vm.priorities()
        self.vm.execute("""
        local V,C=Expedition.vanguard,Expedition.choices
        for i=3,7 do v.units[i].owner="A03" end
        h.level=490
        h.imprints={{id="majesty",level=5},{id="lifesteal",level=5},{id="volley",level=5},
                    {id="poison",level=3},{id="earthquake",level=1}}
        local function offer(wave,tag)
           v.context=V.context(wave,{},false,{})
           local t=V.roster(v)
           local act=V.absorb(v,t,w.id,false)
           assert(act.receiver==h.id and act.victim==w.id and t.late)
           return C.imprint(h,tag,act.imprints,5)
        end
        assert(offer(150,"brace")=="convert")
        local kind,slot=offer(151,"brace")
        assert(kind=="replace" and slot==4)
        assert(offer(151,"poison")==nil)
        h.imprints[4]={id="brace",level=1}
        assert(offer(1000,"poison")=="convert")
        assert(offer(150,"poison")=="replace")
        v.context=V.context(151,{},false,{})
        local a=V.absorb(v,V.roster(v),d.id,false)
        assert(a.receiver==3 and a.imprints[1]=="earthquake" and a.imprints[2]=="blind")
        h.imprints[4]=h.imprints[5];h.imprints[5]=nil
        assert(offer(151,"poison")==nil)
        """)

    def test_vanguard_handoff_routes_the_first_stun_to_an_archer(self):
        self.vm.pivot()
        self.vm.vanguard()
        self.vm.execute("""
        local V=Expedition.vanguard
        v.context=V.context(90,{},false,{})
        for i=3,7 do v.units[i].owner="A03" end
        local t=V.roster(v)
        assert(t.late and t.hero==h and t.seraph==b)
        assert(V.spin(v,t).task=="first_recruit" and V.spin(v,t).target=="D")
        local a=V.absorb(v,t,d.id,false)
        assert(a.victim==d.id and a.receiver==3)
        b.imprints[3]={id="overlord",level=1}
        assert(V.roster(v).task=="earthquake")
        """)
