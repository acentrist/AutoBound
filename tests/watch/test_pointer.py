"""The visible pointer is a rendering effect. It cannot dispatch controls."""
import os
import unittest
from pathlib import Path

from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.watch import assemble
from autobound.workspace import source_file


DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Pointer(unittest.TestCase):
    def setUp(self):
        self.lua = self.enterContext(Lua(DLL))
        self.lua.execute("""
        now=0
        W={pointer=true, time=function()return now end, knownId=function(u)return u.id end}
        ui={virtual={W=640,H=360}}
        width,height,zoom,ox,oy=3440,1440,4,440,0
        function toVirtual(x,y)return (x-ox)/zoom,(y-oy)/zoom end
        local function noop()end
        depth=0;cursorImage={}
        g={
           getDimensions=function()return width,height end,
           push=function(which)assert(which=="all");depth=depth+1;saved=canvas end,
           pop=function()depth=depth-1;canvas=saved end,
           translate=function(x,y)mx=x;my=y end,scale=function(s)size=s end,setColor=noop,
           origin=noop,setScissor=noop,setLineWidth=noop,
           circle=function(_,_,_,r)radius=r end,polygon=function()arrow=true end,
           getCanvas=function()return canvas end,
           setCanvas=function(value)canvas=value end,
           draw=function(texture,...)
              if texture==cursorImage then native={...};calls=calls+1;onCanvas=canvas
              else assert(texture=="scene"and select("#",...)==0)end
           end
        }
        love={graphics=g}
        function draw()
           g.draw("scene")
           if cursorImage then g.draw(cursorImage,300,400,0,2,2)end
        end
        function render(t)
           mx=nil;my=nil;arrow=nil;native=nil;radius=nil;size=nil;calls=0
           now=t
           local original=g.draw
           W.drawWithPointer(draw)
           assert(g.draw==original and depth==0)
        end
        function request(method,v)
           return {id=4,control={via=method},info=v or {}}
        end
        function at(x,y)assert(mx==ox+zoom*x and my==oy+zoom*y)end
        """)
        self.lua.execute(source_file("Watch/05_pointer.lua").read_text(encoding="utf8"))

    def test_ultrawide_spin_target_click_and_resize(self):
        self.lua.execute("""
        local spin={id="spin",x=156,y=119,w=42,h=98}
        local p=request("action")
        W.pointAt(p,spin)
        render(0);at(320,180)
        render(.07);at(248.5,156.5)
        render(.15);at(177,133);assert(native and not arrow and size==4)
        W.pointAt(p,spin,"activate")
        render(.19);at(177,133);assert(radius>2)
        width,height,zoom,ox,oy=1280,1024,2,0,152
        render(.23);at(177,133);assert(size==2)
        render(1.62);at(177,133);assert(not radius and W.pointerStats.errors==0)
        """)

    def test_renders_only_the_cursor_and_restores_on_native_failure(self):
        self.lua.execute("""
        cursorImage={}
        W.pointAt(request("target"),{fx=235,fy=219})
        render(.2)
        at(235,219);assert(calls==1 and not arrow and W.pointerStats.native==1)
        canvas=true;render(.25)
        at(235,219);assert(calls==1 and not onCanvas and canvas and not arrow)
        canvas=nil
        local original=g.draw
        local ok,why=pcall(W.drawWithPointer,function()error("scene error")end)
        assert(not ok and why:find("scene error")and g.draw==original)
        """)

    def test_uses_loaded_image_when_slotbound_omits_the_cursor_pass(self):
        self.lua.execute("""
        cursorImage={}
        ui.cursor={hotspotX=4,hotspotY=0}
        draw=function()g.draw("scene")end
        local p=request("target")
        W.pointAt(p,{fx=206,fy=219})
        render(.2);at(206,219)
        assert(native[1]==-4 and native[2]==0 and not arrow and W.pointerStats.sprite==1)
        W.inspectUntil=1;render(.3);assert(not native and not arrow)
        W.inspectUntil=nil
        g.draw=function(t)if t==cursorImage then error("Image released")end end
        render(.4);assert(not native and not arrow and W.pointerStats.errors==1)
        """)

    def test_same_image_and_hotspot_across_focus_changes_and_multiple_passes(self):
        self.lua.execute("""
        cursorImage={};cursorHotspotX=4;cursorHotspotY=1
        W.pointAt(request("target"),{fx=235,fy=219})
        render(.2)
        local function verify()
           at(235,219)
           assert(size==4 and calls==1 and not arrow and not onCanvas)
           assert(native[1]==-4 and native[2]==-1)
        end
        verify()
        draw=function()
           canvas=true
           g.draw(cursorImage,0,0,0,2,2,4,1)
           canvas=nil
           g.draw("scene")
           g.draw(cursorImage,{transform=true})
        end
        render(.3);verify()
        draw=function()g.draw("scene")end
        render(.4);verify()
        assert(W.pointerStats.sprite==1 and W.pointerStats.native==2)
        cursorImage=nil;render(.5)
        assert(not native and not arrow and calls==0)
        cursorImage={};render(.6);verify()
        """)

    def test_lock_follows_the_actor_then_the_rendered_badge(self):
        self.lua.execute("""
        local p=request("lock",{id=9})
        local badge={x=70,y=104,w=18,h=16}
        W.pointAt(p,{fx=270,fy=188})
        render(.18);at(270,188)
        W.pointAt(p,badge,"focus")
        render(.24);at(174.5,150)
        render(.33);at(79,112)
        W.pointAt(p,badge,"activate")
        render(.34);at(79,112)
        assert(radius and W.pointerStats.errors==0 and W.pointerStats.targets==1)
        """)

    def test_roster_lift_and_drop_follow_unit_focus(self):
        self.lua.execute("""
        local a,b={id=1,x=282,y=206},{id=2,x=353,y=233}
        local list={{id=a,group="unit",fx=285,fy=224},{id=b,group="unit",fx=356,fy=251}}
        local p=request("roster",{victim=1,receiver=2})
        W.pointAt(p,list)
        render(.16);at(285,224)
        W.pointAt(p,list,"lift")
        render(.31);at(356,251)
        W.pointAt(p,{},"drop")
        render(.32);at(356,251);assert(radius)
        p=request("roster",{id=2,x=304,y=209})
        W.pointAt(p,list);render(.6);at(356,251)
        W.pointAt(p,{},"lift")
        render(.8);at(307,227)
        assert(a.x==282 and a.y==206 and b.x==353 and b.y==233)
        """)

    def test_sliding_imprint_control_is_resolved_when_it_enters_the_view(self):
        self.lua.execute("""
        local button={x=-367,y=92.6,w=32,h=36.8}
        local p=request("target")
        p.name="intake";p.delay=.48;p.control.id="imprint_insert_1";W.pending=p
        W.find=function(id)assert(id==p.control.id);return button end
        W.pointAt(p,button)
        render(.1);assert(not mx)
        p.delay=.24;render(.24);assert(not mx)
        button.x=168;render(.25);render(.43)
        at(184,111)
        W.pointAt(p,button,"activate");render(.5);assert(radius)
        assert(W.pointerStats.targets==1 and W.pointerStats.missing==0 and p.delay==.24)
        """)

    def test_timed_reel_and_symbol_use_the_displayed_grid(self):
        self.lua.execute("""
        lastLayout={grid={x=20,y=100,w=120,h=120}}
        W.pointAt(request("hammer",{col=3}),true)
        render(.16);at(120,160)
        W.grid=function()return "WWWDAAHSD"end
        W.pointAt(request("symbol",{target="H"}),lastLayout.grid)
        render(.34);at(40,200)
        assert(W.pointerStats.missing==0 and W.pointerStats.errors==0)
        """)

    def test_hovers_and_battles_belong_to_the_player(self):
        self.lua.execute("""
        moves=0
        local function noop()end
        love.handlers={mousepressed=noop,mousereleased=noop,keypressed=noop,keyreleased=noop,
          mousemoved=function(x,y)assert(x==700 and y==300);moves=moves+1 end}
        """)
        self.lua.execute(source_file("Watch/04_input.lua").read_text(encoding="utf8"))
        self.lua.execute("""
        W.filterInput(function(t,k,f)t[k]=f end)
        cursorImage={}
        W.pointAt(request("target"),{fx=131,fy=200})
        love.handlers.mousemoved(700,300,1,-2,false)
        render(.2)
        assert(moves==1 and native[1]==300 and native[2]==400 and not arrow)
        render(2.1);assert(native[1]~=300)
        W.inBattle=8;render(2.2);assert(native[1]==300 and not arrow)
        W.inBattle=nil;W.done=true;render(2.3);assert(native[1]==300 and not arrow)
        """)

    def test_missing_control_or_bad_projection_never_blocks_play(self):
        self.lua.execute("""
        W.pointAt(request("hammer",{col=1}),true)
        render(.2);assert(not arrow and W.pointerStats.missing==1)
        assert(W.pointerStats.skipped.hammer==1)
        W.pointAt(request("target"),{fx=100,fy=50})
        toVirtual=function()error("resizing")end
        render(.4);assert(not arrow)
        toVirtual=nil
        g.translate=function()error("unsupported drawing")end
        render(.6);assert(depth==0 and W.pointerStats.errors==1)
        """)
        self.assertFalse(assemble.compose(inspect=True)[1]["pointer"])
        self.assertFalse(assemble.compose(pointer=False)[1]["pointer"])
