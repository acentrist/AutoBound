"""Policy checks use the installed LuaJIT library, without a game process."""
import os
import unittest
from pathlib import Path

from autobound.policy import policy_replay as replay

LIBRARY = Path(os.getenv("AUTOBOUND_LUA", replay.LIBRARY))


@unittest.skipUnless(LIBRARY.is_file(), "Set AUTOBOUND_LUA to the matching lua51.dll")
class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.vm = self.enterContext(replay.Lua(LIBRARY))
        self.vm.prepare()

    def test_inputs_are_data(self):
        self.vm.execute("function check(t) assert(#t==2 and t[1]==6 and type(t[2])=='string') end")
        self.vm.call("check", [6, "error('should not execute')"])
        with self.assertRaisesRegex(ValueError, "RNG in policy"):
            self.vm.execute("math.random()")

    def test_circular_plans_and_changed_forecast(self):
        self.vm.execute("""
            local H=Expedition.hammer
            local strips={
               "HSWWWMMHWAWDAMADWHDWDHWWMMWAHHWHMAAHAAWMDDHMWAAWMWHMAHAAAAWHHHAM",
               "WHMMAMAMDHAAMDHADMAMAWADADHMWMWMMWMHHAHHMMHHAAWWMAMDWDDWAWHAHAWH",
               "HHMWWAMHMHMWHWMHHAMWMDDHDAHHAHWAMWHMHWHWAAWDAWWWHWHHWWAHWAAHWMWD"}
            local p=H.plan(strips,"W")
            assert(p.lines==6 and p.intent=="WWWWWWWMW" and table.concat(p.stops,",")=="3,47,46")
            local a="A"..string.rep("D",61).."AJ"
            p=H.plan({a,a,a},"A")
            assert(p.intent=="AAAJJJAAA" and p.lines==7)
            local b=string.rep("W",64)
            p=H.plan({b,b,b},"D")
            assert(p.symbol=="W" and p.lines==8 and p.intent=="WWWWWWWWW")
        """)

    def test_keep_recruiter_and_slot_cost(self):
        self.vm.execute("""
            local P=Expedition.policy
            local function unit(i,symbol,grade,level)
               return {id=i,symbol=symbol,grade=grade,level=level,traits={},rank=1,imprints={}}
            end
            local hero=unit(2,"W","prism",760)
            local owner=unit(3,"A","prism",4000)
            local heavy=unit(4,"A","advanced",14)
            heavy.traits={{id="32"}}
            local d=unit(5,"D","prism",1)
            d.signature="overlord"
            local v={limit=4,used=5,units={{follower=true,id=1},hero,owner,heavy,d},harvest=true,
                     guard=true,bastion=true,knight=true}
            local t=P.roster(v)
            assert(t.hero==hero and t.seraph==owner and t.keep[4]=="support" and t.free==0)
            local a=P.absorb(v,t,nil,false)
            assert(a.receiver==3 and a.victim==5 and a.reason=="capacity")
            assert(#v.units==5 and not P.absorb(v,t,1,false))
            assert(not P.match(t,"D"))
        """)

    def test_double_and_ban_require_observed_funds_and_symbols(self):
        self.vm.execute("""
            local C=Expedition.choices
            local v={left=3,credit=false,gold=349,price=150,n=2,grid="WAWJSAHWD"}
            local plan={bet=2,target="D",ban={"D","M","S","A"}}
            local a=C.arm(v,plan)
            assert(a.hammer and a.crown and not a.double and table.concat(a.ban)=="SA")
            v.gold=350
            assert(C.arm(v,plan).double)
            v.gold=149
            assert(not next(C.arm(v,plan)))
            v.gold=500;v.n=1
            assert(not C.arm(v,plan).hammer and #C.arm(v,plan).ban==0)
        """)

    def test_core_budget_and_inventory(self):
        self.vm.execute("""
            local C=Expedition.choices
            local cfg={targets={"26","07","15"},other={"20"},redraw=12,items={"51","03"}}
            local v={held={"15","20","18","04","07","12","11","31"},cards={"03","05","41"},
                     order=9,attempt=3,price=3,spent=3,essence=2}
            assert(C.core(cfg,v).kind=="skip")
            v.essence=3
            assert(C.core(cfg,v).kind=="reroll")
            v.cards[1]="26"
            local d=C.core(cfg,v)
            assert(d.kind=="select" and d.id=="26" and d.discard=="18")
            local t={step=1,cards={{id="51",available=false,cost=4},{id="03",available=true,cost=3}},
                     essence=3,free=false,price=1}
            assert(C.shop(cfg,t).id=="03")
            t.essence=2
            assert(C.shop(cfg,t).kind=="leave")
            cfg.seek=true;t.order=2;t.free=true
            assert(C.shop(cfg,t).kind=="reroll")
            v.held={"10"};v.cards={"15","07","12"};v.price=0;v.order=1
            assert(C.core(cfg,v).id=="07")
            v.order=2
            assert(C.core(cfg,v).kind=="reroll")
        """)

    def test_other_prompts(self):
        self.vm.execute("""
            local c=Expedition.choices
            assert(c.hire({{sym="M"},{sym="W"}},"W")==2)
            assert(c.door({{reward="gold"},{reward="fate"},{reward="core"}})==3)
            assert(c.omen({{grade="normal"},{grade="prism"}})==2)
            assert(c.promotion(2,{{locked=true},{trait="30"}})==2)
            local u={imprints={{id="execute",level=5},{id="transfer",level=3}}}
            assert(c.imprint(u,"execute",{},2)==nil)
            local op,pos=c.imprint(u,"overlord",{"overlord","execute"},2)
            assert(op=="replace" and pos==2)
            assert(c.imprint(u,"brace",{"overlord","execute"},2)=="convert")
        """)

    def test_majesty_loss_and_new_prism_after_retirement(self):
        self.vm.execute("""
            local P=Expedition.policy
            local function body(id,key,level,owner)
               return {id=id,symbol=key,level=level,grade="prism",rank=3,owner=owner,traits={},imprints={}}
            end
            local a=body(20,"A",140,"A09")
            local h=body(10,"W",430,"W09")
            local v={limit=8,used=2,units={a,h},harvest=true,bastion=true}
            h.imprints={{id="majesty",level=5}}
            a.imprints={{id="majesty",level=3},{id="overlord",level=1}}
            assert(not P.handoff(P.roster(v)))
            a.imprints[1].level=4
            local act=P.handoff(P.roster(v))
            assert(act.receiver==20 and act.victim==10 and act.reason=="handoff")
            v.successor=20
            v.units={a,body(30,"W",1,nil)}
            local t=P.roster(v)
            assert(t.hero==a and t.seraph==a and not P.handoff(t))
            local extra=P.absorb(v,t,nil,true)
            assert(extra.victim==30 and extra.receiver==20)
            v.units={v.units[2]}
            assert(not pcall(P.roster,v))
        """)


if __name__ == "__main__":
    unittest.main()
