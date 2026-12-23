-- Process one spin and its real receipts. Stop positions come from the current circular reels.
do
local Core=Expedition.menus.coreIds
local F=Expedition.pilot
local function active()return slot.spin and slot.spin.active end
function W.spinning()
   local r=slot.result or {}
   return active()or (r.winSeq and r.winSeq.active)or (slotBlink and slotBlink.active)
      or (jackpotBannerState and jackpotBannerState.active)or (countupAnim and countupAnim.active)
      or slot._witchTorchPending or false
end
function W.price()
   if (freeSpinCredits or 0)>0 then return 0 end
   if type(ui._spinPrice)=="number"then
      assert(ui._spinPrice>=0,"Invalid spin display")
      return ui._spinPrice
   end
   -- A missing discount can leave this bound high. Verify the actual charge,
   -- including a waived cost and the separate X2 surcharge, after admission.
   local leaf=W.core(Core.NutrientLeaf)
   local pending=leaf and leaf.inst._nutrientDiscountPending
   return F.price({base=spinCost,left=spinsLeft or 0,credits=freeSpinCredits or 0,last=W.lastDiscount or 0,
                   leaf=pending==true or type(pending)=="number"and pending>0,
                   nudge=nudgeSpinDiscountPending==true})
end
function W.canSpin()
   return spinsLeft>0 and (freeSpinCredits>0 or coins>=W.price())
end
local function choose(t,v)
   local _,held=W.inventory()
   if not t.commands then
      local ready={}
      for _,id in ipairs(Expedition.menus.manual)do
         local r=held[id]
         if r and not r.disabled then
            local used=id==Core.BanStamp and (t.banned or r.inst._banStampUsedWave==W.wave)
                       or id==Core.HammerOfFate and (t.hammered or r.inst._hammerFateUsedWave==W.wave)
            ready[id]=not used and not not isManualCoreUsable(r.inst,package.loaded["src.game.cores"])
         end
      end
      local seal=held[Core.BloodlineSeal]and held[Core.BloodlineSeal].inst._bloodlinePendingSym
      t.commands=F.manual(v,t.plan,ready,seal)
      t.quote=W.json(v)
   end
   assert(t.quote==W.json(v),"Spin changed while arming cores")
   for _,item in ipairs(t.commands)do
      local r=assert(held[item.id],"Core disappeared before spin")
      if not t.armed[item.id]then
         assert(t.selecting==item.id or not r.disabled,"Manual core no longer available")
         return item.id,item.target,r
      end
      assert(t.armed[item.id]==item.target,"Manual target changed")
   end
   assert(not t.selecting,"Unresolved manual symbol")
end
local function armed(id,target)
   local r=W.core(id)
   if not r then return false end
   local inst=r.inst
   if id==Core.OldCrown then return inst._oldCrownTargetSym==target end
   if id==Core.BanStamp then return inst._banStampPendingWave==W.wave and inst._banStampPendingSym==target end
   if id==Core.X2 then return r.armed or inst._x2Armed end
   if id==Core.HammerOfFate then return r.armed or inst._hammerFateArmedWave==W.wave end
end
local function arm(t,v)
   local id,target,r=choose(t,v)
   if not id then return false end
   if armed(id,target)then
      assert(not t.selecting,"Unconfirmed symbol selection")
      t.armed[id]=target
      W.record("state",{armed=id,target=target})
      return true
   end
   W.present("arm "..id)
   local p=W.coreButton(id)
   if not p then return W.wait("core icon "..id)end
   local picking=type(target)=="string"
   if t.selecting then
      local cell=v.grid:find(target,1,true)
      assert(t.selecting==id and cell,"Core symbol disappeared")
      p="symbol_"..target
   end
   local key=t.selecting and "core_symbol"or "arm"
   local function receipt()
      if armed(id,target)then
         t.selecting=nil;t.armed[id]=target
         return {id=id,target=target}
      end
      local key=ui._manualCoreTargetingKey or _manualCoreTargetingKey
      if picking and not t.selecting and key==(id==Core.OldCrown and "OldCrown"or "BanStamp")then
         t.selecting=id
         return {id=id,selecting=true}
      end
   end
   W.issue(key,p,{id=id,target=target},receipt,
           function()return W.grid()==v.grid and W.equipped(id)end)
   return true
