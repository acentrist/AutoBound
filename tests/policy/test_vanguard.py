"""The opening policy is checked offline using Slotbound's matching LuaJIT."""
import copy
import csv
import os
import tempfile
import unittest
from pathlib import Path

from autobound.checks import expedition_preflight
from autobound.core.records import load
from autobound.policy import projection, roster_index
from autobound.policy import vanguard as plan
from autobound.workspace import source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", plan.LIBRARY))


class Preflight(unittest.TestCase):
    def test_mixed_experiments_rejected(self):
        frozen = load(source_file("evaluation.json"))
        start = dict(study="expedition", spec="vanguard:1:50", **{"roster.lua": "book"})
        self.assertEqual(expedition_preflight.validate(start, frozen), 1)
        for s in ("vanguard:1:50,seek:2:50", "hammer:1:51"):
            with self.assertRaises(ValueError):
                expedition_preflight.validate(dict(start, spec=s), frozen)
        with self.assertRaises(ValueError):
            expedition_preflight.validate(dict(study="expedition", spec="vanguard:1:50"), frozen)


@unittest.skipUnless(DLL.is_file(), "Use the matching game LuaJIT library")
class Planner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = roster_index.load_book()
        cls.examples = load(source_file("OpeningCase/supply.json"))["cases"]

    def setUp(self):
        self.vm = self.enterContext(plan.Lua(DLL))
        plan.prepare(self.vm)

    def observed(self, w):
        case = self.examples["10" if w <= 10 else "20"]
        field = next(x for x in case["controls"] if x["wave"] == w)
        return plan.observation(copy.deepcopy(field["actors"]), w, field["equipment"], field["held"],
                                True, {6: "W/advanced/2.1"})

    def test_small_roster_two_step_promotion_with_replan(self):
        view = self.observed(9)
        first = plan.explain(self.vm, view)
        self.assertEqual(plan.explain(self.vm, dict(view, units=view["units"][::-1])), first)
        a = first["action"]
        self.assertEqual((a["donor"], a["recipient"], a["depth"], a["follow"]), (12, 6, 2, 7))
        self.assertEqual((a["afterLevel"], a["projectedLevel"], a["request"]), (12, 14, "convert"))
        self.assertEqual(a["reachable"], ["W/advanced/2.1"])
        view["units"] = [u for u in view["units"] if u["id"] != a["donor"]]
        next(u for u in view["units"] if u["id"] == a["recipient"])["level"] = a["afterLevel"]
        b = plan.explain(self.vm, view)["action"]
        self.assertEqual((b["donor"], b["recipient"], b["afterLevel"]), (7, 6, 14))
        self.assertEqual(b["reachable"], ["W/advanced/3.1.1"])
        view["units"] = [u for u in view["units"] if u["id"] != 7]
        alternate = plan.explain(self.vm, view)["action"]
        self.assertEqual((alternate["donor"], alternate["afterLevel"]), (11, 15))
        next(u for u in view["units"] if u["id"] == 6).update(level=14, rank=3, owner="W03")
        self.assertEqual(plan.explain(self.vm, view)["action"]["kind"], "hold")

    def test_w10_one_archer_retains_seal(self):
        view = self.observed(10)
        before = copy.deepcopy(view)
        first = plan.explain(self.vm, view)
        self.assertEqual(view, before)
        action = first["action"]
        self.assertEqual((action["recipient"], action["donor"], first["reserve"]), (6, 13, 7))
        self.assertEqual((action["transfer"]["net"], action["afterLevel"], action["depth"]), (2, 14, 1))
        self.assertGreater(action["estimate"], first["baseline"])
        self.assertEqual(action["projectedForm"], "W/advanced/3.1.1")
        view["units"].reverse()
        self.assertEqual(plan.explain(self.vm, view), first)

    def test_every_directional_prompt_is_exported(self):
        view=self.observed(10)
        view["transfers"]=True
        rows=plan.explain(self.vm,view)["transfers"]
        self.assertEqual(len(rows),28)
        self.assertEqual([(x["donor"],x["recipient"],x["after"]) for x in rows if x["selected"]],[(13,6,14)])
        options=[x for x in rows if x["recipient"]==6 and x["donor"]==13]
        self.assertEqual([(x["request"],x["slot"]) for x in options],[("convert",""),("replace",1),("replace",2)])
        self.assertTrue(all(x["donor"]!=x["recipient"] for x in rows))
        self.assertEqual(len({(x["donor"],x["recipient"]) for x in rows}),20)
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"intakes.csv"
            plan.write_transfers(path,rows)
            with path.open(encoding="utf-8") as inp:
                saved=list(csv.DictReader(inp))
            self.assertEqual(len(saved),len(rows))
            self.assertEqual(set(saved[0]),set(plan.TRANSFER_COLUMNS))
            plan.write_transfers(path,[])
            self.assertEqual(len(path.read_text().splitlines()),1)

    def test_late_prompts_do_not_consume_followers(self):
        c=load(source_file("Succession/supply.json"))["before"]
        view=plan.observation(c["actors"]+[dict(id=1718,follower=True)],114,c["gear"],c["held"],False,{})
        view["transfers"]=True
        info=plan.explain(self.vm,view)
        rows=info["transfers"]
        self.assertEqual(info,plan.explain(self.vm,dict(view,units=view["units"][::-1])))
        self.assertEqual((len(rows),len({(x["donor"],x["recipient"]) for x in rows})),(146,56))
        self.assertTrue(all(1718 not in [x["donor"],x["recipient"]] for x in rows))
        x,=[u for u in rows if u["donor"]==71 and u["recipient"]==201]
        self.assertEqual((x["request"],x["gain"],x["after"],x["selected"]),("auto",271,4182,False))

    def test_no_futile_sacrifice_before_howl_orc(self):
        for w in (19, 20):
            report = plan.explain(self.vm, self.observed(w))
            self.assertEqual(report["action"]["kind"], "hold")
            self.assertEqual(report["carry"], 1)

    def test_coverage_and_promotion_constraints(self):
        self.vm.execute("""
          function verifyForms(codes)
             local V,T,B=Expedition.vanguard,Expedition.transfer,Expedition.book
             local ctx=V.context(10,{})
             local count=0
             for i,key in ipairs(codes)do
                local f=B.forms[key]
                local x={form=key,symbol=f.symbol,grade=f.grade,level=f.minimum,rank=f.rank,
                         id=i,traits={},imprints={}}
                local p=V.actor(x,ctx)
                assert(p.damage>0 and p.wall>0 and V.lookahead(x,ctx)>=p.personal)
                if f.rank==1 then
                   local a=T.copy(x)
                   a.level=28
                   local form=T.form(V.project(a,ctx,{a}))
                   assert(form.rank==3 and form.family==f.family)
                   local wanted=({["W/prism"]="W09",["A/prism"]="A09",["A/advanced"]="A03"})[f.family]
                   if wanted then assert(form.owner==wanted)end
                   assert(V.chooseClass(a,ctx,{{locked=true},{}},{a})==2)
                   assert(not pcall(V.chooseClass,a,ctx,{{class="unknown"}},{a}))
                end
                for k in pairs(B.imprints)do
                   local z=T.copy(x)
                   z.imprints={{id=k,level=5}}
                   local actor=V.actor(z,ctx)
                   assert(actor.personal>0 and actor.personal<math.huge)
                   count=count+1
                end
             end
             assert(count==155*33)
          end""")
        self.vm.call("verifyForms", list(self.book["forms"]))

    def test_position_tracks_promoted_range_and_ignores_followers(self):
        self.vm.execute("""
          local V=Expedition.vanguard
          local units={{id=1,symbol="H",grade="legendary",form="H/legendary/3.2.1",rank=3,
                       level=20,imprints={}},
                       {id=2,symbol="M",grade="advanced",form="M/advanced/3.2.1",rank=3,
                       level=14,imprints={}}, {id=3,follower=true}}
          local v={context=V.context(10),units=units,used=2,limit=8}
          local t=V.roster(v)
          assert(#t.paid==2 and #t.followers==1)
          assert(V.position(t,units[2],1)>V.position(t,units[1],1))
          assert(not V.absorb(v,t,3,false))
        """)

    def test_paid_capacity_and_terminal_switch(self):
        self.vm.execute("""
          local V,T=Expedition.vanguard,Expedition.transfer
          local units={{id=11,follower=true}}
          for i,sym in ipairs({"W","A","D","H","M","S","H","A","S","D"})do
             local u={id=i,rank=1,symbol=sym,grade=i<=3 and "prism"or"normal",
                      level=1,traits={},imprints={}}
             u.signature=T.signature(u);units[#units+1]=u
          end
          units[6].traits={{id="14"}}
          units[7].traits={{id="32"}}
          local v={context=V.context(13),units=units,used=10,limit=8,seal=true,harvest=true,
                   guard=true,bastion=true,knight=true}
          local t=V.roster(v)
          local a=V.absorb(v,t,nil,false)
          assert(a and a.reason=="capacity"and a.victim>3 and a.victim~=5 and a.victim~=11)
          assert(not V.absorb(v,t,1,false))
          local w,r=units[2],units[3]
          w.owner="W09";w.rank=3;w.level=1000
          r.owner="A09";r.rank=3;r.level=60000
          v.context=V.context(800)
          t=V.roster(v)
          assert(t.late and t.hero==w and t.seraph==r and t.ready)
        """)

    def test_no_unbacked_double_or_idle_manual(self):
        self.vm.execute("""
          local V=Expedition.vanguard
          local v={n=1,price=100,left=3,gold=300,grid="HAAWAJSMS"}
          local p={target="W",ban={"W","A"},bet=1}
          assert(not V.arm(v,p,false,nil).double)
          assert(not V.arm(v,p,false,"M").double)
          assert(V.arm(v,p,false,"W").double and V.arm(v,p,true,nil).double)
          v.gold=299
          assert(not V.arm(v,p,true,nil).double)
          local roster={{id=1,symbol="W",grade="normal",rank=1,level=1,traits={},imprints={}}}
          local offer={cards={{id="32",available=true,cost=2},{id="38",available=true,cost=3}},
                       step=3,order=3,essence=4}
          local c=V.context(3)
          assert(V.shop({},offer,roster,c).kind=="leave")
          offer.cards[3]={id="06",available=true,cost=2}
          assert(V.shop({},offer,roster,c).id=="06")
          assert(V.shop({seek=true},offer,roster,c).kind=="leave")
          c.pressure=true
          assert(V.shop({seek=true},offer,roster,c).id=="06")
          offer.cards[4]={id="51",available=true,cost=4}
          assert(V.shop({seek=true},offer,roster,c).id=="51")
          assert(V.hire({{sym="A"},{sym="W"}},{},c)==2)
        """)

    def test_pressure_uses_previous_settlement(self):
        self.vm.execute("""
          local V=Expedition.vanguard
          local r={event={victory=true},hpChanges={},fighters={
             {result={alive=false}},{result={alive=true}},{result={alive=true}}}}
          assert(not V.pressure(r))
          r.fighters[3].follower=true
          assert(V.pressure(r))
          r.fighters[1].result.alive=true
          assert(not V.pressure(r))
          r.hpChanges={{before=7,after=6},{before=6,after=7}}
          assert(V.pressure(r))
        """)

    def test_apprentice_and_fallback_after_phantom(self):
        self.vm.execute("""
          local V,T=Expedition.vanguard,Expedition.transfer
          local units={{id=1,symbol="D",grade="normal",rank=3,owner="D02",level=31,
                        traits={},imprints={}},
                       {id=29,symbol="W",grade="rare",rank=1,level=1,traits={},imprints={}}}
          for i=3,9 do
             units[i]={id=i,symbol="H",grade="normal",rank=1,level=1,traits={},imprints={}}
          end
          for _,u in ipairs(units)do u.signature=T.signature(u)end
          local v={context=V.context(11),units=units,used=9,limit=8,harvest=true,
                   guard=true,bastion=true,knight=true,seal=true}
          local t=V.roster(v)
          assert(t.apprentice.id==29 and t.protected[29]and t.keep[29]=="guard")
          local a=V.absorb(v,t,nil,false)
          assert(a.receiver==29 and a.victim~=1)
          v.units={units[1],{id=20,symbol="W",rank=3,grade="prism",level=120,
                           owner="W09",traits={},imprints={}}}
          v.used=2;v.context=V.context(25)
          t=V.roster(v)
          assert(t.late and t.ready and t.backup.id==1 and not V.absorb(v,t,nil,true))
        """)

    def test_supply_grants_arrive_at_their_real_levels(self):
        plan.prepare(self.vm,"projection")
        flags=projection.flags([])
        stone=dict(id=1,level=18,rank=1,symbol="M",grade="rare",traits=[],imprints=[])
        wave=dict(wave=1,gear=[],pressure=False,extra=[[stone]],final=flags,
                  spins=[dict(join=[],price=100,grid="",gold=0,**flags)])
        review=projection.project(self.vm,[wave])
        self.assertEqual(review[0]["line"][0]["rank"],3)
        self.assertEqual(review[0]["line"][0]["level"],18)
        with self.assertRaisesRegex(ValueError,"Bad grant"):
            projection.project(self.vm,[wave,dict(wave,wave=2)])
