-- Each command is tied to one screen and one native interaction. Check
-- the outcome again after a native update. A late receipt never resends a purchase.
do
-- Pacing in seconds. Transaction deadlines always use wall time.
local pacing={field=.08,shop=.08,stones=.08,modal=.12,intake=.095,menu=.18,menuSettle=.6,
              frameCap=.04,timeout=12,spinTimeout=90,dragStep=.06,reveal=2.2}
W.pacing=pacing
local function inputDelay(name,control)
   if W.fast or control.via=="hammer"then return 0 end
   if name=="intake"then return pacing.intake end
   return pacing[control.screen]or pacing.menu
end
function W.surface()
   local ctx=Controller.bridge.detect()
   if ctx~="game"then return ctx,ctx end
   if W.b and W.b.mode=="battle"then return "battle",ctx end
   if ui._shopMode and ui._stoneMode then return "transition",ctx end
   if ui._shopMode then return "shop",ctx end
   if ui._stoneMode then return "stones",ctx end
   return "field",ctx
end
function W.targets()
   local screen,ctx=W.surface()
   local list=Controller.bridge.targets(ctx)or {}
   return list,screen
end
function W.find(id,list)
   local found
   for _,v in ipairs(list or W.targets())do
      if v.id==id and not v.disabled and not v.locked and v.visible~=false and v.enabled~=false then
         assert(not found,"Ambiguous control "..tostring(id))
         found=v
      end
   end
   return found
end
local function locate(c,p)
   local screen,ctx=W.surface()
   if screen~=c.screen then return end
   if c.via=="native"then return true end
   if c.via=="hammer"then return slot.spin and slot.spin.active end
   if c.via=="symbol"then return ui._manualCoreTargetingKey and lastLayout and lastLayout.grid end
   local targets=Controller.bridge.targets(ctx)or {}
   if c.via=="roster"then
      -- A lifted unit leaves the controller list. When it was the only
      -- fighter, continue just this drag on the still-visible field.
      if p and p.name=="place"and p.held and #W.b.rosterUnits==1 then
         return p.held._held~=false and rawequal(W.b.rosterUnits[1],p.held)
            and W.id(p.held)==p.info.id and W.find("ready",targets)
      end
      for _,v in ipairs(targets)do if v.group=="unit"then return targets end end
      return
   end
   return W.find(c.id,targets)
end
local function center(r)
   return r.fx or r.x+r.w*.5,r.fy or r.y+r.h*.5
end
local function visible(r)
   local x,y=center(r)
   return x>=0 and x<ui.virtual.W and y>=0 and y<ui.virtual.H
end
local function point(r)
   assert(visible(r),"Control outside game view")
   return center(r)
end
local function deliver(p,r)
   local c=p.control
   if c.via=="native"then
      p.invoke()
   elseif c.via=="action"then
      Controller.runAction(c.command)
   elseif c.via=="hammer"then
      assert(slot:canHammerFateStop(p.info.col) and slot:requestHammerFateStop(p.info.col),"Hammer stop refused")
   elseif c.via=="symbol"then
      local i=assert(W.grid():find(p.info.target,1,true),"Missing symbol")-1
      Controller.clickAt(r.x+(i%3+.5)*r.w/3,r.y+(math.floor(i/3)+.5)*r.h/3)
   elseif c.via=="roster"then
      return W.moveUnit(p)
   else
      local x,y=point(r)
      if c.via=="favorite"then
         local machine=package.loaded["src.ui.flow"].machine_select
         machine.mousepressed(x,y,2)
         machine.mousereleased(x,y,2)
      elseif c.via=="inventory"then
         assert(handleManualCoreInventoryRightClick(x,y,2),"Equipped core declined")
      else
         assert(c.via=="target","Unknown control method")
         Controller.clickAt(x,y)
      end
   end
   return "activate",true
