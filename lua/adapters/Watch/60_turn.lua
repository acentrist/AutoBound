-- Observe game settlement before preparing the next wave.
do
local Core=Expedition.menus.coreIds
-- Read the game clock at update frequency. Some builds clear it before
-- drawing the post-battle field. Ignore unavailable timing information.
function W.sampleBattle()
   local seconds=W.b._waveTimeAcc
   if W.timing and type(seconds)=="number"and seconds>W.timing.game and seconds<math.huge then
      W.timing.game=seconds
   end
end
local function speedReport()
   local m=W.timing
   if not m then return ""end
   local elapsed=W.time()-W.startedBattle
   if elapsed<=0 or m.game<=0 then return ""end
   return (" | %.1fs in %.2fs (%.1fx)"):format(m.game,elapsed,m.game/elapsed)
end
local function battle()
   local current=W.b.battleFastForwardLevel
   if W.b.battleFastForward==false then current=1 end
   if current~=1 and current~=2 and current~=3 then current="unknown"end
   local changed=W.observedSpeed~=current
   if changed then
      W.observedSpeed=current
      W.record("speed",{native=current,observed=true})
   end
   W.sampleBattle()
   local label=current=="unknown"and "battle"or "battle (native "..current.."x)"
   W.status(label..(changed and ""or speedReport()),changed)
