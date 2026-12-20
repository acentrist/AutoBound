-- Session callbacks wired at game startup. Call them only with synthetic data.
-- The menu slot supplies function references. Live balances, grids, unlocks and
-- player records are not copied. Executed on the title thread with no input.
local function withSession(machine,task)
 local h=assert(rawget(_G,"slot"),"No installed slot callbacks")
 local function contains(f,keys)
   if type(f)~="function" or debug.getinfo(f,"S").what~="Lua" then return false end
   local jitutil=require("jit.util")
   local refs={}
   for i=1,jitutil.funcinfo(f).gcconsts or 0 do
     local k=jitutil.funck(f,-i)
     if type(k)=="string"then refs[k]=true end
   end
   for k in keys:gmatch("%S+")do if not refs[k] then return false end end
   return true
 end
 -- Resolve by named gameplay dependencies. Ambiguous or missing methods fail
 -- the capture instead of calling an unrelated closure by upvalue position.
 local function dependency(f,keys)
   local found
   for i=1,debug.getinfo(f,"u").nups do
     local _,v=debug.getupvalue(f,i)
     if contains(v,keys)then assert(not found,"Ambiguous "..keys);found=v end
   end
   return assert(found,"Missing "..keys)
 end
 local start=dependency(h.onSpinEnd,"startSpin prepareSpin paidSpinsInWave")
 local price=dependency(start,"getLastSpinDiscount getSpinPriceFlatReduction")
 local nudge=dependency(_G.isManualCoreUsable,"getNudgeSpinIndex used_this_spin")
 dependency(_G.canInteractWithOldCrown,"locksBesideCores spinsLeft")
 local up=module("ui.upgrade")
 local env,functions={},{}
 local flags={}
 local function silent()end
 local function no()return false end
 local function zero()return 0 end
 local calls={
   isManualCoreUsable="locksCore getX2State",isManualCoreReady="isManualCoreUsable",
   canUseBlastNow="blastableSymbols need_spin",__slotHotChiliArmed="hot_chili",
   __slotHotChiliUsable="canUseBlastNow",__slotQueueWitchTorch="witch_torch",
   __slotHasGoldToothFreeSpin="gold_tooth",estimateWinPityFutureSpinCount="spinCostStep",
   __slotCoreAllyCount="battlefield",canInteractWithOldCrown="",
   canInteractWithCrookedFang="crookedFangSwap",__slotEchoShellContext="waveSpins",
   __slotUpdraftUsable="updraft_feather",__slotCanUseTricksterCube="canRotateTricksterCube",
   spawnWinningLineUnits="goldenLeverClaim joker_grin",handleNudgeComplete="onNudgeComplete",
   handleBlastComplete="blast_cart",__slotSpawnCoreExtra="ordinaryGradeRoll",
   __slotDrainCoreExtraSpawns="_coreExtraSpawns"
 }
 local checked={onWin="recordPaidWinningLines winSeq",onSpinEnd="spinCount spinsInWave",
                onWitchTorchComplete="followCrookedFangBoard",onNudgeComplete="onNudgeComplete",
                onBlastComplete="blast_cart"}
 local roots={start,price,nudge}
 for k,keys in pairs(calls)do
   assert(contains(_G[k],keys),"Changed session helper "..k)
   functions[k]=_G[k];roots[#roots+1]=_G[k]
 end
 for k,keys in pairs(checked)do
   assert(contains(h[k],keys),"Changed session callback "..k)
   roots[#roots+1]=h[k]
 end
 local modules={
   ["src.game.achievements"]={onSlotWin=silent,onClutchWin=silent},
   ["src.game.run_report"]={note=silent},
   ["src.game.endless"]=E,["src.game.cores"]=K,["src.game.stone"]=T,["src.game.machines"]=M,
   ["src.game.luck"]=L,["src.game.quest"]=Q,["src.data.constants"]=C
 }
 -- The game retains an unsettled paid loss in a shared upvalue until
 -- the next attempt. Reset between independent trials and on every exit.
 local locals,states={},{}
 local function restoreLocalState()
   for _,row in ipairs(locals)do
     local _,current=debug.getupvalue(row[1],row[2])
     if current~=row[3]then debug.setupvalue(row[1],row[2],row[3])end
   end
   for t,old in pairs(states)do
     for k in pairs(t)do t[k]=nil end
     for k,v in pairs(old)do t[k]=v end
   end
 end
 local function reset(set,ids,gold,w)
   restoreLocalState()
   for k in pairs(env)do env[k]=nil end
   Q.bind(nil,nil);Q.importState({});L.hidden.reset();L.pity.importState({})
   local b,ui=set(ids)
   ui.battlefield=b
   ui.slot=copy(C.slot);ui.slot.cols=3;ui.slot.rows=3;ui.slot.columns=3
   local s=S.new(ui)
   s.ui=ui;s:initGrid()
   s.grid=board("WASMDHAWM")
   b.wave.id=(w or 41)-1
   b.endless.wave=w or 41
   Q.bind(ui,b)
   local defaults={
     _G=env,ui=ui,slot=s,battlefield=b,math=math,unpack=unpack,ipairs=ipairs,pairs=pairs,pcall=pcall,
     next=next,type=type,tostring=tostring,table=table,error=error,assert=assert,string=string,tonumber=tonumber,
     select=select,setmetatable=setmetatable,rawget=rawget,
     playUnitEnteringSound=silent,stopRollingSound=silent,playRollingSound=silent,
     love={math=love.math,timer={getTime=zero}},
     require=function(k)return assert(modules[k],"Missing test module "..k)end,
     __slotNoteChaliceWin=silent,noteWinPitySpinEnd=silent,__slotTakeRunCheckpoint=silent,
     econ=copy(C.economy),spinCount=110,spinsInWave=0,spinsLeft=6,freeSpinCredits=3,paidSpinsInWave=0,
     spinCost=100,spinCostStep=50,coins=gold,jungsu=0,
     spinPressFX={},spinGoldDenyFX={},slotBgAnim={state="done"},spinCountdown={},
     uiLocked=false,canSpin=true,WinPity={shouldForceSpin=no,noteSpinResult=silent},
     triggerLineHitFX=silent,addCoinPopup=silent,jackpotBannerState={},slotBlink={}
   }
   for k,v in pairs(defaults)do env[k]=v end
   for k,v in pairs(functions)do env[k]=v end
   for k in pairs(checked)do s[k]=h[k]end
   ui.coins=gold;ui.addCoinPopup=silent;ui.addJungsuPopup=silent
   ui.monster={eyesShine={}};ui.monsterHeadAnim={}
   flags.last=0
   return s,b,ui
 end
 local original,getters={},{}
 local function stage(f)
   if original[f] or debug.getinfo(f,"S").what~="Lua"then return end
   original[f]=getfenv(f)
   for i=1,debug.getinfo(f,"u").nups do
     local _,v=debug.getupvalue(f,i)
     if type(v)=="function"then stage(v)else locals[#locals+1]={f,i,v}end
     -- Two animation records and the in-memory first-wave counter.
     if type(v)=="table" and (v.spins~=nil and v.won~=nil or v.sustainUntilBannerEnd~=nil or v.speedHz~=nil) and not states[v]then
       states[v]={}
       for k,x in pairs(v)do states[v][k]=x end
     end
   end
   setfenv(f,env)
 end
 local function run(set)
   for _,f in ipairs(roots)do stage(f)end
   for k,f in pairs({getLastSpinDiscount=function()return flags.last end,getSpinLuckForceWinProb=zero,
       getSpinLuckSuppressDelta=zero,getBlastMissDiscountEnabled=no,getNudgeMissDiscountEnabled=no,
       getMercContractExtraUses=zero,getNudgeEnabled=function()return true end})do
     getters[k]=assert(up[k]);up[k]=f
   end
   return task(function(ids,gold,w)return reset(set,ids,gold,w)end,env,start,price,nudge,flags)
 end
 local ok,result=pcall(function()
   return withLuck(function()return withQuests(function()return inMachine(machine,run)end)end)
 end)
 for f,old in pairs(original)do setfenv(f,old)end
 for k,old in pairs(getters)do up[k]=old end
 restoreLocalState()
 if not ok then error(result)end
 return result
end
