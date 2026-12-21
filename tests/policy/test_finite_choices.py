"""Cross-check all catalog hands against the strategy with a randomness-free LuaJIT VM."""
import os
import tempfile
import unittest
from pathlib import Path

from autobound.policy import finite_choices as plan
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.policy.roster_index import load_book
from autobound.workspace import source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


class Catalog(unittest.TestCase):
    def test_regenerate(self):
        with tempfile.TemporaryDirectory() as tmp:
            order, export = Path(tmp) / "orders.lua", Path(tmp) / "order.csv"
            self.assertEqual(plan.build(order, export), dict(owners=62, effects=177, entries=699, hands=11473))
            self.assertEqual(order.read_bytes(), source_file(plan.ATTACH).read_bytes())
            self.assertEqual(export.read_bytes(), plan.EXPORT.read_bytes())

    def test_unknown_candidate(self):
        data = plan.sources()
        data["awakening_owners"]["A05"]["candidates"].append("D01")
        with self.assertRaisesRegex(ValueError, "Missing A05"):
            plan.priorities(data, load_book())


@unittest.skipUnless(DLL.is_file(), "Use Slotbound's LuaJIT")
class Decisions(unittest.TestCase):
    def setUp(self):
        v = self.vm = self.enterContext(Lua(DLL))
        v.prepare()
        v.pivot()
        v.vanguard()
        v.priorities()
        v.endurance()
        v.execute("P=Expedition.policy; C=Expedition.choices; V=Expedition.vanguard; B=Expedition.book")

    def test_every_three_card_order(self):
        data = plan.sources()
        priority = plan.priorities(data, load_book())
        self.vm.execute("""
        function test(t)
           local n=0
           for owner,ids in pairs(t)do
              local u={owner=owner}
              local function check(a,b,c,wanted)
                 local hand={ids[a],ids[b],ids[c]}
                 assert(hand[P.awaken(hand,u)]==ids[wanted],owner)
                 n=n+1
              end
              for i=1,#ids-2 do
                 for j=i+1,#ids-1 do
                    for k=j+1,#ids do
                       check(i,j,k,i);check(i,k,j,i);check(j,i,k,i)
                       check(j,k,i,i);check(k,j,i,i);check(k,i,j,i)
                    end
                 end
              end
           end
           assert(n==68838)
           assert(not pcall(P.awaken,{"W01","A07","W05"},{owner="W09"}))
           assert(not pcall(P.awaken,{},{owner="D03"}))
        end
        """)
        self.vm.call("test", {k: v["ids"] for k, v in priority.items()})

    def test_all_traits_locks_and_slot_budget(self):
        self.vm.execute("""
        function test(keys)
           local function member(sym,grade,branch)
              return {id=1,level=30,rank=2,symbol=sym,grade=grade,traits={},imprints={},
                      form=sym.."/"..grade.."/2."..branch}
           end
           local guard=member("W","prism","1")
           local elf=member("A","advanced","1")
           local function pick(u,cards,n,w)
              local field={u}
              for i=2,n do field[i]={id=i,traits={}} end
              local i=V.chooseClass(u,V.context(w or 7,{}),cards,field)
              assert(not cards[i].locked)
              return cards[i].trait
           end
           local heavy={{trait="32"},{trait="04"},{trait="07",locked=true}}
           assert(pick(guard,heavy,3)=="32")
           assert(pick(guard,heavy,7)=="04")
           assert(pick(guard,heavy,3,50)=="04")
           guard.traits={{id="14"}}
           assert(pick(guard,heavy,8,50)=="32")
           local rapid={{trait="32"},{trait="28"},{trait="07"}}
           assert(pick(elf,rapid,8)=="28")
           assert(pick(elf,{{trait="14"},{trait="28"}},8)=="14")
           assert(not pcall(pick,elf,{{trait="99"}},1))
           assert(not pcall(pick,elf,{{trait="07",locked=true}},1))
           for _,a in ipairs(keys)do
              for _,b in ipairs(keys)do
                 local first,second={trait=a},{trait=b}
                 assert(pick(elf,{first,second},8)==pick(elf,{second,first},8))
                 local x,y={sym="W",trait=a},{sym="D",trait=b}
                 local c=V.context(2,{})
                 assert(V.hire({x,y},{},c)~=V.hire({y,x},{},c))
              end
           end
        end
        """)
        self.vm.call("test", sorted(plan.sources()["traits"]))

    def test_reordered_class_forks_and_stones(self):
        self.vm.execute("""
        local ids={}
        for k,v in pairs(B.classes)do ids[v]=k end
        local cards={}
        for k,base in pairs(B.families)do
           local f=B.forms[base]
           local u={id=1,level=30,rank=1,symbol=f.symbol,grade=f.grade,traits={},imprints={}}
           local x={class=ids[f.children[1]],trait="32"}
           local y={class=ids[f.children[2]],trait="14"}
           local c=V.context(49,{})
           local a=V.chooseClass(u,c,{x,y},{u})
           assert(a~=V.chooseClass(u,c,{y,x},{u}))
           if k=="W/prism" or k=="A/prism" or k=="A/advanced" then assert(a==1)
           else assert(a==2)end
           x.locked=true
           assert(V.chooseClass(u,c,{x,y},{u})==2)
           cards[#cards+1]={sym=u.symbol,grade=u.grade}
        end
        assert(#cards==31)
        for i,x in ipairs(cards)do
           for j,y in ipairs(cards)do
              if i~=j then assert(C.omen({x,y})~=C.omen({y,x}))end
           end
        end
        assert(C.omen({{sym="M",grade="legendary"},{sym="W",grade="legendary"}})==2)
        """)

    def test_restore_selected_shop_index(self):
        self.vm.execute("""
        local c=V.context(105,{})
        local function pick(cards)
           local a=V.shop({}, {cards=cards,step=1,essence=5,price=1,order=1}, {},c)
           assert(a.kind=="buy" and cards[a.pos].id==a.id)
           return a.id
        end
        local x,y={id="44",cost=1,available=true},{id="32",cost=1,available=true}
        assert(pick({x,y})==pick({y,x}))
        """)
