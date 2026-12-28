"""Drive the screen adapter in LuaJIT. Recheck context and delivery before validating any receipt."""
import unittest

from autobound.core.luajit import LuaState
from tests.watch import fixture
from tests.watch.validation import receipts


@unittest.skipUnless(fixture.DLL.is_file(), "Requires LuaJIT")
class Input(unittest.TestCase):
    def setUp(self):
        self.vm = self.enterContext(LuaState(fixture.DLL))
        self.options = fixture.start(self.vm, waves=1)
        self.vm.execute("""
        clock=0;events={};phase="menu"
        love.timer.getTime=function()return clock end
        W=TestWatch
        W.start=0
        love.run()
        ui={virtual={W=640,H=360}}
        context="game"
        icons={{id="section_shop",x=600,y=218,w=40,h=32},{id="fastforward",x=60,y=160,w=20,h=20}}
        Controller={bridge={detect=function()return context end,targets=function()return icons end},
           runAction=function(id)events[#events+1]=id end,clickAt=function(x,y)events[#events+1]={x,y}end}
        W.wave=1;W.hp=7
        W.record("start",{wave=0,stage=1,empty=true,endless=true,hp=7,machine="nudge",slots=8})
        function step()
           clock=clock+1/60;W.frame=W.frame+1;W.check();W.poll()
        end
        """)

    def journal(self):
        trace = self.vm.read_json("readTrace", None)
        self.failure = trace["failure"]
        return trace["events"], trace["result"], self.options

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

    def test_sliding_button_waits_for_visibility(self):
        self.vm.execute("""
        context="modal"
        local id="imprint_convert_1"
        icons={{id=id,x=-150,y=140,w=32,h=28}}
        W.issue("intake",id,{receiverName="Seraph",effect="convert"},
                function()return {id=1,level=2}end)
        for i=1,30 do step()end
        assert(#events==0 and W.pending)
        icons[1].x=170
        for i=1,12 do step()end
        assert(#events==1 and events[1][1]==186 and not W.pending)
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
        assert(W.done and #events==1)
        """)
        result = receipts.verify(*self.journal())
        self.assertEqual((result["actions"], result["reason"]), (0, "blocked"))
        state = self.failure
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
        assert(W.done and #events==0)
        """)
        result = receipts.verify(*self.journal())
        self.assertIn("Not ready for shop_open", result["detail"])
        self.assertNotIn("delivered", self.failure["pending"])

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
        W.manual=true
        assert(not pcall(attempt))
        W.manual=false
        W.issue("shop_buy","shop_sell1",{},function()end)
        assert(not W.pending)
        attempt()
        context="modal"
        for i=1,20 do local ok,why=pcall(step);if not ok then W.failed(why);break end end
        assert(W.done and #events==0)
        """)
        self.assertEqual(receipts.verify(*self.journal())["reason"], "blocked")

    def test_input_handler_change_blocks_delivery(self):
        self.vm.execute("""
        W.issue("shop_open","section_shop",{open=true},function()end)
        love.handlers.mousepressed=function()end
        assert(not pcall(W.check))
        assert(#events==0)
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
