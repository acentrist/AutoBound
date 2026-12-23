"""Exercise the live Seraph formation without changing archived simulator rules."""
import unittest

from autobound.core.luajit import LuaState
from autobound.watch.assemble import compose
from tests.watch.test_scene import DLL


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Prism(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = compose()[0].split("-- Watch/00_context.lua")[0] + "E=Expedition"

    def setUp(self):
        self.vm = self.enterContext(LuaState(DLL))
        self.vm.execute(self.policy)
        self.vm.execute("""
        F,V,T=E.pilot,E.vanguard,E.transfer
        function mark(id,n)return {id=id,level=n or 5}end
        function add(sym,grade,owner,lv,list,cost)
           local u={id=#v.units+1,symbol=sym,grade=grade,level=lv or 1,rank=owner and 3 or 1,
                    owner=owner,awakened=owner and 1 or 0,traits={},imprints=list or {}}
           if cost==0 then u.traits={{id="14"}}elseif cost==2 then u.traits={{id="32"}}end
           u.signature=T.signature(u)
           v.units[u.id]=u
           v.used=v.used+T.cost(u)
           return u
        end
        function trained(lv,cost)
           return add("A","prism","A09",lv or 32,
               {mark("earthquake"),mark("blind"),mark("relentless"),mark("volley"),mark("transfer",4)},cost)
        end
        function old()
           return add("A","advanced","A03",25,{mark("earthquake",1),mark("blind")})
        end
        function field()
           v={units={},used=0,limit=8,gear={},wave=160,harvest=true,guard=true,knight=true,bastion=true,
              seal=true,double=true,hammer=true,price=100,gold=300,grid="WWWDDSAAA"}
           v.context=V.context(v.wave,{},false,{})
           phantom=add("W","prism","W09",711,{mark("majesty"),mark("earthquake")})
           lead=add("A","prism","A09",310,
               {mark("overlord"),mark("majesty"),mark("execute"),mark("transfer",4),mark("relentless")})
        end
        field()
        """)

    def test_keep_recruiter_and_six_trained_supports_after_a_jackpot(self):
        self.vm.execute("""
        local line={}
        for i=1,6 do line[i]=trained(i==4 and 520 or 34)end
        for i=1,12 do add("A","prism")end
        local t=F.roster(v)
        assert(t.prism and t.hero==phantom and t.seraph==lead and #t.archers==6)
        assert(t.free==0 and t.task=="support")
        local a=V.absorb(v,t,nil,false)
        assert(a.receiver==lead.id and a.victim==9)
        for _,u in ipairs(line)do assert(t.keep[u.id]=="support")end
        for i=1,8 do assert(not V.absorb(v,t,i,false))end
        for i=1,4 do v.units[#v.units+1]={id=20+i,follower=true}end
        local l=F.line(v.units)
        assert(l.leader==lead and l.dual==6 and l.followers==4 and l.overlord==5)
        local _,finished=F.stamp({"S","W","M","H","A","D"},v.units)
        assert(not finished)
        for i=20,9,-1 do table.remove(v.units,i)end
        local _,ready=F.stamp({"S","W","M","H","A","D"},v.units)
        assert(ready)
        """)

    def test_old_controllers_stay_until_their_replacements_are_trained(self):
        self.vm.execute("""
        for i=1,4 do old()end
        for i=1,6 do add("A","prism")end
        local t=F.roster(v)
        assert(t.prism and t.task=="earthquake"and t.target=="W")
        for i=3,6 do assert(t.keep[i]=="support")end
        local nextOne=trained()
        local nextTeam=F.roster(v)
        local kept=0
        for i=3,6 do if nextTeam.keep[i]then kept=kept+1 end end
        assert(kept==3 and nextTeam.keep[nextOne.id]=="support",kept.."/"..nextTeam.free.."/"..#nextTeam.archers)
        for i=1,5 do trained()end
        t=F.roster(v)
        assert(t.task=="support"and #t.archers==6)
        for i=3,6 do assert(not t.keep[i])end
        """)

    def test_zero_and_double_cost_units_and_a_reserved_bloodline_donor(self):
        self.vm.execute("""
        lead.imprints={mark("majesty"),mark("execute"),mark("transfer",4),mark("relentless")}
        local free=trained(31,0)
        local heavy=trained(37,2)
        for i=1,3 do trained()end
        local d=add("D","normal")
        local t=F.roster(v)
        assert(t.prism and t.seraph==lead and t.task=="first_recruit"and t.target=="D")
        assert(t.keep[free.id]and t.keep[heavy.id]and t.free==0 and t.saved.D==d)
        local plan=F.supply(v,t)
        assert(plan.donor==d.id and not V.absorb(v,t,nil,true))
        local a=V.absorb(v,t,V.redeem(t,plan),false)
        assert(a.victim==d.id and a.receiver==lead.id and a.reason=="reserve")
        """)

    def test_do_not_wait_for_an_unaffordable_fifth_support(self):
        self.vm.execute("""
        lead.imprints[3].level=2
        for i=1,3 do trained(34,2)end
        local t=F.roster(v)
        assert(t.free==0 and #t.archers==3 and t.task=="execute")
        """)

    def test_missing_marks_go_to_the_right_fighter(self):
        self.vm.execute("""
        local missing=trained()
        for i=1,4 do trained()end
        for _,case in ipairs({{"overlord","D","prism","first_recruit",lead},
                              {"majesty","W","prism","aura",lead},
                              {"execute","D","rare","execute",lead},
                              {"relentless","D","normal","relentless",lead},
                              {"transfer","M","normal","transfer",lead},
                              {"earthquake","W","legendary","earthquake",missing},
                              {"blind","A","advanced","blind",missing},
                              {"relentless","D","normal","relentless",missing},
                              {"volley","A","normal","volley",missing},
                              {"transfer","M","normal","transfer",missing}})do
           local key,sym,grade,task,u=unpack(case)
           local level,pos=T.mark(u,key)
           local removed=table.remove(u.imprints,pos)
           local d=add(sym,grade)
           local t=F.roster(v)
           assert(t.target==sym and t.task==task,task.."/"..t.task)
           local a=V.absorb(v,t,d.id,false)
           assert(a.victim==d.id and a.receiver==u.id,key)
           table.insert(u.imprints,pos,removed)
           table.remove(v.units)
           v.used=v.used-T.cost(d)
        end
        """)

    def test_earthquake_is_distributed_before_reducing_the_cooldown(self):
        self.vm.execute("""
        local a,b=trained(),trained()
        for i=1,4 do trained()end
        local m=table.remove(a.imprints,1)
        b.imprints[1].level=1
        local d=add("W","legendary")
        local t=F.roster(v)
        assert(t.target=="W"and t.task=="earthquake")
        assert(V.absorb(v,t,nil,true).receiver==a.id)
        m.level=2
        table.insert(a.imprints,1,m)
        t=F.roster(v)
        assert(V.absorb(v,t,nil,true).receiver==b.id)
        m.level=5;b.imprints[1].level=5
        phantom.imprints[2].level=4
        t=F.roster(v)
        assert(t.task=="earthquake"and V.absorb(v,t,nil,true).receiver==phantom.id)
        phantom.imprints[2].level=5
        assert(F.roster(v).task=="support")
        """)

    def test_scope_replaces_the_shared_reload_in_new_runs(self):
        self.vm.execute("""
        for i=1,6 do trained()end
        local hand={held=E.menus.offers.targets,cards={{id="38",cost=4,available=true},{id="15",cost=4,available=true}},
                    price=1,step=4,order=1,essence=10}
        local c=v.context
        local buy=F.shop(hand,v.units,c)
        assert(buy.id=="15"and buy.pos==2)
        c.gear["15"]=1
        assert(F.shop(hand,v.units,c).id=="15")
        c.gear["15"]=2
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.gear={["38"]=2}
        assert(F.shop(hand,v.units,c).kind=="leave")
        assert(hand.cards[1].available and hand.cards[2].available)
        """)

    def test_omen_distinguishes_supports_from_the_recruiter(self):
        self.vm.execute("""
        local other={sym="W",grade="prism"}
        local support={sym="A",grade="prism"}
        local recruit={sym="D",grade="prism"}
        local markA={sym="A",grade="advanced"}
        local markW={sym="W",grade="legendary"}
        local rare={sym="S",grade="rare"}
        local u=trained(600)
        assert(F.omen({other,support,recruit},v.units)==2)
        lead.imprints[1].level=2
        assert(F.omen({other,support,recruit},v.units)==3)
        lead.imprints[1].level=5
        u.imprints[1].level=1
        local pos,why=F.omen({{sym="A",grade="legendary"},markW},v.units)
        assert(pos==2 and why=="earthquake")
        u.imprints[2].level=3
        assert(F.omen({rare,markA},v.units)==2)
        u.imprints[2].level=5
        old()
        assert(F.omen({rare,markA},v.units)==1)
        """)

    def test_no_redraw_for_complete_gear_or_a_reserved_heart(self):
        self.vm.execute("""
        for i=1,6 do trained()end
        local c=v.context
        c.gear={["01"]=3,["02"]=3,["51"]=2,["11"]=2,["15"]=2,["32"]=3,["44"]=1}
        local hand={held=E.menus.offers.targets,cards={{id="07",cost=1,available=true}},price=1,step=1,order=10,essence=42}
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.gear["48"]=1
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.gear["15"]=1
        assert(F.shop(hand,v.units,c).kind=="reroll")
        c.gear["15"]=nil
        c.gear["38"]=1
        assert(F.shop(hand,v.units,c).kind=="leave")
        """)

    def test_heart_waits_for_four_recruits_and_gear_has_room(self):
        self.vm.execute("""
        for i=1,6 do trained()end
        local c=v.context
        c.gear={["01"]=3,["02"]=3,["51"]=2,["11"]=2,["38"]=2,["32"]=3,["44"]=1}
        local hand={held=E.menus.offers.targets,cards={{id="48",cost=8,available=true},{id="07",cost=1,available=true}},
                    price=1,step=4,order=1,essence=10}
        assert(F.shop(hand,v.units,c).kind=="leave"and hand.cards[2].available)
        for i=1,4 do v.units[#v.units+1]={id=8+i,follower=true}end
        c.pressure=true
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.pressure=false
        local buy=F.shop(hand,v.units,c)
        assert(buy.kind=="buy"and buy.id=="48"and buy.pos==1)
        c.gear["14"],c.gear["11"]=2,nil
        hand.heartUnlocked=false
        hand.step=1
        assert(F.shop(hand,v.units,c).kind=="leave")
        hand.heartUnlocked=true
        c.wave=100
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.wave=101
        assert(F.shop(hand,v.units,c).id=="48")
        """)
