-- One paid or free spin is one transaction. Hammer stops are timed
-- subcommands inside it. They must all match what the game accepted.
do
local choices,hammer=Expedition.choices,Expedition.hammer
local function pending()
   local r=slot.result or {}
   return (slot.spin and slot.spin.active) or (r.winSeq and r.winSeq.active)
      or (slotBlink and slotBlink.active) or (jackpotBannerState and jackpotBannerState.active)
      or (countupAnim and countupAnim.active) or slot._witchTorchPending or false
end
Run.spinning=pending
local function stripPlan(target)
   local strips={}
   for i=1,3 do
      local reel=assert(slot.reels[i])
      local strip={}
      for j=1,reel.stripLen do strip[j]=reel.strip[j]:sub(1,1)end
      strips[i]=table.concat(strip)
   end
   local p=hammer.plan(strips,target)
   p.strips=strips;p.actual={}
   return p
end
local function stop(p,age)
   local remaining=0
   for i=1,3 do
      if not p.actual[i]then
         local m=slot.reels[i]
         local n=(-math.floor(m.pos)-1)%m.stripLen+1
         if n==p.stops[i] and slot:canHammerFateStop(i)then
            Run.record("hammer_stop",{id=Run.pending.id,reel=i,index=n,pos=m.pos,age=age})
            assert(slot:requestHammerFateStop(i)and m.stopIndex==n,"Hammer stop refused")
            p.actual[i]={stop=m.stopIndex,age=age}
         else remaining=remaining+1 end
      end
   end
   return remaining==0
end
local function arm(v,plan)
   local w=Run.wave
   local cmd=Expedition.vanguard and Expedition.vanguard.arm(v,plan,v.usableHammer,v.pendingSeal)or choices.arm(v,plan)
   local ctx={waveId=w,isFirstSpin=v.n==1,isPaidSpin=not v.credit and v.price>0,isStoneSpin=false,
      isAutomaticCoreRepeat=false,unitGradeProbabilities=copy(C.unitGrades.probabilities),
      grid=slot.grid,ui=ui,slot=slot,spinKey=w..":"..v.n,spinIndexInWave=v.n}
   local ok={}
   if cmd.crown and Run.usable("12")then ok.crown=K.selectOldCrownSymbol(plan.target,ctx)end
   if Run.usable("04")then
      for _,key in ipairs(cmd.ban or {})do
         if K.selectBanStampSymbol(key,ctx)then ok.ban=key;break end
      end
   end
   if cmd.double and Run.usable("07")then ok.double=K.setX2Armed(true,ctx)end
   if cmd.hammer and Run.usable("26")then ok.hammer=K.hammer_fate.setArmed(true,w)end
   return ok
end
function Run.spin(t,stone)
   local plan=t.plan
   local v={n=spinsInWave+1,price=Run.price(),left=spinsLeft,credit=freeSpinCredits>0,
      credits=freeSpinCredits,gold=coins,grid=Run.grid(),total=spinCount,paid=paidSpinsInWave}
   if Expedition.vanguard and not stone then
      v.usableHammer=not not Run.usable("26")
      for _,core in ipairs(K.exportState())do
         if core.id=="15"then v.pendingSeal=core._bloodlinePendingSym end
      end
   end
   assert(not pending() and (v.credit or v.gold>=v.price) and (stone or v.left>0))
   Run.issue(stone and "stone_spin" or "spin",{input=v,plan=plan,stone=stone},function()
      local a=not stone and arm(v,plan) or {}
      assert(Run.start(false),"Spin admission refused")
      local cost=v.credit and 0 or v.price
      local extra=a.double and 200 or 0
      local receipt={gold=coins,cost=cost,extra=extra,armed=a,credits=freeSpinCredits}
      assert(coins==v.gold-cost-extra,"Spin charge changed")
      -- A zero quote (e.g. core 31) spends an ordinary slot without
      -- consuming a credit or increasing the paid-spin counter.
      if v.credit then assert(freeSpinCredits==v.credits-1,"No credit spent")
      elseif cost>0 then assert(lastSpinWasPaid and lastPaidSpinCost==cost,"Unexpected paid spin")
      else assert(not lastSpinWasPaid and freeSpinCredits==v.credits,"Unexpected zero quote")end
      receipt.paid=paidSpinsInWave
      assert(receipt.paid==v.paid+(cost>0 and 1 or 0),"Paid spin counter changed")
      -- A core prompt may charge first and start the reels later.
      -- The previous slot.result.checked can stay true in that interval.
      if slot.spin.active then
         receipt.started=0
         if a.hammer then
            receipt.hammer=stripPlan(plan.target)
            stop(receipt.hammer,0)
         end
      end
      return receipt
   end,function(r,age)
      if not r.started then
         if not slot.spin.active then return end
         r.started=age
         if r.armed.hammer then r.hammer=stripPlan(plan.target)end
      end
      if r.hammer and not stop(r.hammer,age)then
         assert(slot.spin.active,"Hammer expired before planned stop")
         return
      end
      if slot.spin.active or not(slot.result and slot.result.checked)then return end
      if not stone and not v.credit and (spinCount~=v.total+1 or spinsInWave~=v.n)then return end
      assert((not not slot.result.isStoneSpin)==(not not stone),"Spin source changed")
      r.grid=Run.grid();r.total=spinCount;r.left=spinsLeft;r.index=spinsInWave
      if not stone then
         t.attempt=t.attempt+1;t.assist=true
      end
      return "accepted",r
   end,1800)
