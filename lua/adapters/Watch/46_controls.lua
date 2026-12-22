-- Open one native unit panel, then use its visible lock badge. A cue has
-- no effect on the OS pointer or on the next physical hover.
do
local api={lockSeconds=.65}
W.bulkInput=api
local function panel()return package.loaded["src.ui.imprint"]end
local preview,down,held
function api.available()
   local p=panel()
   return not preview and not held and p and type(p.draw)=="function"and type(p.panelPadTargets)=="function"
      and type(p.absorbLockHitTest)=="function"and type(Controller.clickAt)=="function"
end
function api.open(u)
   local p=panel()
   assert(api.available()and W.b.absorbMode and not W.b.imprintModal and not u.isShadowMinion,
          "Protection panel unavailable")
   local draw=p.draw
   local function focus(scene,actor,options)
      if scene==ui and options and not options.modal and W.b.absorbMode and not W.b.imprintModal then
         local view=Expedition.transfer.copy(options)
         view.active=true
         view.absorbLockUnit=u
         return draw(scene,u,view)
      end
      return draw(scene,actor,options)
   end
   preview={panel=p,draw=draw,focus=focus,unit=u}
   p.draw=focus
end
function api.close()
   if not preview then return end
   local current=preview
   preview=nil
   assert(current.panel.draw==current.focus,"Protection panel changed")
   current.panel.draw=current.draw
end
function api.button(u)
   local p=panel()
   if not preview or preview.panel~=p or preview.unit~=u or p.draw~=preview.focus
      or p._absorbLockUnit~=u or p._absorbLockDisplayUnit~=u then return end
   local r=p._absorbLockRect
   if not r or r.x<0 or r.y<0 or r.x+r.w>ui.virtual.W or r.y+r.h>ui.virtual.H then return end
   local badge
   p.panelPadTargets(function(target)
      if type(target)=="table"and target.id=="panel_lock"then
         assert(not badge,"Ambiguous lock badge")
         badge=target
      end
   end)
   if badge and W.find("panel_lock",{badge})and p.absorbLockHitTest(r.x+r.w*.5,r.y+r.h*.5)==u then return r end
end
function api.activate(u,x,y)
   assert(api.button(u)and panel().absorbLockHitTest(x,y)==u,"Lock points at a different unit")
   Controller.clickAt(x,y)
end

-- The game's modal shortcut starts one pad hold. Only the matching pad
-- action stays down while its own timer and unit removal loop run.
function api.canHold()
   local p=panel()
   return not preview and not held and not W.b._absorbHold and p and type(p.modalHitTest)=="function"
      and type(p.boardShortcut)=="function"and type(Controller.padHeld)=="function"
end
function api.press(x,y,run)
   local b=W.b
   assert(api.canHold()and b.absorbMode and b.imprintModal,"Hold unavailable")
   local hit=panel().modalHitTest(x,y)
   assert(hit and hit.kind=="absorbAll","Wrong hold badge")
   local host=b.imprintModal.absorber
   down=Controller.padHeld
   held=function(action)
      if action=="absorb"and W.pending and W.pending.holding and not W.done and b==W.b
         and b._absorbHold and b._absorbHold.absorber==host then return true end
      return down(action)
   end
   Controller.padHeld=held
   run("absorb")
   local active=b._absorbHold
   assert(active and active.byPad and active.absorber==host and active.taken==0,"Native hold did not start")
end
function api.release()
   if not held then return end
   assert(Controller.padHeld==held,"Hold control changed")
   Controller.padHeld=down
   held=nil;down=nil
end
function api.finished()
   assert(held and Controller.padHeld==held,"Hold input lost")
   if W.b._absorbHold then return false end
   if W.b.imprintModal then return false end
   api.release()
   return true
end
end
