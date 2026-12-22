"""Check projected groups against real roster decisions in the packaged Lua."""
import os
import unittest
from pathlib import Path

from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.watch.assemble import compose

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class HoldPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = compose()[0].split("-- Watch/00_journal.lua")[0] + "E=Expedition"

    def setUp(self):
        self.vm = self.enterContext(Lua(DLL))
        self.vm.execute(self.policy)
        self.vm.execute("""
        H,V,T=E.hold,E.vanguard,E.transfer
        function mark(id,n)return {id=id,level=n or 1}end
        function unit(sym,grade,lv,owner,list)
           local u={symbol=sym,grade=grade,level=lv or 1,rank=owner and 3 or 1,
                    owner=owner,awakened=owner and 3 or 0,traits={},imprints=list or {}}
           u.signature=T.signature(u)
           return u
        end
        function field(n)
           v={units={},used=0,limit=8,gear={},wave=45,harvest=true,guard=true,knight=true,
              bastion=true,seal=true,double=true,hammer=true,price=100,gold=300,grid="WWWDDSAAA"}
           function add(u)
              u.id=#v.units+1
              v.units[u.id]=u
              v.used=v.used+T.cost(u)
              return u
           end
           phantom=add(unit("W","prism",711,"W09",
             {mark("majesty",4),mark("bash",5),mark("lifesteal",5),mark("volley",5),mark("relentless",1)}))
           seraph=add(unit("A","prism",310,"A09",
             {mark("majesty",4),mark("transfer",2),mark("execute",5),mark("timeless"),mark("relentless",5)}))
           for i=1,5 do add(unit("A","advanced",4,nil,{mark("blind",2)}))end
           reserve=add(unit("D","normal"))
           for i=1,n do
              local d=unit("D","normal")
              d.traits={{id=i%2==0 and "31"or "02",value="+5"}}
              add(d)
           end
           add({follower=true})
        end
        function plan(deploy,donor)
           local m=T.copy(v)
           m.context=V.context(v.wave,{},false,{})
           local t=E.pilot.roster(m)
           local a=V.absorb(v,t,donor,deploy)
           return H.plan(v,t,a,deploy)
        end
        """)

    def test_long_group_preserves_both_carries_reserve_archers_and_follower(self):
        self.vm.execute("""
        field(21)
        local q=assert(plan(false))
        assert(q.receiver==seraph.id and q.signature=="relentless"and q.gain==2)
        assert(q.first==9 and #q.victims==21 and #q.protect==7 and q.followers[1]==30)
        assert(q.protect[1]==phantom.id and q.protect[7]==reserve.id)
        for i,id in ipairs(q.victims)do assert(id==i+8)end
        assert(seraph.level==310 and #v.units==30 and v.used==29)
        assert(not plan(false,reserve.id))
        """)

    def test_no_bulk_upgrade_replacement_promotion_or_short_group(self):
        self.vm.execute("""
        field(7);seraph.imprints[5].level=4;assert(not plan(false))
        field(7);seraph.imprints[5]=mark("brace");assert(not plan(false))
        field(7);seraph.imprints[5]=nil;assert(not plan(false))
        field(7);seraph.awakened=2;assert(not plan(false))
        for _,id in ipairs({"14","32"})do
           field(7);v.units[11].traits={{id=id,value=3}};assert(not plan(false))
        end
        field(3);assert(not plan(false))
        """)

    def test_track_currency_and_include_the_price_of_protection(self):
        self.vm.execute("""
        field(8)
        v.units[10].traits={{id="13",value="+2"}}
        v.units[13].traits={{id="18",value="+150"}}
        local q=assert(plan(false))
        assert(#q.victims==8 and #q.rewards==8)
        assert(q.rewards[2].id==10 and q.rewards[2].essence==2 and q.rewards[2].gold==0)
        assert(q.rewards[5].id==13 and q.rewards[5].gold==150 and q.rewards[5].essence==0)
        assert(not H.savesTime(q,7,.6,7))
        assert(not H.savesTime(q,1,.6,1))
        assert(H.savesTime(q,0,.65,0))
        field(6)
        local p=assert(plan(false))
        local changes,why=H.protection(p,{},{},.65)
        assert(not changes and why=="low time gain")
        """)

    def test_setup_can_be_shared_only_for_fighters_in_a_long_run(self):
        self.vm.execute("""
        field(21)
        local q=assert(plan(false))
        v.context=V.context(v.wave,{},false,{})
        local roles=E.pilot.roster(v).keep
        assert(roles[1]=="carry"and roles[8]=="seal")
        for i=3,7 do assert(roles[i]=="support")end
        local changes,why,cost=H.protection(q,{},{},.65)
        assert(not changes and why=="lock cost"and cost.donors==21 and cost.locks==7 and cost.releases==7)
        assert(not H.protection(q,{},{},.65,roles,1))
        local all=assert(H.protection(q,{},{},.65,roles,3))
        assert(#all==7 and #all==#q.protect)
        local locked={}
        for i,toggle in ipairs(all)do
           assert(toggle.enabled and toggle.id==q.protect[i])
           locked[toggle.id]=true
        end
        assert(#H.protection(q,locked,{},.8,roles)==0)
        -- Reclassifying a protected unit only affects the time estimate.
        -- A reserve or an unknown role must pay for a future release.
        roles[1]="seraph";roles[3]="guard";roles[4]=nil
        changes,why,cost=H.protection(q,{},{},.65,roles,3)
        assert(not changes and why=="lock cost"and cost.locks==7 and cost.releases==3)
        locked[q.first]=true
        changes,why=H.protection(q,locked,{},.8,roles)
        assert(not changes and why=="external lock")
        """)

    def test_grade_changes_lunchbox_and_a_distinct_required_upgrade(self):
        self.vm.execute("""
        field(6)
        v.units[9].traits={{id="12",value="+3"}}
        local a=add(unit("M","advanced"))
        local d=add(unit("D","rare"))
        local q=assert(plan(false))
        assert(#q.victims==8 and q.gain==5 and q.rewards[1].gain==5)
        assert(q.rewards[7].id==a.id and q.rewards[7].gain==3)
        assert(q.rewards[8].id==d.id and q.rewards[8].gain==4)
        local order=T.copy(q.victims)
        order[2],order[3]=order[3],order[2]
        assert(H.sameOrder(q,order,v.units))
        order[6],order[7]=order[7],order[6]
        assert(not H.sameOrder(q,order,v.units))
        seraph.imprints[3].level=4
        assert(#plan(false).victims==7)
        """)

    def test_boundary_before_different_donor_or_recipient(self):
        self.vm.execute("""
        field(12)
        local prism=add(unit("D","prism"))
        local later=add(unit("D","advanced"))
        local q=assert(plan(false))
        assert(#q.victims==12 and q.protect[#q.protect-1]==prism.id and q.protect[#q.protect]==later.id)
        local ids=T.copy(q.victims)
        ids[2],ids[3]=ids[3],ids[2]
        assert(H.sameVictims(q,ids))
        ids[2]=ids[3];assert(not H.sameVictims(q,ids))
        ids[2]=prism.id;assert(not H.sameVictims(q,ids))
        ids[2]=reserve.id;assert(not H.sameVictims(q,ids))
        table.remove(ids);assert(not H.sameVictims(q,ids))
        """)

    def test_hold_clock(self):
        self.vm.execute("""
        assert(H.seconds(1)==.45 and H.seconds(2)==.95)
        assert(math.abs(H.seconds(22)-H.seconds(21)-.28)<1e-8)
        """)

    def test_bloodline_survives_a_sixth_archer_until_the_first_spin(self):
        self.vm.execute("""
        for _,level in ipairs({0,1,2})do
           field(12)
           local last=add(unit("A","advanced"))
           if level>0 then
              seraph.imprints[4]=mark("overlord",level)
              for i=3,4 do v.units[i].imprints[2]=mark("earthquake")end
           end
           v.context=V.context(v.wave,{},false,{})
           local legacy=V.roster(v)
           assert(legacy.target=="D"and not legacy.saved.D and #legacy.archers==6)
           local t=E.pilot.roster(v)
           assert(#t.archers==5 and t.saved.D==reserve and t.free==0 and not t.keep[last.id])
           assert(t.hero==phantom and t.seraph==seraph and t.keep[reserve.id]=="seal")
           for i=3,7 do assert(t.keep[i]=="support")end
           local order=E.pilot.supply(v,t)
           assert(order.donor==reserve.id and order.target=="D")
           local a=V.absorb(v,t,V.redeem(t,order),false)
           assert(a.victim==reserve.id and a.reason=="reserve")
           -- A batch stops before both the next spin's reserve and the
           -- surplus archer, whose mark can still strengthen the line.
           local p=assert(plan(false))
           assert(#p.victims==12 and p.first==9)
           local protected={}
           for _,id in ipairs(p.protect)do protected[id]=true end
           assert(protected[reserve.id]and protected[last.id])
        end
        """)

    def test_bloodline_does_not_displace_defenders_or_consume_prisms(self):
        self.vm.execute("""
        local function reset()
           field(0)
           add(unit("A","advanced"))
           v.context=V.context(v.wave,{},false,{})
        end
        local function unchanged()
           local t=E.pilot.roster(v)
           assert(not t.saved.D and #t.archers==6 and t.free==0,
                  table.concat({t.task,#t.archers,t.free,reserve.grade,tostring(v.seal),tostring(v.context.pressure)},":"))
        end
        reset();v.context.pressure=true;unchanged()
        reset();v.seal=false;unchanged()
        reset();reserve.grade="prism";unchanged()
        reset();reserve.grade="legendary";unchanged()
        reset();reserve.traits={{id="32"}};v.used=v.used+1;unchanged()
        reset()
        for i=3,7 do v.units[i].imprints[1].level=1 end
        v.units[#v.units].imprints={mark("blind",3)}
        unchanged()
        reset()
        -- The first D no longer fits but a later zero-cost D does.
        reserve.traits={{id="32"}};v.used=v.used+1
        local free=unit("D","advanced")
        free.traits={{id="14"}}
        add(free)
        local t=E.pilot.roster(v)
        assert(t.saved.D==free and t.free==0 and #t.archers==6)
        """)

    def test_protect_before_unlock_and_respect_foreign_locks(self):
        self.vm.execute("""
        field(21)
        local q=assert(plan(false))
        local locked,owned={},{}
        locked[phantom.id]=true
        locked[q.victims[5]]=true
        v.context=V.context(v.wave,{},false,{})
        local roles=E.pilot.roster(v).keep
        assert(not H.protection(q,locked,owned,.65,roles,3))
        owned[q.victims[5]]=true
        for i=1,7 do
           local changes=assert(H.protection(q,locked,owned,.65,roles,3))
           local step=assert(changes[1])
           assert(#changes==8-i and step.enabled==(i<=6))
           if step.enabled then
              assert(step.id==q.protect[i+1]and not locked[step.id])
           else assert(step.id==q.victims[5]and locked[step.id])end
           locked[step.id]=step.enabled
           owned[step.id]=step.enabled
        end
        assert(#H.protection(q,locked,owned,.4)==0 and locked[phantom.id])
        assert(not H.protection(q,{},{},2))
        """)