end
function Run.stone(t)
   if t.stone then
      if ui._stoneActivated and ui._stoneActivated.phase=="active" then
         Run.spin(t,t.stone);t.stone=nil
      end
      return true
   end
   for i=1,3 do
      local d=T.cardStone(ui,i)
      local q=d and ui._stoneQuests and ui._stoneQuests[d.key]
      local quest=q and Q.get(q)
      if quest and quest.completed and ui._ownedStones[i]==0 and not t.used[i] and T.canActivate(ui,Run.b,slot)then
         local p={stone=d.id,quest=q,pos=i,credits=freeSpinCredits}
         Run.issue("stone",p,function()
            assert(T.cardStone(ui,i).id==p.stone and T.useCard(i,d),"Stone rejected")
         end,function()
            if freeSpinCredits==p.credits+1 then
               t.used[i]=true;t.stone=p.stone
               return "accepted",{credits=freeSpinCredits}
            end
         end)
         return true
      end
   end
   return false
end
local function nudge()
   local col,direction,best
   for x=1,3 do
      if Run.nudge(x)then
         for d=1,(Run.owned("36")and -1 or 1),-2 do
            local sum=0
            for _,sym in ipairs({"W","A","S","M","H","D"})do
               local g=copy(slot.grid)
               if d==1 then g[3][x],g[2][x],g[1][x]=g[2][x],g[1][x],sym
               else g[1][x],g[2][x],g[3][x]=g[2][x],g[3][x],sym end
               for _,line in ipairs(slot:evaluateGrid(g))do
                  if line<6 or line==5+x then sum=sum+1 end
               end
               if S.isJackpotGrid(g)then sum=sum+100 end
            end
            if not best or sum>best then col,direction,best=x,d,sum end
         end
      end
   end
   if not col or best<6 and spinsLeft>0 and coins>=Run.price()then return end
   return {col=col,direction=direction,score=best}
end
function Run.assist(t)
   t.assist=false
   if S.isJackpotGrid(slot.grid)then return false end
   local w,code,target=Run.wave,Run.grid(),t.plan.target
   local plan
   if Run.machine=="blast"then
      local row
      if not M.blastable(slot.grid,target)then
         if Run.usable("41")then
            for i=1,3 do
               if code:sub(i*3-2,i*3):match("[^J]")==target and M.blastableRow(slot.grid,i)then row=i;break end
            end
         end
         if not row then return false end
      end
      if not row and not canUseBlastNow()then return false end
      plan={target=target,row=row}
   elseif Run.machine=="nudge" and ui._nudgeEnabled then plan=nudge()end
   if not plan then return false end
   plan.grid=code
   Run.issue(Run.machine,plan,function()
      if plan.col then
         assert(Run.nudge(plan.col) and slot:nudgeColumn(plan.col,{waveId=w,spentNudge=true,
            direction=plan.direction,cycle=false}),"Nudge refused")
         ui._nudgeUsedWaveId=w;ui._nudgeUsedSpinWaveId=w;ui._nudgeUsedSpinIndex=spinsInWave
      else
         if plan.row then K.hot_chili.setArmed(true,w)end
         local ok=canUseBlastNow() and slot:startBlast(target,{waveId=w,row=plan.row})
         if ok then
            ui._blastUsedWaveId=w
            if plan.row then K.hot_chili.consume(w)end
         end
         if plan.row then K.hot_chili.setArmed(false,w)end
         if not ok then return false end
      end
      return true
   end,function(accepted)
      if not accepted then return "stale"end
      if not slot.spin.active and slot.result and slot.result.checked then
         return "accepted",{grid=Run.grid(),wave=w}
      end
   end,900)
   return true
end
end
