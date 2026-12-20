-- Both the preceding spin and the measured spin run the game's installed
-- start, evaluation and settlement callbacks. Stop the payout animation once
-- the game has built the sequence. Do not enqueue real roster or UI rewards.
do
local function advance(s)
 for t=1,35 do s:update(.1)end
 assert(s.result.checked and not s.spin.active,"Unsettled spin")
end
local function payPhase(s,target,rec,prefix)
 local seq=s.result.winSeq
 local won=false
 if seq and seq.active then
   rec[prefix.."Lines"]=#seq.steps
   if s:sequenceJackpot(seq)then
     rec[prefix.."Award"]=true
     local p=s:jackpotPrismStep(seq)
     if p then
       local step=assert(seq.steps[p])
       rec[prefix.."Step"]=step.sym
       won=step.sym==target
       if won then rec[prefix.."Multiplier"]=assert(s._coreSpinMods.rewardMul)end
     end
   end
   seq.active=false
 end
 rec[prefix]=gridString(s.grid)
 return won
end
local function resolveSession(s,target,w,rec,tag)
 local direct=payPhase(s,target,rec,tag)
 local reroll=false
 if s._witchTorchPending then
   assert(s:resolveWitchTorchReroll(w),"Torch did not resolve")
   advance(s)
   reroll=payPhase(s,target,rec,tag.."Torch")
   assert(not s._witchTorchPending,"Repeated Torch")
 end
 return direct and tag or reroll and tag.."Torch" or nil
end
local function activeRow(s,target)
 if M.blastable(s.grid,target)then return nil,true end
 local code=gridString(s.grid)
 for i=1,3 do
   local line=code:sub(3*i-2,3*i)
   if line:match("[^J]")==target and M.blastableRow(s.grid,i)then return i end
 end
end
local function sessionTrial(reset,env,start,nudge,cfg)
 local target=cfg.target
 local w=cfg.second and 41 or 40
 local s,b,ui=reset(cfg.ids,200,w)
 local trace={}
 local function allowed(id)
   return env.isManualCoreUsable(assert(K.getById(id)),K)
 end
 for j=1,cfg.offset do
   local c=spinContext(39,j==1,false,false)
   c.spinIndexInWave=j
   prepare(c)
 end
 local index=cfg.second and 1 or 3
 env.spinsInWave=index-1;env.spinsLeft=7-index;env.freeSpinCredits=4-index
 local c=spinFixture(s,ui,w,index);c.isPaidSpin=false
 assert(allowed("12") and K.selectOldCrownSymbol(target,c),"Cannot select Crown")
 assert(start(false))
 advance(s)
 trace.setupStep=resolveSession(s,target,w,trace,"setup")
 if not cfg.second then
   K.onBattleStart({waveId=40,remainingBaseSpins=env.spinsLeft,gold=env.coins})
   K.onBattleEnd({waveId=40,victory=true})
   b.wave.id=40;b.endless.wave=41
   env.spinsInWave=0;env.spinsLeft=6;env.freeSpinCredits=3
 end
 trace.before=gridString(s.grid)
 if cfg.machine=="blast"then
   local row,symbol=activeRow(s,target)
   if not cfg.chili then row=nil end
   local usable,reason=env.canUseBlastNow()
   trace.beforeBlast=usable and "ok" or assert(reason)
   if row and allowed("41")then
     K.hot_chili.setArmed(true,41)
     usable,reason=env.canUseBlastNow()
   elseif row then row=nil end
   if usable and (symbol or row)then
     local ok,why=s:startBlast(target,{waveId=41,row=row})
     if ok then
       ui._blastUsedWaveId=41
       trace.blastMode=row and "row" or "symbol"
       if row then K.hot_chili.consume(41)end
       advance(s)
       trace.blastStep=resolveSession(s,target,41,trace,"blast")
     else trace.rejection=why or "rejected"end
   end
 end
 local ctx=spinFixture(s,ui,41,cfg.second and 2 or 1)
 ctx.isPaidSpin=false
 trace.prepared=gridString(s.grid)
 if allowed("04")then
   for _,sym in ipairs(ordinary)do
     if sym~=target and trace.prepared:find(sym) and K.selectBanStampSymbol(sym,ctx)then
       trace.ban=sym;break
     end
   end
 end
 absorbCore(target)
 if cfg.double then assert(allowed("07") and K.setX2Armed(true,ctx),"Cannot arm X2")end
 assert(start(false),"Targeted spin refused")
 local m=assert(s._coreSpinMods)
 trace.forced=#m.forceCells;trace.jokers=#m.forceJokerCells
 trace.spore=m.sporeSymbol
 trace.cost=200-env.coins;trace.reward=m.rewardMul
 trace.weight=C.slot.symbolWeights[target]
 advance(s)
 trace.returnWeight=C.slot.symbolWeights[target]
 trace.kept=s._coreSpinMods and s._coreSpinMods.rewardMul
 trace.outcome=resolveSession(s,target,41,trace,"draw")
 if cfg.machine=="nudge"and not trace.outcome then
    local code=gridString(s.grid)
    local _,miss=code:gsub("[^"..target.."J]","")
    if miss==1 then
     local k=code:find("[^"..target.."J]")
     local col=1+(k-1)%3
     if k>=7 or (k<=3 and cfg.reverse)then
       local can,why=nudge(col)
       if can then
         local opt={waveId=41,spentNudge=true,direction=k>=7 and 1 or -1,cycle=false}
         local ok,reason=s:nudgeColumn(col,opt)
         if ok then
           ui._nudgeUsedWaveId=41;ui._nudgeUsedSpinWaveId=41;ui._nudgeUsedSpinIndex=env.spinsInWave
           advance(s)
           trace.outcome=resolveSession(s,target,41,trace,"assist")
         else trace.rejection=reason or "nudge declined"end
       else trace.rejection=why or "nudge blocked"end
     end
    end
 end
 trace.last=gridString(s.grid)
 return trace
