"""Keep an available Bloodline donor without displacing required defenders."""
import os
import unittest
from pathlib import Path

from autobound.core.luajit import LIBRARY, LuaState
from autobound.watch.assemble import compose

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Bloodline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = compose()[0].split("-- Watch/00_journal.lua")[0] + "E=Expedition"

    def setUp(self):
        self.vm = self.enterContext(LuaState(DLL))
        self.vm.execute(self.policy)
        self.vm.execute("""
        V,T=E.vanguard,E.transfer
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
           local nextDonor=V.absorb(v,t,nil,false)
           assert(nextDonor.victim==9 and nextDonor.receiver==seraph.id)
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
