-- Each command is tied to one screen and one native interaction. Resolve
-- controls again on a later draw. A late receipt never resends a purchase.
do
local scopes={
   menu_title="menu",menu_endless="mode",menu_confirm="confirm",menu_stage="stage",
   menu_difficulty="stage",menu_resume="stage",menu_nudge="stage",menu_favorite_open="stage",
   menu_favorite_page="stage",menu_favorite_pick="stage",menu_favorite_on="stage",menu_stand="stage",
   stone_open="field",stone="stones",stone_spin="field",stone_close="stones",
   shop_open="field",shop_buy="shop",shop_reroll="shop",shop_close="shop",
   hire_open="field",hire_pick="modal",omen="modal",promote="modal",awaken="modal",
   core_select="core",core_defer="core",core_reroll="core",core_skip="core",core_park="core",
   core_confirm="core",core_discard="core",inventory_open="field",core_resume="field",
   arm="field",core_symbol="field",spin="field",hammer_stop="field",nudge="field",
   absorb_mode="field",absorb_drag="field",absorb_lock="field",intake="modal",bulk_intake="modal",
   place="field",battle="field",door="modal"
}
-- Labels on some section icons describe an unrelated gamepad binding.
-- Dispatch only this explicit list, never a target's action property.
local shortcuts={
   absorb_mode="absorb",battle="battle",shop_open="shop",stone_open="stone",
   spin="spin",stone_spin="spin"
}
local methods={menu_favorite_open="favorite",arm="inventory",hire_open="inventory",bulk_intake="hold",absorb_lock="lock",
               hammer_stop="hammer",place="roster",absorb_drag="roster",core_symbol="symbol"}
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
   if c.via=="hammer"then return slot.spin and slot.spin.active end
   if c.via=="symbol"then return ui._manualCoreTargetingKey and lastLayout and lastLayout.grid end
   local targets=Controller.bridge.targets(ctx)or {}
   if c.via=="lock"then
      if p.preview then return p.dismiss and true or W.bulkInput.button(p.preview)end
      for _,r in ipairs(targets)do
         if r.group=="unit"and W.knownId(r.id)==p.info.id then return W.find(r.id,targets)end
      end
      return
   end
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
local function run(command)return Controller.runAction(command)end
local function deliver(p,r)
   local c=p.control
   if c.via=="action"then
      run(c.command)
   elseif c.via=="hammer"then
      assert(slot:canHammerFateStop(p.info.col) and slot:requestHammerFateStop(p.info.col),"Hammer stop refused")
   elseif c.via=="symbol"then
      local i=assert(W.grid():find(p.info.target,1,true),"Missing symbol")-1
      Controller.clickAt(r.x+(i%3+.5)*r.w/3,r.y+(math.floor(i/3)+.5)*r.h/3)
   elseif c.via=="roster"then
      return W.moveUnit(p)
   elseif c.via=="lock"then
      if not p.preview then
         assert(W.knownId(r.id)==p.info.id and r.group=="unit","Wrong protection preview")
         p.preview=r.id
         W.bulkInput.open(p.preview)
         return "preview",false
      end
      if not p.dismiss then
         local x,y=point(r)
         W.bulkInput.activate(p.preview,x,y)
      end
      W.bulkInput.close()
      p.preview=nil
      if p.dismiss then return "dismiss",true end
   else
      local x,y=point(r)
      if c.via=="favorite"then
         local machine=package.loaded["src.ui.flow"].machine_select
         machine.mousepressed(x,y,2)
         machine.mousereleased(x,y,2)
      elseif c.via=="inventory"then
         assert(handleManualCoreInventoryRightClick(x,y,2),"Equipped core declined")
      elseif c.via=="hold"then
         p.holding=true
         W.bulkInput.press(x,y,run)
      else
         assert(c.via=="target","Unknown control method")
         Controller.clickAt(x,y)
      end
   end
   return "activate",true
end
function W.issue(name,id,details,ack,guard,timeout,ready)
   W.check()
   assert(not W.inBattle and not (W.b and W.b.mode=="battle")and name~="speed","Combat input is disabled")
   assert(not W.done and not W.inspect and not W.pending and type(ack)=="function","Input not permitted")
   assert(type(id)=="string"and id:match("^[%w_]+$")and not id:lower():find("fastforward"),"Invalid control")
   local screen=assert(scopes[name],"Unknown action "..name)
   local command=shortcuts[name]
   if name=="nudge"and id:match("^nudge[123]$")then command=id end
   local c={id=id,screen=screen,via=command and "action"or methods[name]or "target",command=command}
   local target=locate(c,{info=details,name=name})
   if not target then return W.wait(screen.." / "..id)end
   -- A resumed field can list all eight cores while their toolbar is
   -- still below the viewport. Do not aim or dispatch until it arrives.
   local icon=screen=="field"and id:match("^core[1-8]$")
   if icon and not visible(target)then return W.wait("equipped core in view")end
   local now=W.time()
   local imprint=name=="intake"or name=="bulk_intake"
   local delay=c.via=="hammer"and 0 or imprint and .095 or screen=="modal"and .12
               or (screen=="field"or screen=="shop"or screen=="stones")and .08 or .18
   local p={id=W.accepted+1,name=name,control=c,info=details,start=W.frame,issued=now,delay=delay,
            last=now,imprint=imprint,icon=icon,sliding=imprint and not visible(target),
            deadline=now+(timeout or 12),guard=guard,ready=ready,ack=ack}
   W.pending=p
   if W.pointer then W.pointAt(p,target)end
   W.record("request",{action=p.id,name=name,control=c,info=details})
   W.status(name)
   return true
end
function W.poll()
   local p=W.pending
   if not p then return false end
   if W.time()>p.deadline then
      error((p.up and "No receipt for "or "Not ready for ")..p.name.." / "..p.control.id)
   end
   if p.up then
      if W.frame<=p.up then return true end
      local result=p.ack()
      if result then
         assert(type(result)=="table","Missing receipt for "..p.name)
         W.record("accepted",{action=p.id,name=p.name,receipt=result})
         W.accepted=p.id;W.pending=nil
         W.waitSince=W.time()
         W.progress(p,result)
      elseif W.trace and W.time()-p.issued>1.2 then
         W.inspectLayout("await "..p.name)
      end
   elseif W.frame>p.start then
      -- A single slow draw (including an optional screenshot) cannot stand
      -- in for the native animation. Observe several consecutive frames.
      local now=W.time()
      p.delay=p.delay-math.min(.04,now-p.last)
      p.last=now
      -- Sliding controls can still be listed outside the viewport.
      -- Give the pointer its travel time from the first visible frame.
      if p.sliding then
         local button=locate(p.control,p)
         if not button or not visible(button)then return true end
         p.sliding=nil;p.delay=p.imprint and .095 or .08
         if W.pointer then W.pointAt(p,button)end
      end
      if p.delay>0 then return true end
      W.check()
      assert(not W.inBattle and not (W.b and W.b.mode=="battle"),"Battle already underway")
      if p.guard then assert(p.guard(),"Stale control for "..p.name)end
      if p.ready and not p.ready()then return true end
      local target=assert(locate(p.control,p),"Lost control "..p.control.id.." for "..p.name)
      if p.icon then assert(W.coreButton(p.info.id)==p.control.id,"Equipped core changed")end
      if (p.imprint or p.icon)and not visible(target)then p.sliding=true;return true end
      local step,done=deliver(p,target)
      if not step then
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
