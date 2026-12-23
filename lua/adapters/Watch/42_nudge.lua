-- Handle one optional reel shift and verify the resulting board.
do
local Core=Expedition.menus.coreIds
local F=Expedition.pilot
function W.checkSkippedNudge()
   if W.turn and W.turn.nudgeSkipped then
      assert(ui._nudgeUsedWaveId~=W.wave and ui._nudgeUsedSpinWaveId~=W.wave and not slot:isNudging(),
             "Unexpected late Nudge")
   end
end
-- Keep the immediate admission separate from the eventual reel reveal.
function W.nudgeState()
   return {frame=W.frame,grid=W.grid(),wave=W.wave,index=spinsInWave,total=spinCount,paid=paidSpinsInWave,
      used=ui._nudgeUsedWaveId,usedSpin=ui._nudgeUsedSpinIndex,usedWave=ui._nudgeUsedSpinWaveId,
      enabled=not not ui._nudgeEnabled,active=type(slot.isNudging)=="function"and slot:isNudging()or false,
      spinning=not not W.spinning(),checked=slot.result and slot.result.checked,
      banner=not not (ui.unitSpawnBannerState and ui.unitSpawnBannerState.active),
      locked=not not uiLocked,popup=not not ui._coinPopupsActive,arrivals=#W.b.rosterSymbols,
      preSpin=not not (slot._preSpinSeq and slot._preSpinSeq.active),
      gold=coins,essence=jungsu,roster=#W.b.rosterUnits}
end
-- A winning shift can queue Witch's Torch before the controller is free.
-- Observe the actual board before unprotected cells roll again.
local function shifted(start,code,a)
   if not code then return false end
   for i=1,9 do
      local j=i
      if (i-1)%3+1==a.col then j=i+3*a.direction end
      if j>0 and j<=9 and start:sub(i,i)~=code:sub(j,j)then return false end
   end
   return true
end
-- A click can leave the original column enabled without starting a shift.
-- Observe the same positive availability continuously. Any interruption
-- disqualifies this path, even if the original picture later returns.
local function available(p,col)
   if type(slot.isNudging)~="function"or slot:isNudging()or W.spinning()
      or not (slot.result and slot.result.checked)or not ui._nudgeEnabled
      or (ui._nudgeEnabledByIndex or {})[col]~=true or ui._nudgeUsedWaveId==W.wave
      or ui._nudgeUsedSpinWaveId==W.wave or uiLocked or ui._coinPopupsActive
      or slot._preSpinSeq and slot._preSpinSeq.active or W.b.mode~="spin"
      or W.b.gameOver or not __slotCanPrepareBattlefieldNow()
      or #W.b.rosterSymbols~=#W.b.rosterUnits or W.surface()~="field"
      or not W.find(p.control.id)then return end
   return {grid=W.grid(),wave=W.wave,col=col,index=spinsInWave,total=spinCount,paid=paidSpinsInWave,
           gold=coins,essence=jungsu,credits=freeSpinCredits,left=spinsLeft,roster=#W.b.rosterUnits,
           enabled=true,used=false,active=false}
end
local function unchanged(p,t,a)
   local watch=p.available
   if not watch then return end
   local now=available(p,a.col)
   if not now or W.json(now)~=watch.state then p.available=nil;return end
   local frames=W.frame-p.up
   local elapsed=W.clock()-watch.at
   if frames<W.profile.nudgeMinFrames or elapsed<W.profile.nudgeMinSeconds then return end
   assert(W.json(W.field())==watch.field,"Field changed after unused Nudge")
   t.nudgeSkipped=true
   return {grid=now.grid,wave=now.wave,index=now.index,total=now.total,paid=now.paid,
           unused={before=watch.before,after=now,frames=frames,elapsed=elapsed}}
end
local function nudgeResult(view,a,t)
   local p=W.pending
   if not p.nudgeAfter then p.nudgeAfter=W.nudgeState()end
   if ui._nudgeUsedWaveId~=W.wave then return unchanged(p,t,a)end
   p.available=nil
   local before=p.nudgeBefore
   assert(spinsInWave==before.index and spinCount==before.total and paidSpinsInWave==before.paid
          and (not ui._nudgeUsedSpinIndex or ui._nudgeUsedSpinIndex==before.index)
          and (not ui._nudgeUsedSpinWaveId or ui._nudgeUsedSpinWaveId==W.wave),"Nudge spin changed")
   local code=W.grid()
   local pending=slot._witchTorchPending
   if pending and not p.torch and shifted(view.grid,code,a)then
      assert(view.torch and pending.protectedCells,"Unexpected Torch reroll")
      local mask={}
      for i=1,9 do
         local key=math.ceil(i/3)..":"..((i-1)%3+1)
         mask[i]=pending.protectedCells[key]and "1"or "0"
      end
      p.torch={shift=code,mask=table.concat(mask)}
      assert(#p.torch.mask:gsub("0","")>=3,"Missing Torch protection")
   end
   if W.spinning()or type(slot.isNudging)=="function"and slot:isNudging()or not code then return end
   if p.torch then
      for i=1,9 do
         if p.torch.mask:sub(i,i)=="1"then
            assert(p.torch.shift:sub(i,i)==code:sub(i,i),"Protected Torch cell changed")
         end
      end
   elseif not shifted(view.grid,code,a)then return end
   return {grid=code,wave=W.wave,torch=p.torch,index=spinsInWave,total=spinCount,paid=paidSpinsInWave}
end
function W.assist(t)
   if not t.assist then return false end
   if t.nudgeSkipped then t.assist=false;return false end
   local grid=W.grid()
   if not grid then return W.wait("Nudge board")end
   local legal,points={},{}
   local controls=W.targets()
   local function add(prefix,direction)
      for i=1,3 do
         local id=prefix..i
         if W.find(id,controls)and (ui._nudgeEnabledByIndex or {})[i]~=false then
            legal[#legal+1]={col=i,direction=direction,cycle=false}
            points[i*direction]=id
         end
      end
   end
   if ui._nudgeEnabled and ui._nudgeUsedWaveId~=W.wave then
      add("nudge",1)
      if W.equipped(Core.ReverseAxis)then add("reverse_nudge",-1)end
   end
   local view={grid=grid,last=not W.canSpin(),target=t.plan.target,actions=legal,torch=W.equipped(Core.WitchTorch)}
   if W.equipped(Core.JesterCandle)then view.candle=ui._jesterCandleCol end
   local preview=ui._nudgePreview
   if preview and W.equipped(Core.ResonoscopeChain)then
      view.preview={col=preview.col,symbol=preview.symbol=="Joker"and "J"or preview.symbol}
   end
   local a=F.nudge(view)
   t.assist=false
   if a.kind=="skip"then return false end
   W.present("nudge")
   -- The summon banner can keep displaying for tens of seconds after the
   -- roster settles. Enabled controls worked with ten banners still queued.
   -- A reel transition, incomplete arrivals or a disabled column must wait.
   local stable
   local function ready()
      if uiLocked or ui._coinPopupsActive or W.spinning()or not ui._nudgeEnabled
         or (slot._preSpinSeq and slot._preSpinSeq.active)
         or (ui._nudgeEnabledByIndex or {})[a.col]==false
         or #W.b.rosterSymbols~=#W.b.rosterUnits or not __slotCanPrepareBattlefieldNow()then
         stable=nil;return false
      end
      stable=stable or W.clock()
      if W.clock()-stable<.12 then return false end
      W.pending.nudgeBefore=W.nudgeState()
      local before=available(W.pending,a.col)
      if before then
         W.pending.available={before=before,state=W.json(before),at=W.clock(),field=W.json(W.field())}
      end
      return true
   end
   local info={view=view,choice=a,index=spinsInWave,total=spinCount,paid=paidSpinsInWave}
   W.issue("nudge",points[a.direction*a.col],info,function()return nudgeResult(view,a,t)end,function()
      return grid==W.grid()and ui._nudgeUsedWaveId~=W.wave and spinsInWave==info.index
         and spinCount==info.total and paidSpinsInWave==info.paid
   end,40,ready,function()
      -- The controller can swallow a shift on the last board. Use the
      -- slot's native operation, recording the spend only on admission.
      assert(W.find(points[a.direction*a.col])and not slot:isNudging(),"Nudge unavailable")
      local ok=slot:nudgeColumn(a.col,{waveId=W.wave,spentNudge=true,direction=a.direction,cycle=false})
      if ok then
         ui._nudgeUsedWaveId=W.wave
         ui._nudgeUsedSpinWaveId=W.wave
         ui._nudgeUsedSpinIndex=info.index
      end
   end)
   return true
end
end