end
local function trialGroup(cfg)
 local function group()
   return {trials=0,wins=0,draw=0,torches=0,drawTorch=0,nudges=0,assist=0,assistTorch=0,total=0,
           weights={},extra={},payoutLines={},targets={},multiplierSum=0,steps=0,traces={}}
 end
 local result={config=cfg,applied=0,blasts=0,rows=0,gate={},bans={},jokers={},restored={},costs={},
               flags={},rejections={},setupStep=0,blastStep=0,setupTorch=0,blastTorch=0,active=group(),other=group()}
 local function flag(key,condition)
   if not condition then addCount(result.flags,key)end
 end
 return withSession(cfg.machine,function(reset,env,start,price,nudge)
  for i=1,cfg.trials do
    local t=sessionTrial(reset,env,start,nudge,cfg)
    if t.beforeBlast then addCount(result.gate,t.beforeBlast)end
    if t.blastMode then result.blasts=result.blasts+1 end
    if t.blastMode=="row"then result.rows=result.rows+1 end
    if t.spore==cfg.target then result.applied=result.applied+1 end
    local g=t.spore and result.active or result.other
    g.trials=g.trials+1
    if t.rejection then addCount(result.rejections,t.rejection)end
    local mult=cfg.double and 2 or 1
    flag("reward",t.reward==mult and t.kept==mult)
    flag("armed",t.cost==200*(mult-1))
    flag("forced",t.forced==3)
    flag("spore",not t.blastMode and not t.spore or t.blastMode and t.spore==cfg.target)
    flag("ban",not t.ban or t.prepared:find(t.ban))
    flag("first",cfg.second or not t.blastMode)
    addCount(result.costs,tostring(t.cost))
    addCount(result.bans,t.ban or "-")
    addCount(result.jokers,tostring(t.jokers))
    addCount(result.restored,("%.8f"):format(t.returnWeight))
    addCount(g.weights,("%.8f"):format(t.weight))
    for _,k in ipairs({"setupStep","blastStep","setupTorch","blastTorch"})do
      if t[k]then result[k]=result[k]+1 end
    end
    if t.drawLines then g.wins=g.wins+1 end
    if t.drawTorch then g.torches=g.torches+1 end
    if t.assist then g.nudges=g.nudges+1 end
    local winning=t.outcome
    if winning then
      g.total=g.total+1
      g[winning]=g[winning]+1
      flag("stepReward",t[winning.."Multiplier"]==mult)
      g.multiplierSum=g.multiplierSum+t[winning.."Multiplier"]
      if #g.traces<5 then g.traces[#g.traces+1]=t end
    end
    for _,name in ipairs({"draw","drawTorch","assist","assistTorch"})do
      if t[name]then
        local lines=t[name.."Lines"]or 0
        addCount(g.payoutLines,name..":"..lines)
        if t[name.."Award"]then addCount(g.extra,name)end
        if t[name.."Step"]then
          addCount(g.targets,t[name.."Step"])
          g.steps=g.steps+1
        end
      end
    end
  end
  return result
 end)
end
suites.session_trials=function()
 local out={}
 local function test(key,ids,second,offset,symbol,amount)
   status("session "..key)
   local cfg={ids={},double=ids:find("07")~=nil,reverse=ids:find("36")~=nil,
              chili=ids:find("41")~=nil,machine=ids:find("45")and "blast" or "nudge",
              second=second or false,offset=offset or 0,target=symbol or "W",trials=amount or 10000}
   for x in ids:gmatch("%d+")do table.insert(cfg.ids,x)end
   out[key]=trialGroup(cfg)
 end
 local reference="04 07 12 13 15 19 22 39"
 local candle="04 07 12 15 19 22 27 39"
 local reverse="04 07 12 15 19 27 36 39"
 local blast="04 07 12 15 19 22 27 45"
 local hot="04 07 12 15 22 27 41 45"
 local aligned="04 07 12 14 15 19 27 39"
 local alignedBlast="04 07 12 14 15 27 41 45"
 test("reference",reference)
 test("torchCandle",candle)
 test("torchReverse",reverse)
 test("torchReverseSingle","04 12 15 19 22 27 36 39")
 test("blastFirst",blast)
 test("blastSecond",blast,true)
 test("hotSecond",hot,true)
 test("hotBlack","04 07 12 15 19 27 41 45",true)
 test("hotSingle","04 12 13 15 22 27 41 45",true)
 test("tornCandle",aligned,false,4)
 test("tornReverse","04 07 12 14 15 19 27 36",false,4)
 test("tornSingle","04 12 14 15 19 27 36 39",false,4)
 test("tornBlast","04 07 12 14 15 22 27 45",true,4)
 test("tornHot",alignedBlast,true,4)
 test("tornHotSingle","04 12 14 15 22 27 41 45",true,4)
 test("tornOff",aligned)
 test("tornHotOff",alignedBlast,true)
 for _,target in ipairs({"M","D"})do
   test("reference"..target,reference,false,0,target,5000)
   test("reverse"..target,reverse,false,0,target,5000)
   test("hot"..target,hot,true,0,target,5000)
   test("torn"..target,aligned,false,4,target,5000)
   test("tornHot"..target,alignedBlast,true,4,target,5000)
 end
 return out
end
end
