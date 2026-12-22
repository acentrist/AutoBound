-- Process one spin and its real receipts. Stop positions come from the current circular reels.
do
local V,F=Expedition.vanguard,Expedition.pilot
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
   local leaf=W.core("11")
   local pending=leaf and leaf.inst._nutrientDiscountPending
   return F.price({base=spinCost,left=spinsLeft or 0,credits=freeSpinCredits or 0,last=W.lastDiscount or 0,
                   leaf=pending==true or type(pending)=="number"and pending>0,
                   nudge=nudgeSpinDiscountPending==true})
end
function W.canSpin()
   return spinsLeft>0 and (freeSpinCredits>0 or coins>=W.price())
end
function W.hire(t)
   local core=W.core("10")
   if t.hired or W.wave>3 or not core or coins<200 or core.disabled or core.inst._mercContractUsedWave==W.wave then return false end
   W.present("contract")
   local p=W.center(core)
   if not p then return W.wait("Merc Contract icon")end
   local gold=coins
   W.issue("hire_open",{from=p,button=2},{gold=gold},function()
      local m=W.b.classSelect
      if m and m.onMercContractSelect and not m.stonePick then
         assert(coins==gold-200,"Unexpected contract cost")
         t.hired=true
         return {gold=coins,cost=gold-coins}
      end
   end,function()return W.equipped("10")and coins==gold end)
   return true
