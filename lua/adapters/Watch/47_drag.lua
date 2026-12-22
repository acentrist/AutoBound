-- Use the selected roster object throughout lift, overlap and release.
do
local function resolve(id)
   for _,u in ipairs(W.b.rosterUnits)do if W.id(u)==id then return u end end
   error("Missing selected unit")
end
local function move(u,x,y)
   -- The native drop handler reads the selected object's world position.
   -- Never route via sprite hit boxes or move a bystander to force a match.
   u.x,u.y=x,y
end
-- Two sprites may overlap even when their anchors are well separated.
-- Ask the game's target picker which unit would receive the drop. The
-- native aim persists that choice until dropRoster consumes it.
local function aim(b,donor,host,p)
   local targeting=assert(package.loaded["src.game.combat"].absorb_target)
   local sym=assert(b.rosterSymbols[donor.index]or donor.sym)
   local other=assert(b.rosterSymbols[host.index]or host.sym)
   local trace={victim=W.id(donor),receiver=W.id(host),donor=sym,host=other,
                x=host.x,y=host.y,contacts=0}
   local function focus(x,y)
      local hit=targeting.pick(b,donor,sym,x,y)
      if not hit or not rawequal(hit.ref,host)then
         if hit and hit.ref then trace.other=W.knownId(hit.ref)end
         return false
      end
      local selected=targeting.aim(b,donor,sym,x,y)
      return selected and rawequal(selected.ref,host)
   end
   local function near(check,step,limit)
      for d=step,limit,step do
         if check(0,-d)or check(0,d)or check(-d,0)or check(d,0)
            or check(-d,-d)or check(d,-d)or check(-d,d)or check(d,d)then return true end
      end
   end
   local function point(dx,dy)
      local x,y=host.x+dx,host.y+dy
      return b:rosterSpriteHit(host,other,x,y)and focus(x,y)
   end
   local function overlap(dx,dy)
      -- The game filters for touching sprites *before* using the aim point.
      -- Changing the pointer alone cannot fix disjoint opaque pixels.
      local x,y=host.x+dx,host.y+dy
      if dx~=0 or dy~=0 then x,y=b:clampToRosterArea(x,y)end
      move(donor,x,y)
      if not b:areRosterSpritesTouching(donor,sym,host,other)then return false end
      trace.contacts=trace.contacts+1
      if not focus(host.x,host.y)and not near(point,2,20)then return false end
      p.dx,p.dy=x-host.x,y-host.y
      return true
   end
   if overlap(p.dx or 0,p.dy or 0)then return true end
   if near(overlap,4,16)then
      trace.dx,trace.dy=p.dx,p.dy
      W.record("state",{overlap=trace})
      return true
   end
   move(donor,host.x,host.y)
   p.unmatched=trace
   return false
end
function W.release()
   local p=W.pending
   if p and p.preview then
      pcall(W.lockPanel.close)
      p.preview=nil
   end
   if p and p.held then
      move(p.held,p.originX,p.originY)
      W.b:setRosterHeld(p.held,false)
      p.held=nil
   end
end
function W.moveUnit(p)
   local b,v=W.b,p.info
   local u=resolve(v.victim or v.id)
   if not p.held then
      local controls=W.targets()
      local function visible(unit)
         local target=W.find(unit,controls)
         assert(target and target.group=="unit","Selected roster unit unavailable")
      end
      visible(u)
      if v.receiver then visible(resolve(v.receiver))end
      assert(not u._held,"Already holding a unit")
      p.held,p.originX,p.originY=u,u.x,u.y
      b:setRosterHeld(u,true)
      b:beginRosterLift(u)
      p.move="lift";p.delay=W.pacing.dragStep
      return "lift",false
   end
   assert(p.held==u,"Held unit changed")
   assert(u._held~=false,"Roster hold lost")
   if v.receiver then
      if not aim(b,u,resolve(v.receiver),p)then
         -- Let a landing or idle animation advance. Never release onto a
         -- different unit or count another lift while waiting for a match.
         p.misses=(p.misses or 0)+1
         if p.misses>=5 then return W.returnDonor(p,resolve(v.receiver))end
         p.delay=.12
         return
      end
      p.unmatched=nil
   else
      move(u,b:clampToRosterArea(v.x,v.y))
   end
   if p.move=="lift"then
      p.move="overlap";p.delay=W.pacing.dragStep
      return "move",false
   end
   b:dropRoster(u)
   p.held=nil
   return "drop",true
end
end
