-- Practice owns a fresh title process until it closes. Disk, achievement
-- and score endpoints stay muted, including the game's quit callback.
do
local function protect()
   local fs=love.filesystem
   local block=assert(mutePractice)
   local save=module("save")
   local achievements=module("game.achievements")
   assert(type(save.save)=="function" and type(E.noteDefeat)=="function")
   assert(type(__slotTakeRunCheckpoint)=="function" and type(__slotRunCheckpointTick)=="function")
   assert(type(fs.setIdentity)=="function")
   -- Startup has already loaded the ordinary title. Keep subsequent filesystem
   -- operations away from that identity even if a future handler changes.
   local id="AutoBoundPractice"
   fs.setIdentity(id)
   assert(fs.getIdentity()==id,"Practice filesystem unavailable")
   fs.setIdentity=function(name)
      if name==id then return true end
      practiceWrites.identity=(practiceWrites.identity or 0)+1
      return false
   end
   for _,key in ipairs({"write","append","remove","createDirectory"})do
      fs[key]=block("filesystem",true)
   end
   save.save=block("save",true)
   __slotTakeRunCheckpoint=block("checkpoint",false)
   __slotRunCheckpointTick=block("checkpointTick",false)
   E.noteDefeat=block("record",nil)
   for _,key in ipairs({"setSlot","clearSlot","markTribesSeen"})do
      E[key]=block("record",nil)
   end
   for key,value in pairs(achievements)do
      if type(key)=="string" and type(value)=="function" and
          (key:match("^on%u") or key=="unlock" or key=="update")then
         achievements[key]=block("achievement",nil)
      end
   end
   local reporter=block("report",nil)
   local report=package.loaded["src.game.run_report"]
   if type(report)=="table"then
      for key,value in pairs(report)do if type(value)=="function"then report[key]=reporter end end
   end
   package.loaded["src.game.run_report"]=setmetatable({},{__index=function()return reporter end})
   Run.data.isolated=true
end
local function side(t,k)
   if type(t)~="table"then return end
   local v=t[k]
   if type(v)=="boolean"or type(v)=="number"or type(v)=="string"then return v end
   if v then return type(v)end
end
function Run.quick()
   local b=Run.b or battlefield
   return {phase=phase,mode=b.mode,wave=b.wave and b.wave.id,hp=b.baseHP,terminal=b.gameOver or false,
     awakening=not not BattleStartGuard.awakeningWaits(b),awakeningModal=not not b.awakeningModal,coinPopups=#(coinPopups or {}),
     corePending=not not module("ui.flow").core_select.hasPending(ui),introCount=side(scrollIntroAnim,"spinCountdown"),
     coins=coins,essence=jungsu,left=spinsLeft,index=spinsInWave,free=freeSpinCredits,
     paid=paidSpinsInWave,count=#(b.rosterUnits or {}),queued=#(b.rosterSymbols or {}),
     board=side(slot,"state"),spinning=side(slot.spin,"active"),checked=side(slot.result,"checked"),
     intro=side(scrollIntroAnim,"slideState"),timer=side(waveTimer,"state"),manual=side(waveTimer,"manualStart"),
     deadline=side(waveTimer,"countdown"),core=side(ui._coreSelect,"active"),modal=side(scrollIntroAnim,"countdownModalPending"),
     pause=side(ui.pauseOverlayState,"active"),shop=side(ui,"_shopMode"),stone=side(ui,"_stoneMode"),
     class=not not b.classSelect,imprint=not not b.imprintModal,win=side(winSeq,"active"),
     sequence=side(slot.result and slot.result.winSeq,"active"),refresh=side(ui._shopRefreshAnim,"phase"),
     overlay=side(shopOverlayState,"active"),blink=side(slotBlink,"active"),prompt=side(ui._coreMsg,"phase"),
     banner=side(jackpotBannerState,"active"),spinCount=spinCount,commit=side(pendingBattle,"deferStart"),
     activated=side(ui._stoneActivated,"phase"),phaseStep=Run.turn and Run.turn.stage,
     locked=side(_G,"uiLocked"),pending=side(pendingBattle,"active"),door=side(b.endless,"doorDepth"),
     ready=not not __slotCanStartBattleNow(),prepare=not not __slotCanPrepareBattlefieldNow()}
end
local function guarded(frame)
   local ok,err=xpcall(frame,debug.traceback)
   if not ok then
      local safe,snap=pcall(Run.quick)
      if safe then Run.record("paused",snap)end
      local msg=tostring(err):gsub("\\","/"):gsub("[A-Za-z]:/[^\n]-/([^/\n]+%.lua:)","%1")
      Run.finish("paused",msg:sub(1,1100))
   end
end
local function observeHP()
   local hp=Run.b.baseHP
   if Run.hp~=hp then
      if Run.hp>hp then Run.dropped=true end
      Run.record("hp",{before=Run.hp,after=hp,wave=Run.closed+1})
      Run.hp=hp
   end
end
local function observeBattle()
   local b=Run.b
   local old=assert(b.onWaveEnd)
   b.onWaveEnd=function(event,...)
      assert(not Run.landed and event.waveId==Run.closed+1,"Out of order settlement")
      local result=take(event,"duration waveId allyDeaths victory")
      observeHP()
      result.hp=b.baseHP
      result.shield=not not b._earlyBaseShieldUsed
      if Expedition.vanguard then Run.checkSurvivors(result)end
      Run.record("settlement",result)
      Run.landed=result
      local reply=old(event,...)
      observeHP()
      return reply
   end
