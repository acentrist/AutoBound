"""Drive the screen adapter in LuaJIT. Recheck context and delivery before validating any receipt."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from autobound.core.records import load, read_lines
from autobound.core.luajit import LIBRARY, LuaState, lua_value
from autobound.watch import assemble, receipts
from autobound.watch.controls import ROUTES
from tests.watch import replay

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Input(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.vm = self.enterContext(LuaState(DLL))
        self.options = dict(waves=1, build=assemble.BUILD, inspect=False, trace=False)
        pre = "Watch=" + lua_value(self.options) + "\n"
        pre += "Watch.routes=" + lua_value(ROUTES) + "\n"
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
           event={push=forbidden,quit=function()done=true end}}
        ui={virtual={W=640,H=360}}
        context="game"
        icons={{id="section_shop",x=600,y=218,w=40,h=32},{id="fastforward",x=60,y=160,w=20,h=20}}
        Controller={bridge={detect=function()return context end,targets=function()return icons end},
           runAction=function(id)events[#events+1]=id end,clickAt=function(x,y)events[#events+1]={x,y}end}
        """
        files = [path.read_text(encoding="utf8") for _, path in replay.platform()]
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

    def test_live_readers_do_not_require_reopening_streams(self):
        self.vm.execute("""
        W.status("live",true)
        local open=io.open
        io.open=function(path,...)
           if path==W.root.."watch.jsonl"or path==W.root.."progress.txt"then
              return nil,"reader denied a new writer"
           end
           return open(path,...)
        end
        W.record("state",{ready=true})
        W.status("ready",true)
        """)
        events = list(read_lines(self.path / "watch.jsonl"))
        self.assertEqual(events[-1]["data"], {"ready": True})
        self.assertIn(" | ready | ", (self.path / "progress.txt").read_text().splitlines()[-1])
        self.vm.execute('W.finish("operator");assert(done)')
        self.assertEqual(receipts.verify(*self.journal())["reason"], "operator")

    @unittest.skipUnless(os.name == "nt" and shutil.which("pwsh"), "Windows sharing semantics")
    def test_windows_exclusive_reader_cannot_block_the_active_writer(self):
        self.vm.execute('W.status("ready",true)')
        script = """
        $ErrorActionPreference = 'Stop'
        foreach ($name in 'watch.jsonl', 'progress.txt') {
            $path = Join-Path (Get-Location) $name
            try {
                [IO.File]::OpenText($path).Dispose()
                throw 'The active writer was not held'
            } catch [IO.IOException] {
                if (($_.Exception.HResult -band 65535) -ne 32) { throw }
            }
            $reader = [IO.File]::Open($path, 'Open', 'Read', 'ReadWrite')
            try { if ($reader.Length -le 0) { throw 'Empty live file' } }
            finally { $reader.Dispose() }
        }
        """
        subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", script], cwd=self.path,
                       creationflags=subprocess.CREATE_NO_WINDOW, timeout=20, check=True)
        self.vm.execute('W.record("state",{ready=true});W.status("live",true);W.finish("operator")')
        self.assertEqual(receipts.verify(*self.journal())["reason"], "operator")
        for name in ("watch.jsonl", "progress.txt"):
            (self.path / name).rename(self.path / (name + ".closed"))

    def test_open_then_delayed_purchase(self):
        self.vm.execute("""
        W.issue("shop_open","section_shop",{open=true},function()
           if ui._shopMode then return {open=true}end
        end)
        for i=1,14 do step()end
        assert(events[1]=="shop"and #events==1 and W.pending)
        ui._shopMode=true;step()
        icons={{id="shop_sell1",x=160,y=180,w=40,h=80}}
        W.issue("shop_buy","shop_sell1",{id="01",pos=1,level=1,cost=3,essence=8},function()
           if W.frame>=40 then return {id="01",level=2,essence=5}end
        end)
        icons[1].x=220
        for i=1,24 do step()end
        assert(#events==2 and events[2][1]==240 and events[2][2]==220 and W.pending)
        assert(not pcall(W.issue,"shop_buy","shop_sell1",{},function()end))
        step()
        assert(W.accepted==2 and not W.pending)
        W.finish("operator")
        """)
        events, result, options = self.journal()
        checks = receipts.verify(events, result, options)
        self.assertEqual(checks["shop_essence"], 3)
        event = next(e for e in events if e["kind"] == "accepted" and e["data"]["name"] == "shop_buy")
        event["data"]["receipt"]["essence"] = 4
        with self.assertRaisesRegex(ValueError, "purchase"):
            receipts.verify(events, result, options)

    def test_sliding_button_waits_for_visibility_with_or_without_pointer(self):
        self.vm.execute("""
        context="modal"
        for _,pointer in ipairs({true,false})do
           W.pointer=pointer
           local id="imprint_convert_1"
           icons={{id=id,x=-150,y=140,w=32,h=28}}
           local n=#events
           W.issue("intake",id,{receiverName="Seraph",effect="convert"},
                   function()return {id=1,level=2}end)
           for i=1,30 do step()end
           assert(#events==n and W.pending.sliding)
           icons[1].x=100
           for i=1,4 do step()end
           assert(#events==n and not W.pending.sliding)
           icons[1].x=170
           for i=1,6 do step()end
           assert(#events==n+1 and events[n+1][1]==186 and not W.pending)
        end
        W.finish("operator")
        """)

    def test_no_button_requests_in_combat(self):
        self.vm.execute("""
        assert(not pcall(W.issue,"speed","fastforward",{},function()end))
        assert(not pcall(W.issue,"shop_open","fastforward",{},function()end))
        W.inBattle=1
        assert(not pcall(W.issue,"shop_open","section_shop",{},function()end))
        W.inBattle=nil
        W.b={mode="battle"}
        assert(not pcall(W.issue,"shop_open","section_shop",{},function()end))
        assert(not W.pending and #events==0)
        W.finish("operator")
        """)
        self.assertEqual(receipts.verify(*self.journal())["actions"], 0)

    def test_timeout_does_not_repeat(self):
        self.vm.execute("""
        W.issue("shop_open","section_shop",{open=true},function()end,nil,.3)
        for i=1,30 do local ok,why=pcall(step);if not ok then W.failed(why);break end end
        assert(done and #events==1)
        """)
        result = receipts.verify(*self.journal())
        self.assertEqual((result["actions"], result["reason"]), (0, "blocked"))
        state = load(self.path / "blocked.json")
        self.assertEqual((state["screen"], state["pending"]["name"]), ("field", "shop_open"))
        self.assertIn("section_shop", state["controls"])
        self.assertGreater(state["pending"]["delivered"], state["pending"]["issued"])

    def test_transient_hidden_button_and_late_receipt_use_one_input(self):
        self.vm.execute("""
        W.issue("shop_open","section_shop",{open=true},function()
           if ui._shopMode then return {open=true}end
        end)
        icons[1].disabled=true
        for i=1,20 do step()end
        assert(#events==0 and W.pending and not W.pending.up)
        icons[1].disabled=false
        step()
        assert(#events==1 and W.pending.up)
        clock=clock+15
        ui._shopMode=true
        step()
        assert(#events==1 and W.accepted==1 and not W.pending)
        W.finish("operator")
        """)
        self.assertEqual(receipts.verify(*self.journal())["transactions"], {"shop_open": 1})

    def test_reveal_wait_does_not_use_up_next_screen_deadline(self):
        self.vm.execute("""
        W.wait("reel payout",60)
        clock=clock+25
        W.wait("field controls")
        clock=clock+1
        W.wait("field controls")
        clock=clock+18
        assert(not pcall(W.wait,"field controls"))
        W.finish("operator")
        """)

    def test_timeout_before_delivery_is_distinct(self):
        self.vm.execute("""
        W.issue("shop_open","section_shop",{open=true},function()end,nil,.3,function()return false end)
        for i=1,30 do local ok,why=pcall(step);if not ok then W.failed(why);break end end
        assert(done and #events==0)
        """)
        result = receipts.verify(*self.journal())
        self.assertIn("Not ready for shop_open", result["detail"])
        self.assertNotIn("delivered", load(self.path / "blocked.json")["pending"])

    def test_operator_stop_before_delivery(self):
        self.vm.execute("""
        W.issue("shop_open","section_shop",{open=true},function()end)
        step();step();W.frame=W.frame+1;W.finish("operator")
        assert(#events==0)
        """)
        result = receipts.verify(*self.journal())
        self.assertEqual((result["actions"], result["reason"]), (0, "operator"))

    def test_stale_state_and_invalid_inputs(self):
        self.vm.execute("""
        local function attempt()return W.issue("shop_open","section_shop",{open=true},function()end)end
        assert(not pcall(W.issue,"unrecognized","shop_sell1",{},function()end))
        W.inspect=true
        assert(not pcall(attempt))
        W.inspect=false
        W.issue("shop_buy","shop_sell1",{},function()end)
        assert(not W.pending)
        attempt()
        context="modal"
        for i=1,20 do local ok,why=pcall(step);if not ok then W.failed(why);break end end
        assert(done and #events==0)
        """)
        self.assertEqual(receipts.verify(*self.journal())["reason"], "blocked")

    def test_guard_change(self):
        self.vm.execute("""
        assert(not love.filesystem.setIdentity("Slotbound"))
        love.filesystem.write=function()return true end
        assert(not pcall(W.check))
        """)

    def test_breaks_on_different_delivery(self):
        self.vm.execute("""
        W.issue("shop_open","section_shop",{open=true},function()return {open=true}end)
        for i=1,20 do step()end
        W.finish("operator")
        """)
        events, result, options = self.journal()
        event = next(e for e in events if e["kind"] == "delivery")
        event["data"]["control"]["id"] = "fastforward"
        with self.assertRaisesRegex(ValueError, "Delivery differs"):
            receipts.verify(events, result, options)
