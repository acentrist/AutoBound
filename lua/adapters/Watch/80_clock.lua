-- Accelerated sessions batch game updates between draws.
do
local tick=1/60
local budget=.030
local maximumGap=.050
-- Uncapped play uses the same steps as a high fixed target. It removes
-- the multiplier quota, never the wall-clock deadline or combat checks.
local uncapped=W.speed==nil
local largeSteps=uncapped or W.speed>=60
local allowBoost=uncapped or W.speed>=100
local revealCredit=uncapped and 1 or 1-1/W.speed
local function suspended()
   if W.done or W.manual or W.stopKey or not W.readyAt or love.keyboard.isDown("f8")then return true end
   if W.b and W.b.gameOver then return true end
   if phase=="menu"then
      local menu=package.loaded["src.ui.mainmenu"]
      return menu and menu.exitConfirm and menu.exitConfirm.active
   end
   return pauseOverlayState and pauseOverlayState.active or ui and ui.pauseOverlayState and ui.pauseOverlayState.active
end

-- A whole spin can fit between two draws. Sample the charge, every planned
-- Hammer stop and the pre-Torch board at update frequency. Never infer a win.
local function reels()
   local p=W.pending
   if p then
      if p.name~="hammer_stop"and not (p.up and (p.name=="spin"or p.name=="stone_spin"or p.name=="nudge"))then return end
      W.frame=W.frame+1
      W.poll()
      if W.pending or p.name=="nudge"then return end
   end
   local t=W.turn
   if t and t.active and t.active.armed and t.active.armed[Expedition.menus.coreIds.HammerOfFate]and slot.spin and slot.spin.active then
      W.frame=W.frame+1
      W.frameTime=tick
      W.finishSpin(t)
      if W.pending then W.poll()end
   end
end

-- Only roster operations can chain without a fresh draw. Other routes
-- need a new set of targets, prices, cards or equipped-core rectangles.
local roster={absorb_drag=true,intake=true,place=true,absorb_mode=true}
local function nextTransfer()
   W.frame=W.frame+1
   W.poll()
   if W.pending or W.done then return end
   local b,t=W.b,W.turn
   if not t or uiLocked or phase~="spin"or b.endless.doorDepth or b.classSelect
      or b.awakeningModal or (ui._coreSelect and ui._coreSelect.active)
      or W.replace or t.active or t.assist or W.spinning()then return end
   if t.intake then
      W.imprint(t)
   elseif not t.separate and not b.imprintModal and #b.rosterUnits==#b.rosterSymbols
      and __slotCanPrepareBattlefieldNow()and W.surface()=="field"and not W.classes()then
      local deploy=t.phase=="deploy"
      if (deploy or t.phase=="spins")and not W.train(t,deploy)and deploy then W.place(t)end
   end
   if W.pending then W.poll()end
end
-- The renderer starts each of the three cards on its own wall clock.
-- Credit only a running animation with the extra time in this update.
-- The game still draws every card and enables the controls itself.
local function fieldTick(step)
   local h=ui and ui._coreSelect
   if h and h.active and h.mode~="detail"and h.offers and #h.offers==3 then
      local card=h.left and not h.left.done and h.left or h.mid and not h.mid.done and h.mid or h.right
      if card and card.done==false and type(card.started)=="number"then
         card.started=math.max(0,card.started-step*revealCredit)
      end
   end
   local p=W.pending
   if p and p.up and roster[p.name]then
      nextTransfer()
      -- The final donor can disappear before the game has refreshed
      -- spin admission after a jackpot. Let the field update again.
      return false
   end
   reels()
   -- A single update makes synchronous acknowledgements observable.
   -- Let the next draw refresh any geometry before the next action.
   if p and p.up and W.pending==p and not p.drawn and p.name~="nudge"and p.name~="spin"
      and p.name~="stone_spin"and p.name~="hammer_stop"then
      p.drawn=true
      return true
   end
end

-- Menu targets and the next purchase need a new draw. Avoid spending
-- the entire CPU budget advancing an idle screen between two choices.
local function readyToDraw()
   if not W.started then return W.simTime>=W.readyAt end
   if W.pending and W.pending.up and roster[W.pending.name]then return false end
   return not uiLocked and not (slot and W.spinning())
end

-- Slotbound clamps incoming combat steps at 0.1s. Large steps cost
-- control procs. Let the least protected contact set the pace of the
-- next update, including new spawns. One loose archer on a crowded
-- field needs a different margin than an unblinded solo Gatekeeper.
local openingEnd,formationEnd,lateWave=20,60,150
local specialistStart=1001
local battleStep=6*tick
local function doubleSpeed()return 2 end
local function tripleSpeed()return 3 end
local function coverage(b)
   local least,stun,living=math.huge,math.huge,0
   local bossBlind
   for _,enemy in ipairs(b.enemies or {})do
      -- A detached soul receives damage but cannot attack.
      if not enemy.isSoulSplit and (enemy.hp or 0)>0 then
         local blind=enemy.blindT or 0
         if enemy.isBoss then bossBlind=math.min(bossBlind or blind,blind)end
         least=math.min(least,blind)
         stun=math.min(stun,math.max(blind,enemy.stunT or 0))
         living=living+1
      end
   end
   if living==0 then return 0,0,0 end
   return least,stun,living,bossBlind