end
function W.spin(t,stone)
   -- A full jackpot can leave the spin button visible during the
   -- final transfer. Never dispatch a second spin in that same update.
   if t.lastIntake and W.clock()<=t.lastIntake then return W.wait("settling absorption")end
   local grid=W.grid()
   if not grid then return W.wait("reel display")end
   local v={grid=grid,price=W.price(),gold=coins,n=spinsInWave+1,left=spinsLeft,credit=freeSpinCredits>0}
   if not stone and arm(t,v)then return true end
   W.present(stone and "stone spin"or "spin")
   local credits,total,paid=freeSpinCredits,spinCount,paidSpinsInWave
   local details={gold=coins,price=v.price,credits=credits,stone=stone,number=v.n,armed=t.armed,grid=grid,
                  left=spinsLeft,paid=paid,total=total}
   local extra=t.armed[Core.X2]and Expedition.menus.x2Surcharge or 0
   assert(coins>=v.price+extra and (stone and v.credit or not stone and spinsLeft>0),"Unfunded spin")
   W.issue(stone and "stone_spin"or "spin","spin",details,function()
      if not active()then return end
      local cost=v.gold-coins-extra
      assert(cost>=0 and cost<=v.price and (not v.credit or cost==0),"Unexpected spin charge")
      assert(freeSpinCredits==credits-(v.credit and 1 or 0),"Spin credit mismatch")
      -- Stacked discounts can reduce an ordinary paid spin to zero.
      -- Unlike a free credit or a waiver it still increments the paid counter.
      local discounted=cost==0 and not v.credit and lastSpinWasPaid==true and lastPaidSpinCost==0
      assert(paidSpinsInWave==paid+((cost>0 or discounted)and 1 or 0),"Paid spin mismatch")
      if cost>0 and lastPaidSpinCost~=nil then
         assert(lastPaidSpinCost==cost,"Charge differs from displayed payment")
      end
      local current={stone=stone,credits=credits,total=total,before=paid,armed=t.armed,start=W.time(),
                     left=v.left,number=v.n,paid=paidSpinsInWave}
      if t.armed[Core.BanStamp]then t.banned=true end
      if t.armed[Core.HammerOfFate]then t.hammered=true end
      t.commands=nil;t.quote=nil
      t.active=current;t.armed={};t.stone=nil
      return {gold=coins,credits=freeSpinCredits,paid=paidSpinsInWave,active=true,cost=cost,extra=extra,zeroPaid=discounted or nil}
   end,function()
      return not W.spinning()and coins==v.gold and spinCount==total and freeSpinCredits==credits
         and W.grid()==grid and spinsInWave+1==v.n and spinsLeft==v.left and W.price()==v.price
   end,20)
   return true
