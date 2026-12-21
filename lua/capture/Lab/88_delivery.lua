-- Play the installed reward update on a fresh environment. All display,
-- account, storage, UI and audio dependencies are inert substitutes.
do
payoutDriver=function(env,s,b,ui,stone,profile)
  local main=dependencyOf(love.update,"spawnWinningLineUnits jackpotPrismStep winSeq")
  local unit=dependencyOf(env.spawnWinningLineUnits,"battlefield spawn specialJackpot5th")
  assert(getfenv(unit)==env,"Unstaged summon dependency")
  local up=module("ui.upgrade")
  -- The ordinary start callback reads the same internal warning flag
  -- that the frame update sets after counting occupied roster slots.
  -- withSession restores this transient table between independent cases.
  local blink
  if profile then
    local start=dependencyOf(s.onSpinEnd,"startSpin prepareSpin paidSpinsInWave")
    for i=1,debug.getinfo(start,"u").nups do
      local _,v=debug.getupvalue(start,i)
      if type(v)=="table"and v.speedHz and v.minAlpha and v.maxAlpha then
        assert(not blink,"Ambiguous slot warning")
        blink=v
      end
    end
    assert(blink,"Missing slot warning")
    ui.slotBlink=copy(assert(_G.ui.slotBlink))
  end
  local linked=false
  local function replace(v,has)
    if blink and v==blink then linked=true;return blink end
    if has then
      if v==unit then return v end
      if has("battlefield wave")and debug.getinfo(v,"u").nups==0 then return privateHandler(v,env,replace)end
      return never
    end
    if v==Q then return Q end
    if v==up then return profile or {getMaxUnitBonus=zeroCost}end
    if v==C then return copy(C)end
    if type(v)=="table"then
      local t={active=false,t=0,alpha=0,dur=.3,fadeIn=.3,state="done",ampPx=0,pulseT=0}
      for k,x in next,v do
        if type(k)=="string" and t[k]==nil then
          if type(x)=="number"then t[k]=0 elseif type(x)=="boolean"then t[k]=false
          elseif type(x)=="function"then t[k]=never end
        end
      end
      return t
    end
    if type(v)=="number"then return 0 end
    if type(v)=="boolean"then return false end
  end
  local update=privateHandler(main,env,replace)
  assert(not profile or linked,"Detached update lost its roster warning")
  local blank=setmetatable({},{__index=function()return never end})
  local allowed={["src.game.cores"]=K,["src.game.item"]=I,["src.game.quest"]=Q,
    ["src.game.machines"]=M,["src.game.luck"]=L,["src.game.stone"]=stone or T,["src.game.endless"]=E,["src.data.constants"]=C,
    ["src.ui.widgets"]={shader_warmup=blank},["src.ui.effects"]={stone_slot_aura=blank},
    ["src.ui.flow"]={core_select=blank,awakening=blank},["src.ui.screen"]={mixA=0,shake={enabled=never}}}
  if stone then allowed["src.data.randomoption"]=R end
  env.require=function(k)return allowed[k]or blank end
  local function idle()
    return {active=false,t=0,x=0,y=0,dur=.2,state="done",alpha=0,progress=1,hovered=false,fade=0,amp=0}
  end
  for name in ("Tutorial StartupSplash Controller EditionNotice AudioDeviceRouter UnitSpawnFX "..
        "CoreSelectFlow Render2 PauseMotion SuddenDeathAlertBanner"):gmatch("%S+")do env[name]=blank end
  for name in ("displayModeTransition stageIntroBanner symbolOddsTooltipState menuSettingsOverlayState "..
          "menuPlayTransition waveTimer slotBgAnim coreBgAnim coreNumAnim slotBlink spinShake spinPressShake "..
          "slotBgJitter spinGoldDenyFX spinCountdown slotSway slotBgSquash slotBookIconState upgradeTransition "..
          "jackpotBannerState countupAnim heartIdle screenLineShake heartShake coinAnim jungsuAnim "..
          "unitSpawnBannerState coreScrollTooltipState infoOverlayState itemInfoOverlayState shopOverlayState "..
          "absorbGlowAnim spinLeftTooltipState spinStickAnim lineHitSquash"):gmatch("%S+")do env[name]=idle()end
  for name in ("addJungsuPopup reconcileWindowActivityState __slotSettingsUpdateScroll "..
         "__slotRunCheckpointTick updateStageIntroBanner updateBgmMix updateMenuPlayTransition "..
         "updateMenuSettingsOverlay updateStoneSlotModFade stopSlotMachineSounds triggerSlotWinEffects"):gmatch("%S+")do
    env[name]=nothing
  end
  env.phase="spin";env.stage=1;env.currentStage=1;env.countdownModalTriggered=true
  env.canOpenCoreSelectionCountdownModal=never;env.__slotForfeitAvailable=never;env.__slotCanStartBattleNow=never
  env.ensureMenuSettingsOverlayState=function()return env.menuSettingsOverlayState end
  env.love.mouse={getPosition=function()return 0,0 end,isDown=never}
  env.love.system={getOS=function()return "Windows"end}
  env.frameCount=0;env.heartbeatT=0;env.heartAnimY=0
  env.screenScale=1;env.screenScaleX=1;env.screenScaleY=1;env.screenOffsetX=0;env.screenOffsetY=0
  env.mouseX=0;env.mouseY=0;env.W=1280;env.H=720;env.virtual={W=1280,H=720}
  env.screenShake={active=false,t=0,dur=.2,x=0,y=0,ampPx=0,freq=0}
  env.slotBgSquash.ampByLine={};env.slotBgSquash.byLine={}
  env.WindowActivityState={};env._sfxTimers={};env.coinPopups={};env.jungsuPopups={};env.hpPopups={}
  env.unitSpawnBannerState.queue={}
  ui._nudgeEnabled=true;ui._coreSelect={active=false};ui.pauseOverlayState=idle()
  ui.phase="spin";ui.mode="spin";ui.screen="game";ui.update=nothing;ui.virtual=env.virtual
  ui.coreBackground={};ui.scrollIntroAnim=idle();ui.loadedAssets={}
  ui.prepareClassSelectionModalAssets=nothing;ui.addCoinPopup=nothing
  ui.getOwnedUnitCount=function()return profile and b:getOwnedUnitCount()or #b.rosterSymbols end
  ui._itemPanelCooldown=0;ui._itemPanelClickPop={};ui._itemPanelShapeRipple={};ui._itemPanelRipple={}
  ui.countupAnim=env.countupAnim;ui.menuSettingsOverlayState=env.menuSettingsOverlayState
  local current
  local original=env.spawnWinningLineUnits
  env.spawnWinningLineUnits=function(result,line,sym,n,opts,...)
    local row={step=result.winSeq.i,line=line,sym=sym,n=n,special=opts and opts.specialJackpot5th==true or false}
    table.insert(current.calls,row)
    local function record(start,...)
      if stone and result.stonePack and result.stonePack.pick then
        -- The native Omen selection makes the addition later.
        assert(#b.rosterSymbols==start,"Immediate grant with a pending choice")
        row.deferred=true
        return ...
      end
      assert(#b.rosterSymbols-start==n,"Unexpected line grant size")
      if row.special and sym~="Joker"then
        for j=start+1,#b.rosterSymbols do
          local entry=assert(b.rosterSpawnMeta[j])
          assert(b.rosterSymbols[j]==sym and entry.grade=="prism" and entry.gradeChance==0,
                 "Special line did not grant a guaranteed Prism")
          current.guaranteed[j]=row.step
        end
      end
      return ...
    end
    local first=#b.rosterSymbols
    return record(first,original(result,line,sym,n,opts,...))
  end
  local function drain()
    local seq=s.result.winSeq
    current={code=gridString(s.grid),calls={},members={},initial=env.jungsu,award=false,guaranteed={}}
    local count=#b.rosterSymbols
    if seq and seq.active then
      current.steps=copy(seq.steps)
      for i=1,450 do
        update(1/30)
        current.frames=i
        if not seq.active then break end
      end
      assert(not seq.active,"Unfinished reward")
      current.award=seq.jackpotAwarded==true
      current.extras={}
      for _,row in ipairs(s.result._coreExtraSpawns or {})do
        current.extras[#current.extras+1]=take(row,"sourceKey sym count consumed")
      end
    end
    current.essence=env.jungsu
    for i=count+1,#b.rosterSymbols do
      local v=b.rosterSpawnMeta[i]
      current.members[#current.members+1]={symbol=b.rosterSymbols[i],grade=v.grade,chance=v.gradeChance,
               marker=v.specialJackpot5th==true,forcedStep=current.guaranteed[i]}
    end
    current.guaranteed=nil
    return current
  end
  return drain,update,blink
end
local function paidExample(reset,env,start,nudge,args)
 local s,b,ui=reset(args.ids or {"07"},200)
 b.sandboxMode=false
 if args.prefill then b:spawn("A",args.prefill,{grade="normal"})end
 if args.x2 then assert(K.setX2Armed(true,spinFixture(s,ui,41,1)))end
 local captured={}
 observed(function(watch)
   for _,k in ipairs({"prepareSpin","applyWinPostEvaluate","applyPostEvaluate","onSpinResult"})do
     watch(K,k,function()captured[#captured+1]=k end)
   end
 end,function()plannedBoard(start,s,args.code)end)
 local drain=payoutDriver(env,s,b,ui)
 local seen={gold=env.coins,at=#b.rosterSymbols,log=captured,config=args}
 seen.draw=drain()
 if s._witchTorchPending then
   assert(s:resolveWitchTorchReroll(41),"Torch rejected")
   for i=1,35 do s:update(.1)end
   seen.torch=drain()
 end
 if args.col and not seen.draw.award then
   local ok,why=nudge(args.col)
   if not ok then seen.gate=why
   else
     assert(s:nudgeColumn(args.col,{waveId=41,spentNudge=true,direction=1,cycle=false}))
     for i=1,35 do s:update(.1)end
     seen.nudge=drain()
   end
 end
 return seen
end

suites.payout_delivery=function()
 return withSession("nudge",function(reset,env,start,price,nudge)
   local out={}
   local function example(name,code,ids,prefill)
      local rows={}
      out[name]=rows
      for mul=1,2 do
        rows[mul]=paidExample(reset,env,start,nudge,{code=code,ids=ids or {"07"},x2=mul==2,prefill=prefill})
      end
   end
   for _,t in ipairs(ordinary)do
     example(t.."9",t:rep(9))
     for k=1,9 do example(t.."@"..k,("J"):rep(k-1)..t..("J"):rep(9-k))end
   end
   for _,code in ipairs({"WWJJJAWWJ","JJJJJJJJJ","WWWWWWAWW","WWWAAAMMM","WWWAMDHAS","WWAAMWHDW"})do
     example(code,code)
   end
   for _,ids in ipairs({{"07","20"},{"07","22"},{"07","20","22"},{"07","20","22","30"}})do
     for _,code in ipairs({"WJWWWWWWW","JJJJJJJJJ","WWWWWWWWW","WJJJJJJJJ","WWJJJAWWJ"})do
       example(table.concat(ids," ").."/"..code,code,ids)
     end
   end
   for _,n in ipairs({1,20,25,30,50})do example("prior"..n,"WWWWWWWWW",nil,n)end
   return out
 end)
end
-- No success filtering. The first spin ends one cell short. The incoming
-- symbol and Torch reroll remain random and no base draw is discarded.
suites.payout_followups=function()
 return withSession("nudge",function(reset,env,start,price,nudge)
   local out={}
   for _,sym in ipairs({"W","M","D"})do
    for _,mode in ipairs({"nudge","torch"})do
     local records={}
     out[sym.."/"..mode]=records
     for n=1,36 do
       local k=(n-1)%3+1
       local code=sym:rep(5+k).."A"..sym:rep(3-k)
       local cfg={code=code,ids={"07",mode=="nudge" and "39" or "27"},
                  x2=n%2==0,col=mode=="nudge" and k or nil}
       records[n]=paidExample(reset,env,start,nudge,cfg)
     end
    end
   end
   return out
 end)
end
end
