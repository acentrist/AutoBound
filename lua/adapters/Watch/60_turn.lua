-- Advance a single observed stage per render. No second game loop.
do
local function speed()
   local b=W.b
   if b.battleFastForward==false then return 1 end
   local n=b.battleFastForwardLevel or (b.battleFastForward and 2 or 1)
   assert(n==1 or n==2 or n==3,"Unknown native battle speed")
   return n
end
local function battle()
   local current=speed()
   if current==3 then
      if W.fast~=W.wave then
         W.fast=W.wave;W.record("speed",{native=3})
         W.status("battle 3x",true)
      end
      W.status("battle 3x")
      return
   end
   W.present("battle speed")
   local p=W.button(W.b,"_battleFastForwardButtonRect battleFastForwardRect _fastForwardRect")
        or W.button(ui,"_battleFastForwardButtonRect _battleFastForwardRect")
   if not p then return W.wait("3x button")end
   W.click("speed",p,{before=current},function()
      if speed()~=current then return {after=speed()}end
   end,function()return W.b.mode=="battle"and speed()==current end)
end
local function admit()
   local b=W.b
   W.present("start battle")
   local v=W.view()
   if #v.units==0 then return W.wait("a deployed fighter")end
   assert(v.used<=W.limit and b.wave.id==W.closed and not b.imprintModal and not b.classSelect
          and not b.awakeningModal and not ui._shopMode and not W.spinning(),"Unsafe battle entry")
   local p=W.button(ui,"_battleStartRect _startBattleButtonRect")or W.button(b,"battleStartRect")
   if not p then return W.wait("battle start button")end
   local shield=not not b._earlyBaseShieldUsed
   local offer={wave=W.wave,units=#v.units,paid=v.used,gear=v.gear,cores=W.inventory(),
                roster=v.units,gold=coins,essence=jungsu}
   W.click("battle",p,offer,function()
      if b.mode~="battle"then return end
      assert(b.wave.id==W.wave,"Battle number changed")
      W.inBattle=W.wave
      W.startedBattle=W.time()
      W.shield=shield
      local ids,entered
      ids,W.paid,entered=W.admission(v.units)
      local line=W.lineup(entered)
      W.line=("slots %d/%d | Phantom %d | Seraph %d | Overlord %d | followers %d | dual archers %d"):format(
         line.paid,W.limit,line.phantom,line.seraph,line.overlord,line.followers,line.dual)
      return {wave=b.wave.id,hp=b.baseHP,ids=ids,fighters=#W.paid,lineup=line}
   end,function()return b.mode=="spin"and not W.spinning()and #b.rosterUnits==#v.units end,15)
end
local function settle()
   local b=W.b
   assert(W.wave==W.inBattle and b.wave.id==W.wave,"Unknown wave settlement")
   local terminal=not not b.gameOver
   local shield=not W.shield and not not b._earlyBaseShieldUsed
   local lost=0
   for _,u in ipairs(W.paid or {})do if not u.alive then lost=lost+1 end end
   local result=W.notice
   local resolved,breach
   if type(b._waveResolvedVictory)=="boolean"then resolved=b._waveResolvedVictory end
   if type(b._waveEnemyBreached)=="boolean"then breach=b._waveEnemyBreached end
   if result then
      assert(not W.repeated and result.wave==W.wave and not (terminal and result.victory),
             "Wave result conflicts with observed battle")
   end
   W.pressure=W.dropped or shield or result and not result.victory or #W.paid>0 and 2*lost>=#W.paid
   local short=W.fast~=W.wave
   local outcome=terminal and "defeat"or (W.dropped or shield)and "damage"or "no base loss"
   W.record("closed",{wave=W.wave,hp=W.hp,outcome=outcome,shield=shield,short=short,
                      fighters=#W.paid,lost=lost,pressure=W.pressure,hpDrop=not not W.dropped,
                      notice=result,resolved=resolved,breach=breach,
                      elapsed=W.time()-W.startedBattle,terminal=terminal})
   W.notice=nil
   W.closed=W.wave;W.inBattle=nil;W.turn=nil;W.paid=nil;W.dropped=false
   W.status((result and (result.victory and "won"or "lost")or "finished").." - "..outcome,true)
   W.line=nil
   if terminal then W.finish("defeat");return end
   if W.waves>0 and W.closed>=W.waves then W.finish("horizon");return end
   W.wave=W.closed+1
   W.waitSince=W.time()
   W.enter("new wave")
end
function W.observe()
   local b=W.b
   assert(rawequal(b,battlefield) and b.stage==1 and b.endless and not b.sandboxMode,"Stage changed")
   if W.hp~=b.baseHP then
      if W.hp>b.baseHP then W.dropped=true end
      W.record("hp",{before=W.hp,hp=b.baseHP})
      W.hp=b.baseHP
   end
   if W.inBattle and (b.gameOver or b.mode=="spin")and not W.pending then settle()end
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
   if W.turn and W.turn.active and W.turn.active.armed["26"]and slot.spin and slot.spin.active then
      W.finishSpin(W.turn);return
   end
   if uiLocked then return W.wait("preparation")end
   local intro=scrollIntroAnim
   if intro and intro.slideState and intro.slideState~="done"then return W.wait("intro")end
   if not W.turn then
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
   if #b.rosterSymbols~=#b.rosterUnits then return W.wait("unit arrival")end
   if W.classes()then return end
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
