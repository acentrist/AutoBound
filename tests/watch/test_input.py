"""Drive the real event transport in a private LuaJIT VM with a simulated LÖVE queue."""
import os
import tempfile
import unittest
from pathlib import Path

from autobound.core.records import load, read_lines
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.policy.roster_index import lua_value
from autobound.watch import assemble, receipts
from autobound.workspace import source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Input(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.vm = self.enterContext(Lua(DLL))
        self.options = dict(waves=1, build=assemble.BUILD, inspect=False, trace=False)
        pre = "Watch=" + lua_value(self.options) + "\n"
        pre += "package.loaded.lovely={mod_dir=" + lua_value(self.path.as_posix()) + "}\n"
        pre += """
        clock=0;events={};phase="menu"
        local identity="Slotbound"
        local function forbidden()error("Game API use")end
        package.loaded["src.save"]={save=forbidden}
        package.loaded["src.game.endless"]={noteDefeat=forbidden}
        package.loaded["src.game.achievements"]={unlock=forbidden,onWaveEnd=forbidden}
        package.loaded["src.game.run_report"]={report=forbidden}
        __slotTakeRunCheckpoint=forbidden
        __slotRunCheckpointTick=forbidden
        love={
           timer={getTime=function()return clock end},graphics={getDimensions=function()return 1920,1200 end},
           filesystem={write=forbidden,setIdentity=function(x)identity=x end,getIdentity=function()return identity end},
           event={push=function(...)events[#events+1]={...}end,quit=function()done=true end}}
        """
        files = [source_file(k).read_text(encoding="utf8") for k in assemble.PLATFORM]
        self.vm.execute(pre + "\n".join(files))
        self.vm.execute("""
        W=Watch;W.isolate()
        W.wave=1;W.hp=7
        W.record("start",{wave=0,stage=1,empty=true,endless=true,hp=7,machine="nudge",slots=8})
        assert(love.filesystem.write("save","forbidden"))
        assert(package.loaded["src.save"].save())
        package.loaded["src.game.achievements"].unlock()
        package.loaded["src.game.run_report"].report()
        assert(__slotTakeRunCheckpoint()==false and W.muted.checkpoint==1 and W.muted.report==1)
        function step()
           clock=clock+1/60;W.frame=W.frame+1;W.check();W.poll()
        end
        """)

    def journal(self):
        return list(read_lines(self.path / "watch.jsonl")), load(self.path / "result.json"), self.options

    def test_move_drag_key_and_delayed_purchase(self):
        self.vm.execute("""
        local c=assert(W.center({x=300,y=160,w=40,h=40}))
        assert(c.x==960 and c.y==600)
        W.click("shop_buy",c,{id="01",level=1,cost=3,essence=8},function()
           if W.frame>=20 then return {id="01",level=2,essence=5}end
        end)
        for i=1,19 do step()end
        assert(#events==3 and W.pending)
        assert(not pcall(W.click,"duplicate",c,{},function()end))
        step()
        W.issue("place",{from=c,to={x=71,y=319}},{id=2,x=24,y=100},
            function()return {id=2,x=24,y=100}end)
        for i=1,7 do step()end
        W.issue("key",{key="space"},{},function()return {ready=true}end)
        for i=1,3 do step()end
        assert(W.accepted==3 and not W.pending and #events==12)
        W.finish("operator")
        """)
        events, result, options = self.journal()
        checks = receipts.verify(events, result, options)
        self.assertEqual(checks["actions"], 3)
        event = next(e for e in events if e["kind"] == "accepted")
        event["data"]["receipt"]["essence"] = 4
        with self.assertRaisesRegex(ValueError, "purchase"):
            receipts.verify(events, result, options)

    def test_no_button_requests_in_combat(self):
        self.vm.execute("""
        local p={x=420,y=340}
        assert(not pcall(W.click,"speed",p,{},function()end))
        W.inBattle=1
        assert(not pcall(W.click,"shop_open",p,{},function()end))
        W.inBattle=nil
        W.b={mode="battle"}
        assert(not pcall(W.click,"shop_open",p,{},function()end))
        assert(not W.pending and #events==0)
        W.finish("operator")
        """)
        result = receipts.verify(*self.journal())
        self.assertEqual(result["actions"], 0)

    def test_timeout_does_not_repeat(self):
        self.vm.execute("""
        W.issue("core_reroll",{from={x=1,y=1},button=2},{},function()end,nil,.2)
        for i=1,30 do local ok,why=pcall(step);if not ok then W.failed(why);break end end
        assert(done and #events==3)
        """)
        result = receipts.verify(*self.journal())
        self.assertEqual((result["actions"], result["reason"]), (0, "blocked"))

    def test_operator_stop_during_drag(self):
        self.vm.execute("""
        W.issue("place",{from={x=10,y=10},to={x=120,y=180}},{},function()end)
        step();step();W.frame=W.frame+1;W.finish("operator")
        assert(events[4][1]=="mousereleased"and #events==4)
        """)
        result = receipts.verify(*self.journal())
        self.assertEqual((result["actions"], result["reason"]), (0, "operator"))

    def test_stale_state_and_invalid_inputs(self):
        self.vm.execute("""
        local function attempt(p)return W.click("offer",p,{},function()end,function()return false end)end
        assert(not pcall(attempt,{x=-1,y=2}))
        assert(not pcall(attempt,{x=1920,y=100}))
        W.inspect=true
        assert(not pcall(attempt,{x=10,y=10}))
        W.inspect=false
        attempt({x=10,y=10})
        local ok,why=pcall(step)
        assert(not ok and #events==1 and events[1][1]=="mousemoved")
        W.failed(why)
        """)
        self.assertEqual(receipts.verify(*self.journal())["reason"], "blocked")

    def test_guard_change(self):
        self.vm.execute("""
        assert(not love.filesystem.setIdentity("Slotbound"))
        love.filesystem.write=function()return true end
        assert(not pcall(W.check))
        """)

    def test_breaks_on_missing_release(self):
        self.vm.execute("""
        W.click("shop_open",{x=80,y=100},{open=true},function()return {open=true}end)
        step();step();step();W.finish("operator")
        """)
        events, result, options = self.journal()
        event = next(e for e in events if e["data"].get("event") == "mousereleased")
        event["data"]["event"] = "mousepressed"
        with self.assertRaisesRegex(ValueError, "Input differs"):
            receipts.verify(events, result, options)