end
local reel=Expedition.menus.hammer
local function hammerView(t)
   local strips={}
   for i=1,3 do
      local r=slot.reels[i]
      local symbols={}
      for j=1,r.stripLen do symbols[j]=r.strip[j]:sub(1,1)end
      strips[i]=table.concat(symbols)
   end
   local request={strips=strips,target=t.plan.target,actions={}}
   if not t.nudgeSkipped and ui._nudgeEnabled and ui._nudgeUsedWaveId~=W.wave then
      for c=1,3 do
         request.actions[#request.actions+1]={col=c,direction=1,cycle=false}
         if W.equipped(Core.ReverseAxis)then request.actions[#request.actions+1]={col=c,direction=-1,cycle=false}end
      end
      if W.equipped(Core.JesterCandle)then request.candle=ui._jesterCandleCol end
   end
   request.fixed={false,false,false}
   request.latest={reel.length,reel.length,reel.length}
   return request
end
local function position(r)
   assert(r.stripLen==reel.length and r.pos>=0,"Unknown Hammer reel")
   return (-math.floor(r.pos)-1)%reel.length+1
end
-- Select again after each receipt. Another column can pass its first
-- preferred stop while the previous request is being acknowledged.
local function stopHammer(t,s)
   W.present("hammer")
   if not s.hammer then s.hammer=hammerView(t)end
   local view=s.hammer
   if view.fixed[1]and view.fixed[2]and view.fixed[3]then return end
   local nextCol,distance
   for i,r in ipairs(slot.reels)do
      if not view.fixed[i]then
         local initial=position(r)
         local lead=math.min(.95,(W.frameTime or 1/60)*(r.vmax or 8)*1.1)
         view.latest[i]=math.min(initial,reel.length-math.floor(r.pos+lead))
         if view.latest[i]<reel.first then view.late=true end
      end
   end
   -- Once the original strip has changed, stop the remaining reels at
   -- the next legal opportunity. Only the game's reveal informs Nudge.
   local plan=not view.late and F.hammer(view)
   for i,r in ipairs(slot.reels)do
      if not view.fixed[i]then
         if not plan then nextCol=i;break end
         local gap=reel.length-plan.stops[i]-r.pos
         if not nextCol or gap<distance then nextCol,distance=i,gap end
      end
   end
   local i=assert(nextCol)
   local r,goal=slot.reels[i],plan and plan.stops[i]or reel.length
   local before,at,travel=r.stopIndex
   W.record("state",{hammer=plan,target=view.target,col=i,fixed=view.fixed,latest=view.latest})
   W.issue("hammer_stop","reel"..i,{col=i,requested=goal},function()
      if r.stopIndex~=before or r.hammerStopRequested or r.stopping or r.stopped or not active()then
         local actual=r.stopIndex
         assert(type(actual)=="number"and actual%1==0 and actual>=1 and actual<=reel.length,
                "Missing accepted Hammer stop")
         if actual<reel.first then view.late=true end
         view.fixed[i]=actual
         return {col=i,actual=actual,at=at,requested=goal,travel=travel}
      end
   end,function()return active()and slot.reels[i]==r and not r.stopped end,15,function()
      at=position(r)
      travel=math.floor(r.pos)
      if travel>reel.length-reel.first then view.late=true end
      return (view.late or at<=goal)and slot:canHammerFateStop(i)
   end)
end
local function settled(s)
   local delta=s.stone and 0 or 1
   local index,total,left=s.number-1+delta,s.total+delta,s.left-delta
   if spinsInWave==index and spinCount==total and spinsLeft==left and paidSpinsInWave==s.paid then
      return true
   end
   -- A checked result can still be followed by a core re-evaluation.
   -- Wait for all ordinary counters without dispatching another spin.
   local observed={index=spinsInWave,total=spinCount,left=spinsLeft,paid=paidSpinsInWave,
                   credits=freeSpinCredits,grid=W.grid(),checked=slot.result.checked,
                   complete=slot.result._corePostEvaluateComplete,respin=slot.result._completedCoreRespinKey}
   W.turnCounterWait=observed
   if not s.waiting then
      s.waiting=true
      W.record("state",{settling="spin",observed=observed,
         expected={index=index,total=total,left=left,paid=s.paid}})
   end
   assert(not s.stone and paidSpinsInWave==s.paid and
      (spinsInWave==index or spinsInWave==index-1)and
      (spinCount==total or spinCount==total-1)and
      (spinsLeft==left or spinsLeft==left+1),"Unexpected spin settlement")
   W.status("waiting for spin counters")
   return false
end
function W.finishSpin(t)
   local s=t.active
   if not s then return false end
   if s.armed[Core.HammerOfFate]and active()then
      assert(W.time()-s.start<W.pacing.spinTimeout,"Unsettled reel sequence")
      stopHammer(t,s);return true
   end
   if W.spinning()or not (slot.result and slot.result.checked)or not settled(s)then
      assert(W.time()-s.start<W.pacing.spinTimeout,"Unsettled reel sequence")
      return true
   end
   assert((not not slot.result.isStoneSpin)==(not not s.stone),"Spin source mismatch")
   W.turnCounterWait=nil
   if s.armed[Core.HammerOfFate]then
      local columns=assert(s.hammer,"Missing manual Hammer stops").fixed
      assert(columns[1]and columns[2]and columns[3],"Hammer ended before three stops")
   end
   if not s.stone then
      t.spins=t.spins+1;t.assist=true
   end
   W.record("state",{settled="spin",stone=s.stone,grid=assert(W.grid()),gold=coins,left=spinsLeft,total=spinCount,
                     credits=freeSpinCredits,index=spinsInWave,paid=paidSpinsInWave})
   t.active=nil;W.waitSince=W.time()
   return true
end
end
