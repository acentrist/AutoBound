-- F8 yields to native controls without disconnecting the launcher.
-- F9 reads the current screen again. Never replay a suspended command.
do
function W.pause(reason)
   W.release()
   W.clearInput()
   local p=W.pending
   if p and p.up and p.name=="menu_resume"then W.resumed=true end
   W.manual=true
   W.preparingSince,W.timing=nil,nil
   W.pending,W.stopKey,W.resumeKey=nil,nil,nil
   W.status(reason.." | Manual control | Press F9 to resume AutoBound",true)
end

local function resumeField()
   local b=assert(battlefield,"Wait for the field")
   assert(not W.started or rawequal(W.b,b),"The original run is no longer active")
   assert(b.stage==1 and b.endless and (b.endless.stage or 1)==1 and b.endless.seed
          and not b.sandboxMode and ui and not ui._blastEnabled,"Stage 1 Endless with Nudge required")
   assert(not b.gameOver and b.baseHP>0,"Run over")
   assert(not (pauseOverlayState and pauseOverlayState.active or ui.pauseOverlayState and ui.pauseOverlayState.active),
          "Close the pause menu first")
   if not W.started and W.resume then return W.startContinuation()end
   local combat=b.mode=="battle"
   assert(combat or b.mode=="spin","Wait for preparation or battle")
   local closed=b.wave.id-(combat and 1 or 0)
   assert(closed>=W.closed and closed%1==0,"Wave changed unexpectedly")
   if W.waves>0 and closed>=W.waves then
      W.wave=closed
      W.finish("horizon")
      return
   end
   if not combat then
      assert(not (b.imprintModal or ui._manualCoreTargetingKey or ui._stoneMode
             or ui._coreSelect and ui._coreSelect.active and ui._coreSelect.mode=="detail"),
             "Finish the open selection first")
      assert(not (uiLocked or W.spinning()or slot.isNudging and slot:isNudging()
             or #b.rosterUnits~=#b.rosterSymbols),"Wait for the current action to finish")
      for _,u in ipairs(b.rosterUnits)do assert(not u._held,"Release the held unit first")end
   end
   local t=closed==W.closed and W.turn or {}
   local sameBattle=combat and W.inBattle==b.wave.id
   if not sameBattle then W.recruiterSlot=nil end
   local damaged=b.baseHP<(W.hp or b.baseHP)
   if closed>W.closed then
      W.pressure=W.dropped or damaged or b._waveResolvedVictory==false
      W.dropped=false
   elseif damaged then W.dropped=true end
   W.b=b;W.limit=W.profile.paidSlots;W.lastDiscount=W.profile.lastDiscount
   W.wave=closed+1;W.closed=closed;W.hp=b.baseHP
   W.field()
   W.started=true
   W.line,W.replace,W.hand,W.turnCounterWait,W.observedSpeed=nil,nil,nil,nil,nil
   if combat then
      if not sameBattle then
         W.inBattle=W.wave;W.startedBattle=W.time()
         W.paid={};W.shield=not not b._earlyBaseShieldUsed
      end
      W.turn=nil
   else
      W.inBattle,W.paid=nil,nil
      -- Rebuild the plan from live stock, units and spin counters. Preserve
      -- the current wave's spending limits and completed one-shot decisions.
      W.turn={phase=ui._shopMode and "shop"or "stones",spins=spinsInWave or 0,
              stones=t.stones or {},armed={},placed={},hired=t.hired,shopStep=t.shopStep,promotion=t.promotion,
              shopped=not ui._shopMode and t.shopped,banned=t.banned,hammered=t.hammered,
              nudgeSkipped=t.nudgeSkipped and ui._nudgeUsedWaveId~=W.wave,redeemed=t.redeemed}
   end
end

local function resume()
   W.check()
   if phase=="menu"and not W.started then
      local a=package.loaded["src.ui.flow"].machine_select.state
      assert(not a.pick,"Close the rate-up picker first")
      W.favorites,W.standChecked,W.resumeShown=nil,nil,nil
      -- A manually accepted dialog briefly exposes the old stage controls.
      if W.readyAt then W.readyAt=math.max(W.readyAt,W.clock()+W.pacing.menuSettle)end
   else
      assert(phase=="spin"or battlefield and battlefield.mode=="battle","Wait for the field")
      resumeField()
      W.readyAt=W.clock()
   end
   if W.done then return end
   W.clearInput()
   W.manual=nil
   W.waitSince=W.time()
   W.status("AutoBound resumed",true)
end

function W.manualFrame()
   if not W.manual then
      if not W.stopKey and not love.keyboard.isDown("f8")then return false end
      W.pause("AutoBound paused")
      return true
   end
   if W.started and W.b.gameOver then W.finish("defeat");return true end
   if W.started and (phase=="menu"or not rawequal(W.b,battlefield))then
      W.finish("operator","Left the original run")
      return true
   end
   if W.resumeKey then
      W.resumeKey=nil
      local ok,why=pcall(resume)
      if not ok then W.status("Manual control | "..W.explain(why).." | Press F9 to retry",true)end
   elseif W.recent and W.time()-W.recent>=5 then W.status(W.task)end
   return true
end
end