end
local function admit()
   local b=W.b
   W.present("start battle")
   if W.fast and not __slotCanStartBattleNow()then return W.wait("battle admission")end
   local v,team,raw=W.view()
   if #v.units==0 then return W.wait("a deployed fighter")end
   assert(v.used<=W.limit and b.wave.id==W.closed and not b.imprintModal and not b.classSelect
          and not b.awakeningModal and not ui._shopMode and not W.spinning(),"Unsafe battle entry")
   local shield=not not b._earlyBaseShieldUsed
   local positions=W.formation(v,team)
   for _,p in ipairs(positions)do
      local u=assert(raw[p.id])
      p.placedX,p.placedY=u.x,u.y
   end
   local offer={wave=W.wave,units=#v.units,paid=v.used,gear=v.gear,cores=W.inventory(),
                roster=v.units,positions=positions,gold=coins,essence=jungsu}
   W.issue("battle","ready",offer,function()
      if b.mode~="battle"then return end
      assert(b.wave.id==W.wave,"Battle number changed")
      W.inBattle=W.wave
      W.startedBattle=W.time()
      W.timing={game=0,prep=W.preparingSince and W.startedBattle-W.preparingSince}
      W.shield=shield
      local ids,entered,atEntry
      ids,W.paid,entered,atEntry=W.admission(v.units)
      local line
      line,W.recruiterSlot=W.lineup(entered)
      W.line=("slots %d/%d | Phantom %d | Seraph %d | Overlord %d | dual archers %d"):format(
         line.paid,W.limit,line.phantom,line.seraph,line.overlord,line.dual)
      return {wave=b.wave.id,hp=b.baseHP,ids=ids,fighters=#W.paid,lineup=line,atEntry=atEntry}
   end,function()return b.mode=="spin"and not W.spinning()and #b.rosterUnits==#v.units end,15,nil,function()
      assert(__slotCanStartBattleNow(),"Battle no longer available")
      __slotRequestManualBattleStart(true)
   end)
end
local function settle()
   local b=W.b
   assert(W.wave==W.inBattle and b.wave.id==W.wave,"Unknown wave settlement")
   local terminal=not not b.gameOver
   local shield=not W.shield and not not b._earlyBaseShieldUsed
   local lost=0
   for _,u in ipairs(W.paid or {})do if not u.alive then lost=lost+1 end end
   local resolved,breach
   if type(b._waveResolvedVictory)=="boolean"then resolved=b._waveResolvedVictory end
   if type(b._waveEnemyBreached)=="boolean"then breach=b._waveEnemyBreached end
   local loss=resolved==false
   W.pressure=W.dropped or shield or loss or #W.paid>0 and 2*lost>=#W.paid
   local outcome=terminal and "defeat"or (W.dropped or shield)and "damage"or "no base loss"
   W.record("closed",{wave=W.wave,hp=W.hp,outcome=outcome,shield=shield,
                      fighters=#W.paid,lost=lost,pressure=W.pressure,hpDrop=not not W.dropped,
                      resolved=resolved,breach=breach,
                      elapsed=W.time()-W.startedBattle,terminal=terminal})
   W.closed=W.wave;W.inBattle=nil;W.turn=nil;W.paid=nil;W.recruiterSlot=nil;W.dropped=false
   local prep=W.timing and W.timing.prep
   local cost=prep and (" | prep %.2fs"):format(prep)or ""
   W.status("finished - "..outcome..cost..speedReport(),true)
   W.timing=nil
   W.preparingSince=W.time()
   W.line=nil
   W.observedSpeed=nil
   if terminal then W.finish("defeat");return end
   if W.waves>0 and W.closed>=W.waves then W.finish("horizon");return end
   W.wave=W.closed+1
   W.waitSince=W.time()
   W.enter("new wave")
end
function W.observe()
   local b=W.b
   assert(rawequal(b,battlefield) and b.stage==1 and b.endless and not b.sandboxMode,"Stage changed")
   W.checkSkippedNudge()
   if W.hp~=b.baseHP then
      if W.hp>b.baseHP then W.dropped=true end
      W.record("hp",{before=W.hp,hp=b.baseHP})
      W.hp=b.baseHP
   end
   if W.inBattle and (b.gameOver or b.mode=="spin")and not W.pending then settle()end
end
-- Only bypass shopping and rolls on a fresh field. A partial manual
-- turn or a pending Stone must go through the usual preparation checks.
local function canDeploy(t)
   if W.hp~=W.profile.hp or W.dropped or W.pressure or W.pending
      or t.stone or t.active or t.assist or t.promotion or t.intake or t.separate
      or t.spins~=0 or spinsInWave~=0 or freeSpinCredits~=0 or next(t.stones)or next(t.armed)
      or ui._shopMode or ui._stoneMode or ui._stoneActivated or ui._manualCoreTargetingKey
      or W.b.absorbMode or not W.grid()or not __slotCanStartBattleNow()then return false end
   local pilot=Expedition.pilot
   if not pilot.coresReady(W.inventory())then return false end
   local v,team=W.view()
   return v.used==v.limit and pilot.finishedTraining(team)
end
function W.drive()
   local b=W.b
   if b.mode=="battle"then
      assert(W.inBattle==W.wave,"Battle started outside the preparation flow")
      battle()
      return
   end
   assert(not b.gameOver,"Unexpected terminal screen")
   if phase~="spin"or b.mode~="spin"then return W.wait("preparation")end
   if pauseOverlayState and pauseOverlayState.active or ui.pauseOverlayState and ui.pauseOverlayState.active then
      return W.wait("resume game",300)
   end
   if W.turn and W.turn.active and W.turn.active.armed[Core.HammerOfFate]and slot.spin and slot.spin.active then
      W.finishSpin(W.turn);return
   end
   if uiLocked then
      if W.turn and W.turn.active then return W.wait("reel payout",W.pacing.spinTimeout)end
      return W.wait("preparation")
   end
   local intro=scrollIntroAnim
   if intro and intro.slideState and intro.slideState~="done"then return W.wait("intro")end
   if not W.turn then
      W.preparingSince=W.preparingSince or W.time()
      W.turn={phase="stones",spins=0,stones={},armed={},placed={}}
      W.record("state",{begin=W.wave,gold=coins,essence=jungsu,hp=W.hp})
      W.present("preparation")
   end
   local t=W.turn
   if b.endless.doorDepth then W.door();return end
   if b.imprintModal or t.intake then W.imprint(t);return end
   if b.classSelect or b.awakeningModal then W.classes();return end
   if W.finishSpin(t)then return end
   if W.spinning()then return W.wait("reel payout",60)end
   if W.cores()then return end
   if intro and intro.countdownModalPending then return W.wait("core countdown")end
   if not ui._shopMode and not ui._stoneMode and not t.stone and not __slotCanPrepareBattlefieldNow()then
      return W.wait("field controls")
   end
   if #b.rosterSymbols~=#b.rosterUnits then return W.wait("unit arrival")end
   if W.classes()then return end
   if t.phase=="stones"and canDeploy(t)then
      W.status("Training complete | Deploying without spins",true)
      t.phase="deploy"
   end
   if t.phase=="stones"then
      if W.stone(t)then return end
      t.phase="hire"
   end
   if t.phase=="hire"then
      if W.hire(t)then return end
      t.phase="shop"
   end
   if t.phase=="shop"then
      if W.shop(t)then return end
      if not W.grid()then return W.wait("starting board")end
      W.plan()
      t.phase="spins"
   end
   if t.phase=="spins"then
      if W.assist(t)then return end
      if t.spins<6 then
         if W.train(t,false)then return end
         if W.canSpin()then W.spin(t);return end
      end
      t.phase="deploy"
   end
   if t.phase=="deploy"then
      if W.train(t,true)or W.place(t)then return end
      admit()
   end
end
end
