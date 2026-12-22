"""Check player input at the LÖVE event boundary, separately from the controller driver."""
import os
import unittest
from pathlib import Path

from autobound.core.luajit import LIBRARY, LuaState
from autobound.workspace import source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Observer(unittest.TestCase):
    def setUp(self):
        self.vm = self.enterContext(LuaState(DLL))
        self.vm.execute("""
        W={muted={},inBattle=3,b={mode="battle"}}
        ui={};lastLayout={right={}}
        Controller={keyAction=function(k)return k=="tab"and "fastforward"or "spin"end}
        W.surface=function()return context or "battle"end
        W.find=function(id)assert(id=="fastforward");return not hidden end
        function toVirtual(x,y)return (x-440)/4,y/4 end
        function __slotHitTestBattleFastForwardButton(box,x,y)
           assert(box==lastLayout.right)
           return x==565 and y==72
        end
        seen={}
        H={}
        for _,key in ipairs({"mousepressed","mousereleased","mousemoved","wheelmoved","touchpressed",
            "touchreleased","touchmoved","keypressed","keyreleased","gamepadpressed","gamepadreleased",
            "gamepadaxis","joystickpressed","joystickreleased","joystickaxis","joystickhat","quit",
            "focus","textinput","textedited","resize"})do
           H[key]=function(...)seen[#seen+1]=key;return ... end
        end
        love={handlers=H}
        X,Y=2700,288
        """)
        self.vm.execute(source_file("Watch/04_input.lua").read_text(encoding="utf8"))
        self.vm.execute("W.filterInput(function(t,k,fn)t[k]=fn end)")

    def test_exact_button_only_during_the_active_battle(self):
        self.vm.execute("""
        H.mousepressed(X,Y,2,false)
        H.mousepressed(X,Y,1,true)
        H.mousepressed(X-4,Y,1,false)
        H.mousereleased(X,Y,1,false)
        for _,field in ipairs({"pending","done"})do
           W[field]=true;H.mousepressed(X,Y,1,false);W[field]=nil
        end
        hidden=true;H.mousepressed(X,Y,1,false);hidden=false
        context="modal";H.mousepressed(X,Y,1,false);context=nil
        W.b.mode="spin";H.mousepressed(X,Y,1,false);W.b.mode="battle"
        assert(#seen==0)
        local x,y,b,t,n=H.mousepressed(X,Y,1,false,1)
        assert(x==X and y==Y and b==1 and t==false and n==1)
        H.mousereleased(X,Y,1,false,1)
        assert(table.concat(seen,",")=="mousepressed,mousereleased")
        """)

    def test_orphan_releases_and_drags_cannot_cross_screens(self):
        self.vm.execute("""
        H.mousepressed(X,Y,1,false)
        H.mousereleased(X+250,Y,1,false)
        H.mousereleased(X,Y,1,false)
        H.mousepressed(X,Y,1,false)
        H.keypressed("tab","tab",false)
        W.inBattle=4
        H.mousereleased(X,Y,1,false)
        H.keyreleased("tab","tab")
        assert(table.concat(seen,",")=="mousepressed,mousepressed,keypressed")
        """)

    def test_missing_layout_ignores_input_during_resize(self):
        self.vm.execute("""
        toVirtual=function()error("Resizing")end
        H.mousepressed(X,Y,1,false)
        H.mousereleased(X,Y,1,false)
        Controller.keyAction=nil
        H.keypressed("space","space",false)
        assert(#seen==0)
        assert(W.muted.input==2)
        """)

    def test_speed_shortcut_and_window_controls(self):
        self.vm.execute("""
        H.keypressed("space","space",false);H.keyreleased("space","space")
        H.keypressed("tab","tab",false);H.keypressed("tab","tab",true);H.keyreleased("tab","tab")
        W.inBattle=nil;H.keypressed("tab","tab",false);H.keyreleased("tab","tab")
        H.keypressed("f8","f8",false)
        assert(W.stopKey)
        assert(table.concat(seen,",")=="keypressed,keyreleased")
        seen={}
        for k,fn in pairs(H)do if not k:find("mouse")and not k:find("key")then fn()end end
        H.mousemoved(X,Y)
        table.sort(seen)
        assert(table.concat(seen,",")=="focus,mousemoved,quit,resize")
        """)