end
local function fieldStep()
   -- Hammer positions and the pre-Torch board need 60 Hz observations.
   local p,t=W.pending,W.turn
   local hammer=Expedition.menus.coreIds.HammerOfFate
   if not W.started or p and (p.name=="nudge"or p.name=="hammer_stop")
      or t and t.active and t.active.armed and t.active.armed[hammer]
      or t and t.armed and t.armed[hammer]then return tick end
   return 6*tick
end
local function stepFor(combat)
   if not largeSteps then return tick,1 end
   if not combat then return fieldStep(),1 end
   local seconds=W.b._waveTimeAcc or 0
   if W.wave<=openingEnd or seconds<2 then return tick,1 end
   if W.wave<=lateWave then
      return (W.wave<formationEnd and 2 or 3)*tick,1
   end
   local blind,stun,living,bossBlind=coverage(W.b)
   if living==0 then return battleStep,1 end
   -- A stunned Arch Shaman can still land a lethal area spell. Require
   -- Blind on the boss, while a stun still covers ordinary summons.
   if bossBlind and W.wave%50~=0 then blind=math.min(bossBlind,stun)end
   -- On an ordinary field, Earthquake can stun a crowd even though
   -- only one target is blind. Give fresh threats time to enter range.
   if not bossBlind and W.wave%50~=0 and seconds>=3 and (living>1 or stun>=2)then
      if allowBoost then
         if stun>=8 then return battleStep,3 end
         if stun>=2 then return battleStep,2 end
      end
      if stun>=1 then return battleStep,1 end
      -- After the support swaps begin, one loose enemy can wipe out
      -- the recruits. Recheck control every tick until coverage returns.
      if W.wave>=specialistStart then return tick,1 end
      return 3*tick,1
   end
   -- Gatekeepers keep the stricter all-enemy Blind check.
   if blind<2 then return tick,1 end
   if blind<4 then return 3*tick,1 end
   if blind<8 or not allowBoost then return battleStep,1 end
   if blind<12 then return battleStep,2 end
   return battleStep,3
end
function W.batchUpdates()
   if not W.fast or not love.update then return end
   W.simTime=0
   local update=love.update
   local credit=0
   local updating=false
   local function advance(dt,scale)
      W.simTime=W.simTime+dt
      updating=true
      local up=scale>1 and package.loaded["src.ui.upgrade"]
      if up and type(up.getBattleSpeedMultiplier)=="function"then
         -- Scope the multiplier to one synchronous battle update. Never
         -- change the selected speed, save options or any other callback.
         local getter=up.getBattleSpeedMultiplier
         up.getBattleSpeedMultiplier=scale==3 and tripleSpeed or doubleSpeed
         local ok,why=pcall(update,dt)
         up.getBattleSpeedMultiplier=getter
         if not ok then error(why,0)end
      else
         update(dt)
      end
      updating=false
   end
   local function batch(dt)
      if suspended()then
         credit=0
         return advance(dt,1)
      end
      local last=W.time()
      local deadline=last+budget
      local combat=W.inBattle
      local redrawAt=uncapped and not combat and W.simTime+W.pacing.menuSettle
      local native=1
      if not uncapped then
         credit=math.min(credit+dt*W.speed,maximumGap*W.speed)
         if combat and W.b.battleFastForward then
            native=math.max(1,math.min(3,W.b.battleFastForwardLevel or 1))
         end
      end
      while true do
         local step,scale=stepFor(combat)
         if not uncapped then
            local cost=step*scale*native
            if credit<cost then break end
            credit=credit-cost
         end
         advance(step,scale)
         if W.done then return end
         if combat then
            W.sampleBattle()
            if W.b.gameOver or W.b.mode~="battle"or W.b~=battlefield then break end
         elseif W.started then
            -- Let the driver acknowledge admission before running the battle.
            if W.b.mode~="spin"or W.b.gameOver or W.b~=battlefield then break end
            if fieldTick(step)then break end
         end
         if redrawAt and W.simTime>=redrawAt and readyToDraw()then break end
         if suspended()then break end
         local now=W.time()
         -- With no multiplier quota, a stalled timer must still yield.
         if now>=deadline or uncapped and now<=last then break end
         last=now
      end
   end
   local function wrapped(dt)
      local ok,err=pcall(batch,dt)
      if not ok then
         W.failed(err)
         if updating then error(err,0)end
      end
   end
   love.update=wrapped
   return function()
      if love.update==wrapped then love.update=update end
   end
end
end