end
function W.issue(name,id,details,ack,guard,timeout,ready,invoke)
   W.check()
   assert(not W.inBattle and not (W.b and W.b.mode=="battle")and name~="speed","Combat input is disabled")
   assert(not W.done and not W.manual and not W.pending and type(ack)=="function","Input not permitted")
   if W.turn and W.turn.separate then W.checkSeparation(W.turn.separate,name,details)end
   assert(type(id)=="string"and id:match("^[%w_]+$")and not id:lower():find("fastforward"),"Invalid control")
   local route=assert(W.routes[name],"Unknown action "..name)
   local screen=route.screen
   local c={id=id,screen=screen,via=route.via,command=route.command}
   if W.fast and invoke then
      c.via="native";c.command=nil
      if name=="stone"then c.screen="field"end
   end
   local target=locate(c,{info=details,name=name})
   if not target then return W.wait(screen.." / "..id)end
   -- A resumed field can list all eight cores while their toolbar is
   -- still below the viewport. Do not aim or dispatch until it arrives.
   local icon=screen=="field"and id:match("^core(%d+)$")
   if icon then
      assert(not icon:match("^0")and tonumber(icon)<=Expedition.menus.coreSlots,"Invalid equipped core ID")
   end
   if icon and not visible(target)then return W.wait("equipped core in view")end
   local now=W.time()
   -- Both panels publish their controls while sliding in from outside the view.
   local slides=c.via=="target"and (name=="intake"or name=="menu_overwrite")
   local delay=inputDelay(name,c)
   local p={id=W.accepted+1,name=name,control=c,info=details,start=W.frame,issued=now,delay=delay,
            last=now,invoke=invoke,slides=slides,icon=icon,sliding=slides and not visible(target),
            deadline=now+(timeout or pacing.timeout),guard=guard,ready=ready,ack=ack}
   W.pending=p
   if W.pointer and not p.sliding then W.pointAt(p,target)end
   W.record("request",{action=p.id,name=name,control=c,info=details})
   W.status(name)
   return true
end
function W.poll()
   local p=W.pending
   if not p then return false end
   if p.up then
      if W.frame<=p.up then return true end
      -- A late draw can already contain the receipt. Check it once before
      -- timing out. This branch cannot dispatch another input.
      local result=p.ack()
      if result then
         assert(type(result)=="table","Missing receipt for "..p.name)
         W.record("accepted",{action=p.id,name=p.name,receipt=result})
         W.accepted=p.id;W.pending=nil
         W.waitSince=W.time();W.waitLabel=nil
         W.progress(p,result)
      elseif W.time()>p.deadline then
         error("No receipt for "..p.name.." / "..p.control.id)
      end
   elseif W.time()>p.deadline then
      error("Not ready for "..p.name.." / "..p.control.id)
   elseif W.fast or W.frame>p.start then
      -- A single slow draw cannot stand
      -- in for the native animation. Observe several consecutive frames.
      local now=W.time()
      p.delay=W.fast and 0 or p.delay-math.min(pacing.frameCap,now-p.last)
      p.last=now
      -- Sliding controls can still be listed outside the viewport.
      if p.sliding then
         local button=locate(p.control,p)
         if not button or not visible(button)then return true end
         p.sliding=nil;p.delay=inputDelay(p.name,p.control)
         if W.pointer then W.pointAt(p,button)end
      end
      if p.delay>0 then return true end
      assert(not W.inBattle and not (W.b and W.b.mode=="battle"),"Battle already underway")
      if p.guard then assert(p.guard(),"Stale control for "..p.name)end
      if p.ready and not p.ready()then return true end
      local target=locate(p.control,p)
      -- A transition can briefly hide an otherwise unchanged target. Wait
      -- within this request's deadline only before the first input.
      if not target and not p.held and W.surface()==p.control.screen and p.control.via~="hammer"then
         return true
      end
      assert(target,"Lost control "..p.control.id.." for "..p.name)
      if p.icon then assert(W.coreButton(p.info.id)==p.control.id,"Equipped core changed")end
      if (p.slides or p.icon)and not visible(target)then p.sliding=true;return true end
      W.check(true)
      local step,done=deliver(p,target)
      if not step then
         if p.control.via=="roster"and not p.held then return true end
         assert(p.held and p.unmatched and p.name=="absorb_drag","Missing controller step")
         return true
      end
      if W.pointer then W.pointAt(p,target,step)end
      W.record("delivery",{action=p.id,control=p.control,step=step})
      if done then p.up=W.frame end
   end
   return true
end
end