end
local function stoneCards(t)
   local result,keys={},{}
   for i,r in ipairs(ui._stoneQuestCardHitAreas or ui._stoneCardRects or {})do
      local card=r.stoneDef or r.stone or r.card
      if card and card.id then
         local quest=r.quest or (ui._stoneQuestStates or {})[(ui._stoneQuests or {})[card.key]]
         local done=r.canClaim
         if done==nil and type(quest)=="table"then done=quest.completed and not quest.failed end
         local ready=done==true and not r.disabled and (ui._ownedStones or {})[i]==0 and not t.stones[i]
         keys[#result+1]=i
         result[#result+1]={id=card.id,ready=not not ready}
      end
   end
   return result,keys
end
function W.stone(t)
   if t.stone then
      if ui._stoneActivated and ui._stoneActivated.phase=="active"then return W.spin(t,t.stone)end
      return W.wait("Stone activation")
   end
   local cards,keys=stoneCards(t)
   if #cards==0 then return false end
   local objective="foundation"
   if #W.b.rosterUnits>0 and W.grid()then
      local v,team=W.view()
      objective=F.supply(v,team).task
   end
   local pos=F.stone(cards,objective)
   if not pos then return false end
   W.present("stone")
   local index=keys[pos]
   local credits=freeSpinCredits
   local p=W.button(ui,"_stoneQuestCardHitAreas _stoneCardRects",index)
   if not p then return W.wait("Stone card")end
   W.click("stone",p,{id=cards[pos].id,pos=index,credits=credits,task=objective},function()
      if freeSpinCredits==credits+1 then
         t.stones[index]=true;t.stone=cards[pos].id
         return {id=t.stone,credits=freeSpinCredits}
      end
   end,function()
      local now=stoneCards(t)
      return W.json(cards)==W.json(now)and freeSpinCredits==credits
   end)
   return true
end
local function choose(t,v)
   local _,held=W.inventory()
   if not t.commands then
      local ready={}
      for _,id in ipairs({"12","04","07","26"})do
         local r=held[id]
         if r and not r.disabled then
            local used=id=="04"and (t.banned or r.inst._banStampUsedWave==W.wave)
                       or id=="26"and (t.hammered or r.inst._hammerFateUsedWave==W.wave)
            ready[id]=not used
         end
      end
      local seal=held["15"]and held["15"].inst._bloodlinePendingSym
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
   if id=="12"then return inst._oldCrownTargetSym==target end
   if id=="04"then return inst._banStampPendingWave==W.wave and inst._banStampPendingSym==target end
   if id=="07"then return r.armed or inst._x2Armed end
   if id=="26"then return r.armed or inst._hammerFateArmedWave==W.wave end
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
   local p=W.center(r)
   if not p then return W.wait("core icon "..id)end
   local picking=type(target)=="string"
   if t.selecting then
      local cell=v.grid:find(target,1,true)
      assert(t.selecting==id and cell,"Core symbol disappeared")
      p=W.button(ui,"_slotCellRects",cell)
      if not p then return W.wait("symbol picker")end
   end
   local key=t.selecting and "core_symbol"or "arm"
   local function receipt()
      if armed(id,target)then
         t.selecting=nil;t.armed[id]=target
         return {id=id,target=target}
      end
      local key=ui._manualCoreTargetingKey or _manualCoreTargetingKey
      if picking and not t.selecting and key==(id=="12"and "OldCrown"or "BanStamp")then
         t.selecting=id
         return {id=id,selecting=true}
      end
   end
   W.issue(key,{from=p,button=t.selecting and 1 or 2},{id=id,target=target},receipt,
           function()return W.grid()==v.grid and W.equipped(id)end)
   return true
end
function W.spin(t,stone)
   local grid=W.grid()
   if not grid then return W.wait("reel display")end
   local v={grid=grid,price=W.price(),gold=coins,n=spinsInWave+1,left=spinsLeft,credit=freeSpinCredits>0}
   if not stone and arm(t,v)then return true end
   W.present(stone and "stone spin"or "spin")
   local p=W.button(ui,"_spinButtonRect _spinRect")
   if not p then return W.wait("Spin button")end
   local credits,total,paid=freeSpinCredits,spinCount,paidSpinsInWave
   local details={gold=coins,price=v.price,credits=credits,stone=stone,number=v.n,armed=t.armed,grid=grid,
                  left=spinsLeft,paid=paid,total=total}
   local extra=t.armed["07"]and 200 or 0
   assert(coins>=v.price+extra and (stone and v.credit or not stone and spinsLeft>0),"Unfunded spin")
   W.click(stone and "stone_spin"or "spin",p,details,function()
      if not active()then return end
      local cost=v.gold-coins-extra
      assert(cost>=0 and cost<=v.price and (not v.credit or cost==0),"Unexpected spin charge")
      assert(freeSpinCredits==credits-(v.credit and 1 or 0),"Spin credit mismatch")
      assert(paidSpinsInWave==paid+(cost>0 and 1 or 0),"Paid spin mismatch")
      if cost>0 and lastPaidSpinCost~=nil then
         assert(lastPaidSpinCost==cost,"Charge differs from displayed payment")
      end
      local current={stone=stone,credits=credits,total=total,before=paid,armed=t.armed,start=W.time(),
                     left=v.left,number=v.n,paid=paidSpinsInWave}
      if t.armed["04"]then t.banned=true end
      if t.armed["26"]then t.hammered=true end
      t.commands=nil;t.quote=nil
      t.active=current;t.armed={};t.stone=nil
      return {gold=coins,credits=freeSpinCredits,paid=paidSpinsInWave,active=true,cost=cost,extra=extra}
   end,function()
      return not W.spinning()and coins==v.gold and spinCount==total and freeSpinCredits==credits
         and W.grid()==grid and spinsInWave+1==v.n and spinsLeft==v.left and W.price()==v.price
   end,20)
   return true
end
local function hammerView(t)
   local strips={}
   for i=1,3 do
      local r=slot.reels[i]
      local symbols={}
      for j=1,r.stripLen do symbols[j]=r.strip[j]:sub(1,1)end
      strips[i]=table.concat(symbols)
   end
   local request={strips=strips,target=t.plan.target,actions={}}
   if ui._nudgeEnabled and ui._nudgeUsedWaveId~=W.wave then
      for c=1,3 do
         request.actions[#request.actions+1]={col=c,direction=1,cycle=false}
         if W.equipped("36")then request.actions[#request.actions+1]={col=c,direction=-1,cycle=false}end
      end
      if W.equipped("39")then request.candle=ui._jesterCandleCol end
   end
   request.fixed={false,false,false}
   request.latest={64,64,64}
   return request
end
local function position(r)
   assert(r.stripLen==64 and r.pos>=0,"Unknown Hammer reel")
   return (-math.floor(r.pos)-1)%64+1
end
-- Select again after each receipt. Another column can pass its first
-- preferred stop during the move, press, release and receipt frames.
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
         view.latest[i]=math.min(initial,64-math.floor(r.pos+lead))
      end
   end
   local plan=F.hammer(view)
   for i,r in ipairs(slot.reels)do
      if not view.fixed[i]then
         local gap=64-plan.stops[i]-r.pos
         if not nextCol or gap<distance then nextCol,distance=i,gap end
      end
   end
   local i=assert(nextCol)
   local r,goal=slot.reels[i],plan.stops[i]
   local p=W.button(ui,"_hammerStopRects _reelRects",i)
   if not p then return W.wait("Hammer reel")end
   local before,at=r.stopIndex
   W.record("state",{hammer=plan,target=view.target,col=i,fixed=view.fixed,latest=view.latest})
   W.click("hammer_stop",p,{col=i,requested=goal},function()
      if r.stopIndex~=before or r.hammerStopRequested or r.stopping or r.stopped or not active()then
         local actual=r.stopIndex
         assert(type(actual)=="number"and actual>=6 and actual<=64,"Missing accepted Hammer stop")
         view.fixed[i]=actual
         return {col=i,actual=actual,at=at,requested=goal}
      end
   end,function()return active()and slot.reels[i]==r and not r.stopped end,15,function()
      at=position(r)
      assert(at>=6,"No stable Hammer stop remaining")
      return at<=goal
   end)
end
function W.finishSpin(t)
   local s=t.active
   if not s then return false end
   assert(W.time()-s.start<90,"Unsettled reel sequence")
   if s.armed["26"]and active()then stopHammer(t,s);return true end
   if W.spinning()or not (slot.result and slot.result.checked)then return true end
   assert((not not slot.result.isStoneSpin)==(not not s.stone),"Spin source mismatch")
   local delta=s.stone and 0 or 1
   assert(spinsInWave==s.number-1+delta and spinCount==s.total+delta and spinsLeft==s.left-delta
          and paidSpinsInWave==s.paid,"Unexpected spin settlement")
   if s.armed["26"]then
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
function W.assist(t)
   if not t.assist then return false end
   local grid=W.grid()
   if not grid then return W.wait("Nudge board")end
   local legal,points={},{}
   local function add(rects,direction)
      for i=1,3 do
         local p=W.button(ui,rects,i)
         if p then
            legal[#legal+1]={col=i,direction=direction,cycle=false}
            points[i*direction]=p
         end
      end
   end
   if ui._nudgeEnabled and ui._nudgeUsedWaveId~=W.wave then
      add("_nudgeRects",1)
      if W.equipped("36")then add("_reverseNudgeRects",-1)end
   end
   local view={grid=grid,last=not W.canSpin(),target=t.plan.target,actions=legal}
   if W.equipped("39")then view.candle=ui._jesterCandleCol end
   local preview=ui._nudgePreview
   if preview and W.equipped("33")then
      view.preview={col=preview.col,symbol=preview.symbol=="Joker"and "J"or preview.symbol}
   end
   local a=F.nudge(view)
   t.assist=false
   if a.kind=="skip"then return false end
   W.present("nudge")
   W.click("nudge",points[a.direction*a.col],{view=view,choice=a},function()
      if ui._nudgeUsedWaveId==W.wave and not W.spinning()then
         return {grid=W.grid(),wave=W.wave}
      end
   end,function()return grid==W.grid() and ui._nudgeUsedWaveId~=W.wave end,40)
   return true
end
end
