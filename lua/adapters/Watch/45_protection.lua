-- Treat lock state as an observation. A changed unit never inherits a
-- previous object's permission to unlock, even if its row looks identical.
do
local owned=setmetatable({},{__mode="k"})
-- Check the selected ID independently of the donor ranking. An old
-- reserve request is never authority to consume a current main unit.
function W.checkDonor(team,choice,reserve)
   local id=assert(choice.victim)
   local role=team.keep[id]
   local hero=team.hero
   local primary=hero and hero.id==id and (team.late or hero.grade=="prism"and hero.symbol=="W")
   assert(not primary and not (team.seraph and team.seraph.id==id)
          and not (team.protected and team.protected[id]),"Cannot absorb a protected fighter")
   if choice.reason=="reserve"then
      assert(reserve==id,"Wrong reserve donor")
   end
   if team.late and role then
      assert(role=="seal"and choice.reason=="reserve","Cannot absorb a retained teammate")
   end
end
function W.ownedLocks()
   local ids={}
   for _,u in ipairs(W.b.rosterUnits)do
      if owned[u]then
         assert(u.absorbLocked==true and not u.isShadowMinion,"Lost owned lock")
         ids[#ids+1]=W.id(u)
      end
   end
   return ids
end
function W.bindLocks(ids,raw)
   assert(W.resumed and not W.started and not next(owned),"Locks already restored")
   for _,id in ipairs(ids)do
      local u=raw[id]
      assert(u and not u.isShadowMinion and u.absorbLocked==true and not owned[u],"Missing saved lock")
      owned[u]=true
   end
end

-- Older private sessions may have protected a future donor. Never add
-- a lock, and only release a lock this exact save declared as its own.
function W.unlockDonor(u)
   if u.absorbLocked~=true then return false end
   assert(owned[u]and W.resumed and not u.isShadowMinion,"Selected donor has an external lock")
   local b,id=W.b,W.id(u)
   local api=W.lockPanel
   local row=W.find(u)
   assert(row and row.group=="unit"and api.available(),"Cannot release selected donor")
   local prior,n={},#b.rosterUnits
   for _,member in ipairs(b.rosterUnits)do prior[member]=member.absorbLocked==true end
   assert(prior[u],"Missing saved donor")
   local function unchanged()
      if #b.rosterUnits~=n then return false end
      local seen={}
      for _,member in ipairs(b.rosterUnits)do
         if prior[member]==nil or seen[member]or member~=u and prior[member]~=(member.absorbLocked==true)then
            return false
         end
         seen[member]=true
      end
      return seen[u]and W.knownId(u)==id and not u.isShadowMinion
   end
   local function guard()
      return unchanged()and u.absorbLocked==true and not b.imprintModal and not b.classSelect
         and not b.awakeningModal and b.mode=="spin"and b.absorbMode
   end
   local function ready()
      local p=W.pending
      if not p.preview then return true end
      assert(p.preview==u,"Changed protection preview")
      local target=api.button(u)
      if not target then p.focus=nil;return false end
      if not p.focus then
         p.focus=true;p.delay=W.pacing.dragStep
         if W.pointer then W.pointAt(p,target,"focus")end
         return false
      end
      return true
   end
   W.present("unlock saved donor")
   return W.issue("absorb_lock","panel_lock",{id=id,enabled=false,before=true,count=n},function()
      assert(unchanged(),"Changed roster or wrong lock")
      if u.absorbLocked==true then return end
      owned[u]=nil
      return {id=id,locked=false,count=n}
   end,guard,5,ready)
end
end

-- Open one native unit panel, then use its visible lock badge. A cue has
-- no effect on the OS pointer or on the next physical hover.
do
local api={}
W.lockPanel=api
local function panel()return package.loaded["src.ui.imprint"]end
local preview
function api.available()
   local p=panel()
   return not preview and p and type(p.draw)=="function"and type(p.panelPadTargets)=="function"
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

end