end
local function start()
   assert(phase=="menu" and not E.isActive(battlefield),"Need a fresh title")
   assert(type(restartGameSession)=="function" and type(__slotRequestManualBattleStart)=="function")
   assert(not next(K.exportState()),"Title has an active core loadout")
   assert(type(E.isUnlocked)=="function" and E.isUnlocked(),"Stage 1 Endless unavailable")
   assert(type(Run.drive)=="function","Missing action driver")
   protect()
   local up=module("ui.upgrade")
   stage=1;currentStage=1;CurrentStage=1
   difficulty=3
   Run.limit=5+up.getMaxUnitBonus()
   Run.closed=0
   Run.record("launch",{stage=1,slots=Run.limit,prism=up.isPrismOpen(),machine=M.assist()})
   restartGameSession({targetPhase="spin",skipIntro=true,endless=true})
   local b=assert(battlefield)
   assert(phase=="spin" and b.wave.id==0 and #b.rosterUnits==0,"Unexpected initial field")
   assert(E.isActive(b) and b.endless,"Expected active Endless")
   assert(b.stage==1 and stage==1 and (b.endless.stage or b.stage)==1,
      "Stage mismatch "..tostring(b.stage).."/"..tostring(stage).."/"..tostring(b.endless.stage))
   assert(not b.sandboxMode,"Unexpected sandbox")
   Run.b=b
   Run.start=dependencyOf(slot.onSpinEnd,"startSpin prepareSpin paidSpinsInWave")
   Run.price=dependencyOf(Run.start,"getLastSpinDiscount getSpinPriceFlatReduction")
   Run.nudge=dependencyOf(isManualCoreUsable,"getNudgeSpinIndex used_this_spin")
   Run.promote=dependencyOf(b.handleClick,"classSelect ru pendingChoice choiceAllowed")
   Run.machine=M.assist()
   Run.data.profile={map=b.endless.seed,stage=b.stage,difficulty=b.difficulty,hp=b.baseHP,
      machine=Run.machine,gold=coins,essence=jungsu,slots=Run.limit,prism=up.isPrismOpen(),
      redraws=coreFreeRerollsRemaining,items=getItemInventoryCapacity()}
   observeBattle()
   Run.wave=1
   Run.hp=b.baseHP
   Run.record("start",{state=Run.quick(),options=Run.options,policy=Run.policy})
   status("practice started Stage 1")
end
local function advance(dt)
   if Run.finished then return end
   Run.step=Run.step+1
   Run.original(dt)
   local b=Run.b
   assert(love.filesystem.getIdentity()=="AutoBoundPractice","Practice identity changed")
   assert(rawequal(battlefield,b) and not b.sandboxMode,"Practice field replaced")
   observeHP()
   if Run.step==2 or Run.step==60 or Run.step==240 or Run.step%1800==0 or
      Run.pending and Run.step-Run.pending.start==120 then Run.record("state",Run.quick())end
   if Run.poll()then return end
   if Run.landed and (b.mode~="battle" or b.gameOver)then
      Run.closed=Run.landed.waveId
      Run.record("closed",{wave=Run.closed,hp=b.baseHP,victory=Run.landed.victory,
                  terminal=not not b.gameOver,coins=coins,essence=jungsu,followers=Run.followers()})
      status(("practice W%d %s hp=%s"):format(Run.closed,Run.landed.victory and "won" or "lost",b.baseHP))
      Run.landed=nil;Run.turn=nil;Run.wave=Run.closed+1;Run.waitDraw=Run.frame
      if b.gameOver then Run.finish("defeat");return end
      if Run.closed>=Run.waves then Run.finish("horizon");return end
   end
   if b.gameOver then error("Unobserved defeat")end
   assert(E.isActive(b) and b.stage==1 and stage==1 and (b.endless.stage or b.stage)==1,"Stage changed")
   if b.mode=="battle"then
      assert(Run.admitted==Run.wave,"Unrequested battle")
      Run.battleSteps=(Run.battleSteps or 0)+1
      assert(Run.battleSteps<=(Run.waves>1000 and 600000 or 108000),"Battle time limit")
   elseif b.mode=="spin" and not Run.landed and (not Run.waitDraw or Run.frame>Run.waitDraw)then
      Run.battleSteps=0
      Run.drive()
   end
end
function Run.activate(info)
   assert(info.phase=="menu" and not info.active,"Practice requires a fresh title")
   love.update=function(dt)
      if Run.finished then return end
      guarded(function()
         Run.frame=Run.frame+1
         if Run.frame%20==0 then
            local stop=io.open(base.."stop.txt","r")
            if stop then stop:close();Run.finish("operator");return end
         end
         if not Run.b then
            Run.original(dt)
            if Run.now()-Run.began>=2 then start()end
            return
         end
         local started=Run.now()
         for i=1,Run.steps do
            advance(Run.steps==1 and dt or 1/60)
            if Run.finished or Run.now()-started>.035 then break end
         end
      end)
   end
end
end
