"""All forms and transfers use measured recruitment families."""
import copy
import os
import tempfile
import unittest
from pathlib import Path

from autobound.core.luajit import lua_value
from autobound.core.records import load
from autobound.policy import roster_index as idx
from autobound.policy import roster_replay as replay
from autobound.policy.policy_replay import LIBRARY, Lua


class Catalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=load(idx.DEFAULT/idx.SOURCE)
        cls.book=idx.load_book()

    def test_every_form_and_donor(self):
        book=self.book
        self.assertEqual((len(book["forms"]),len(book["owners"]),len(book["classes"])),(155,62,62))
        self.assertEqual(len(book["skills"]),125)
        rows=list(idx.donor_rows(book))
        self.assertEqual(len(rows),4805)
        pairs={(v["receiver"],f) for v in rows for f in v["source_forms"].split()}
        self.assertEqual(len(pairs),155**2)
        self.assertIn(("Joker/special/3.1.1","Joker/special/3.1.1"),pairs)

    def test_range_can_switch_on_promotion(self):
        f=self.book["forms"]
        self.assertEqual(f["H/legendary/3.2.1"]["reach"],160)
        self.assertEqual(f["M/advanced/3.2.1"]["reach"],50)
        self.assertEqual(f["W/advanced/3.1.1"]["minimum"],14)
        self.assertEqual(f["W/advanced/3.1.1"]["hp"],320)
        self.assertEqual(f["W/rare/3.1.1"]["primary"],"guardian_oath")

    def test_fail_closed_on_missing_family(self):
        data=copy.deepcopy(self.data)
        data["branches"].pop()
        with self.assertRaisesRegex(ValueError,"graph changed"):
            idx.compile_book(data)

    def test_fail_closed_on_unknown_signature(self):
        data=copy.deepcopy(self.data)
        data["branches"][0]["signature"]="fake"
        with self.assertRaisesRegex(ValueError,"Signature drift"):
            idx.compile_book(data)

    def test_lua_data_only(self):
        self.assertNotIn("漢", lua_value("漢字"))
        with self.assertRaises(ValueError):
            lua_value(float("nan"))
        with self.assertRaises(ValueError):
            lua_value({1: 0})

    def test_outputs_are_reproducible(self):
        with tempfile.TemporaryDirectory() as temp:
            idx.build(self.data,Path(temp))
            for file in idx.EXPORTS:
                self.assertEqual((idx.DEFAULT/file).read_bytes(),(Path(temp)/file).read_bytes())


DLL=Path(os.getenv("AUTOBOUND_LUA",LIBRARY))


@unittest.skipUnless(DLL.is_file(), "Requires the matching local LuaJIT library")
class Transfer(unittest.TestCase):
    def setUp(self):
        self.vm=self.enterContext(Lua(DLL))
        self.vm.prepare()
        self.book=idx.load_book()
        replay.attach(self.vm,self.book,(*replay.RULES,"Roster/audit.lua"))

    def test_graph_and_literals(self):
        self.vm.call("checkGraph",sorted(self.book["forms"]))
        self.vm.execute("function compareData(v) local t=" + lua_value(self.book) + """
            for k,x in pairs(v.classes)do assert(t.classes[k]==x)end
            for k,x in pairs(v.forms)do assert(t.forms[k].name==x.name)end
        end""")
        self.vm.call("compareData",self.book)

    def test_gain_converts_held_marks_only_once(self):
        self.vm.execute("""
         local T=Expedition.transfer
         local a={symbol="W",grade="advanced",rank=2,id=6,class="x",level=12,form="W/advanced/2.1",
            imprints={{id="brace",level=2},{id="bash",level=1}},traits={}}
         local d={symbol="A",grade="normal",rank=1,id=7,level=1,imprints={},traits={}}
         local p,g=T.apply(a,d,"convert")
         assert(g.net==2 and p.level==14 and #p.imprints==2 and a.level==12)
         local q=T.reachable(p)
         assert(#q==1 and q[1].owner=="W03")
         assert(#T.reachable(a)==1 and T.reachable(a)[1].rank==2)
         d.grade="prism";d.level=10
         d.imprints={{id="brace",level=1},{id="majesty",level=5}}
         d.traits={{id="12",value="+2"}}
         p,g=T.apply(a,d,"convert")
         assert(g.net==24 and g.held==10 and g.body==3 and g.conversion==8)
         assert(T.mark(p,"majesty")==0 and T.mark(p,"brace")==2)
         p,g=T.apply(a,d,"replace",2)
         assert(g.net==16 and T.mark(p,"timeless")==1 and T.mark(p,"majesty")==0)
         assert(T.mark(a,"bash")==1)
         assert(not pcall(T.apply,a,a))
         d.follower=true
         assert(not pcall(T.apply,a,d,"replace",1))
        """)

    def test_branch_and_identity_guards(self):
        self.vm.execute("""
         local T=Expedition.transfer
         local u={symbol="W",grade="prism",rank=1,level=28,traits={{id="32"}},imprints={}}
         local a=T.reachable(u)
         assert(#a==2 and a[1].owner=="W09" and a[2].owner=="W10")
         assert(T.cost(u)==2)
         u.traits[2]={id="14"}
         assert(T.cost(u)==0)
         u.rank=2
         assert(not pcall(T.form,u))
         u.class="mismatch"
         assert(not pcall(T.form,u))
         u.form="S/normal/2.1"
         assert(not pcall(T.form,u))
        """)
