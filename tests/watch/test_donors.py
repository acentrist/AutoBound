"""Exercise the live individual-transfer planner without loading a player save."""
import unittest
from pathlib import Path

from autobound.core.luajit import LuaState
from autobound.watch import assemble
from tests.watch.test_scene import DLL


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Donors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble.compose()[0].removesuffix("return true\n") + "_G.W=Watch;E=Expedition"

    def setUp(self):
        self.vm = self.enterContext(LuaState(DLL))
        self.vm.execute(Path(__file__).with_name("scene.lua").read_text(encoding="utf8"))
        self.vm.execute(self.program)
        self.vm.execute("""
        local b={rosterUnits={},rosterSymbols={},mode="spin",absorbMode=true}
        W.wave=21;W.limit=8;W.hp=7;W.b=b;phase="spin";battlefield=b
        function W.output()end
        ui={_equippedCoreRects={{inst={id="15"}}},_itemPurchased={{id="07",level=3}},virtual={W=1280,H=720}}
        slot={grid={{"W","W","W"},{"W","W","W"},{"W","W","W"}},spin={},result={checked=true}}
        spinCost=150;coins=255;spinsLeft=5;freeSpinCredits=0;spinsInWave=1
        Controller.bridge.targets=function()
           local rows={}
           for i,u in ipairs(b.rosterUnits)do rows[i]={group="unit",id=u}end
           return rows
        end
        function add(sym,grade,level,owner,trait,value)
           local u={sym=sym,grade=grade,rank=owner and 3 or 1,owner=owner,absorbLV=level or 1,
                    randomOptions=trait and {{id=trait,variant={value=value}}}or {}}
           table.insert(b.rosterUnits,u);table.insert(b.rosterSymbols,sym)
           return u
        end
        function jackpot()
           add("A","prism",104,"A09")
           add("M","normal",1,nil,"32")
           for i=1,5 do add("W","advanced")end
           for i=1,14 do add("W","normal")end
           add("W","prism",1,nil,"05","+24%")
           add("W","prism",1,nil,"06","+15%")
        end
        """)

    def test_w21_jackpot_retains_combat_winner_and_trims_to_capacity(self):
        self.vm.execute("""
        jackpot()
        local v,t,raw=W.view()
        assert(#v.units==23 and v.used==24 and t.hero.id==23 and t.seraph.id==1)
        -- The original policy nominated its own combat winner as donor.
        v.context=t.context
        local V,T=E.vanguard,E.transfer
        local old=V.roster(v)
        local bad=V.absorb(v,old,nil,false)
        assert(bad.victim==23 and not pcall(W.checkDonor,old,bad))
        assert(t.protected[23]and not t.protected[22]and not t.keep[22])
        assert(W.train({spins=1,plan={bet=1}},false))
        assert(W.pending.name=="absorb_drag"and W.pending.info.victim==22 and W.pending.info.receiver==23)
        -- Project promotions with no new random traits. Each transfer has
        -- to free real space and neither host can become a donor.
        while v.used>v.limit do
           local a=assert(W.rankIntake(v,t,raw,false))
           W.checkDonor(t,a)
           assert(a.victim~=1 and a.victim~=23)
           local host,donor
           for i,u in ipairs(v.units)do
              if u.id==a.receiver then host=i elseif u.id==a.victim then donor=i end
           end
           local h,d=v.units[host],v.units[donor]
           local action,index=E.pilot.imprint(h,d,a.imprints,v.context)
           local nextUnit=T.apply(h,d,action,index)
           v.units[host]=V.project(nextUnit,v.context,v.units,d)
           table.remove(v.units,donor)
           assert(T.cost(d)>0)
           v.used=v.used-T.cost(d)
           v.context=V.context(v.wave,v.gear,false,{})
           t=E.pilot.roster(v)
           assert(t.hero.id==23 and t.seraph.id==1)
        end
        assert(v.used<=8 and not W.rankIntake(v,t,raw,false))
        """)

    def test_trained_warrior_and_stable_identity_win_ties(self):
        self.vm.execute("""
        local trained=add("W","prism",2)
        local other=add("W","prism",1,nil,"01","+10%")
        local _,team=W.view()
        assert(team.hero.id==W.id(trained)and team.protected[W.id(trained)]and not team.keep[W.id(other)])
        trained.absorbLV=1;other.randomOptions={}
        W.b.rosterUnits={other,trained}
        local _,again=W.view()
        assert(again.hero.id==W.id(trained)and not again.keep[W.id(other)])
        """)

    def test_locked_jackpot_copy_is_excluded_from_both_steps_but_can_receive(self):
        self.vm.execute("""
        jackpot()
        W.b.rosterUnits[22].absorbLocked=true
        local v,t,raw=W.view()
        v.review={}
        local a=assert(W.rankIntake(v,t,raw,false))
        W.checkDonor(t,a)
        assert(a.victim~=22 and a.victim~=23 and not t.protected[22])
        local receiver=false
        for _,x in ipairs(v.review)do
           assert(x.victim~=22 and x.follow~=22)
           if x.receiver==22 then receiver=true end
        end
        assert(receiver and raw[22].absorbLocked)
        """)

    def test_reassigned_support_and_locked_spares_are_never_late_donors(self):
        self.vm.execute("""
        add("W","prism",200,"W09")
        add("A","prism",115,"A09")
        local archer=add("A","advanced")
        local locked=add("D","normal")
        locked.absorbLocked=true
        add("D","normal",1,nil,"14")
        local spare=add("D","advanced")
        W.limit=3
        local v,t,raw=W.view()
        assert(t.keep[W.id(archer)]=="support")
        local turn={spins=1,plan={target="A",donor=W.id(archer),bet=2}}
        assert(W.train(turn,false)and turn.redeemed)
        assert(W.pending.info.reason=="capacity"and W.pending.info.victim==W.id(spare))
        assert(locked.absorbLocked and not W.manual)
        """)
