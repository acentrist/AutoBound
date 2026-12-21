-- Both the preceding spin and the measured spin run the game's installed
-- start, evaluation and settlement callbacks. The credit study stops at
-- sequence construction. The funded study also settles each target jackpot
-- into the detached roster to measure the guaranteed and ordinary grants.
local payoutDriver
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
   if won and rec.deliver then
      rec.receipt=rec.deliver(prefix)
      rec.deliver=nil
   else seq.active=false end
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
-- Look for a one-step finish, or two downward shifts on the same reel.
-- Never inspect the unrevealed random symbol.
local function assists(s,env,ui,nudge,allowed,cfg,trace)
 local target=cfg.target
 local pattern="[^"..target.."J]"
 local function movement(code)
   local j=code:find(pattern)
   if not j then return end
   local nextOff=code:find(pattern,j+1)
   if not nextOff then
      if j>=7 then return j-6,1,false end
      if j<=3 and cfg.reverse then return j,-1,false end
   end
   if cfg.rebound and j>=4 and j<=6 and
     (not nextOff or (nextOff==j+3 and not code:find(pattern,nextOff+1)))then
       return j-3,1,true
   end
 end
 local function rotate()
    if not cfg.cube or not allowed("25")then return end
    for i=1,2 do
      for j=1,2 do
        local plan=K.trickster_cube.plan(s.grid,i,j)
        local proposal=gridString(plan.finalGrid)
        if movement(proposal)then
           local ok,reason=K.trickster_cube.use(s,i,j,41)
           if not ok then trace.rejection=reason or "cube declined";return end
           trace.rotation={i,j}
           advance(s)
           assert(gridString(s.grid)==proposal,"Changed rotation")
           trace.outcome=resolveSession(s,target,41,trace,"cube")
           return
        end
      end
    end
 end
 local function shift(col,dir,follow)
    local can,why=nudge(col)
    if not can then trace.rejection=why or "nudge blocked";return false end
    local opts={waveId=41,spentNudge=not follow,direction=dir,cycle=false,isReboundAxisFollowup=follow}
    local ok,reason=s:nudgeColumn(col,opts)
    if not ok then trace.rejection=reason or "nudge declined";return false end
    ui._nudgeUsedWaveId=41;ui._nudgeUsedSpinWaveId=41;ui._nudgeUsedSpinIndex=env.spinsInWave
    advance(s)
    trace.outcome=resolveSession(s,target,41,trace,follow and "rebound" or "assist")
    return true
 end
 if not movement(gridString(s.grid))then rotate()end
 if trace.outcome then return end
 local col,dir,twice=movement(gridString(s.grid))
 if not col then return end
 trace.reel=col;trace.direction=dir
 if shift(col,dir,false)and twice and not trace.outcome then
    local after=gridString(s.grid)
    if after:find(pattern)==6+col and not after:find(pattern,7+col)then
      shift(col,dir,true)
    end
 end
end
local function sessionTrial(reset,env,start,nudge,cfg)
 local target=cfg.target
 local w=cfg.second and 41 or 40
 local s,b,ui=reset(cfg.ids,cfg.funded and cfg.second and 0 or 200,cfg.funded and 40 or w)
 local trace={}
 local function settle()
   settleEntry(env,b)
   b.onWaveEnd({waveId=40,victory=true,duration=20,allyDeaths=3})
   b.endless.wave=41
   trace.grant=env.coins
   assert(env.spinsInWave==0 and env.freeSpinCredits==0 and env.spinsLeft==6 and env.spinCost==100)
 end
 local function allowed(id)
   return env.isManualCoreUsable(assert(K.getById(id)),K)
 end
 if cfg.funded then
   b.sandboxMode=false;b.gameOver=false;b._endlessGold=0
   env.freeSpinCredits=0;env.spinsInWave=2;env.spinsLeft=4;env.paidSpinsInWave=2;env.spinCost=200
   trace.charges=setRound(env,b,{winBonus=0,refund=0})
 end
 -- For simultaneous fifth and sixth triggers, distribute the supplied
 -- earlier counter advances over distinct waves of at most six spins.
 local pending=cfg.offset
 while pending>0 do
   local w=40-math.ceil(pending/6)
   local count=(pending-1)%6+1
   for j=1,count do
     local c=spinContext(w,j==1,false,false)
     c.spinIndexInWave=j
     prepare(c)
   end
   if w<39 then
     K.onBattleStart({waveId=w,remainingBaseSpins=6-count,gold=0})
     K.onBattleEnd({waveId=w,victory=true})
   end
   pending=pending-count
 end
 local index=cfg.second and 1 or 3
 if cfg.funded then
   if cfg.second then settle()end
 else
   env.spinsInWave=index-1;env.spinsLeft=7-index;env.freeSpinCredits=4-index
 end
 local c=spinFixture(s,ui,w,index);c.isPaidSpin=cfg.funded or false
 assert(allowed("12") and K.selectOldCrownSymbol(target,c),"Cannot select Crown")
 assert(start(false))
 advance(s)
 trace.setupStep=resolveSession(s,target,w,trace,"setup")
 if cfg.funded and not cfg.second then
   settle()
 elseif not cfg.second then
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
 ctx.isPaidSpin=cfg.funded or false
 trace.prepared=gridString(s.grid)
 if allowed("04")then
   for _,sym in ipairs(ordinary)do
     if sym~=target and trace.prepared:find(sym) and K.selectBanStampSymbol(sym,ctx)then
       trace.ban=sym;break
     end
   end
 end
 if cfg.funded then
   b.onAbsorb({victim={sym=target,grade="normal",rank=1,absorbLV=1,randomOptions={}}})
   trace.cash=env.coins
 else
   absorbCore(target)
 end
 if cfg.double then assert(allowed("07") and K.setX2Armed(true,ctx),"Cannot arm X2")end
 assert(start(false),"Targeted spin refused")
 local m=assert(s._coreSpinMods)
 trace.forced=#m.forceCells;trace.jokers=#m.forceJokerCells
 trace.spore=m.sporeSymbol
 trace.gold=m.goldenCell~=nil
 if cfg.funded then
   trace.baseCost=trace.cash-env.coins-(cfg.double and 200 or 0)
   trace.left=env.coins
   trace.remaining=env.spinsLeft
   trace.paid=env.paidSpinsInWave
   trace.nextPrice=env.spinCost
   trace.cost=cfg.double and 200 or 0
 else trace.cost=200-env.coins end
 trace.reward=m.rewardMul
 trace.weight=C.slot.symbolWeights[target]
 advance(s)
 trace.returnWeight=C.slot.symbolWeights[target]
 trace.kept=s._coreSpinMods and s._coreSpinMods.rewardMul
 if cfg.funded then
    trace.deliver=function(prefix)
       local delivery=payoutDriver(env,s,b,ui)()
       local r={phase=prefix,grants=#delivery.members,targets=0,guaranteed=0,award=delivery.award}
       for _,unit in ipairs(delivery.members)do
          if unit.symbol==target and unit.grade=="prism"then
             r.targets=r.targets+1
             if unit.forcedStep then r.guaranteed=r.guaranteed+1 end
          end
       end
       return r
    end
 end
 trace.outcome=resolveSession(s,target,41,trace,"draw")
 if cfg.machine=="nudge"and not trace.outcome then
   assists(s,env,ui,nudge,allowed,cfg,trace)
 end
 trace.deliver=nil
 trace.last=gridString(s.grid)
 return trace
end
local function trialGroup(cfg)
 local function group()
   return {trials=0,wins=0,draw=0,torches=0,drawTorch=0,nudges=0,assist=0,assistTorch=0,cube=0,cubeTorch=0,rebound=0,reboundTorch=0,total=0,
           weights={},extra={},payoutLines={},targets={},multiplierSum=0,steps=0,traces={}}
 end
 local result={config=cfg,applied=0,blasts=0,rows=0,gate={},bans={},jokers={},restored={},costs={},
               flags={},rejections={},setupStep=0,blastStep=0,setupTorch=0,blastTorch=0,active=group(),other=group()}
 local function flag(key,condition)
   if not condition then addCount(result.flags,key)end
 end
 if cfg.funded then
    result.money={};result.sample={};result.winsOnSetup=0
    result.extras={cube=0,rebound=0}
    result.receipts={};result.breakdown={}
 end
 return withSession(cfg.machine,function(reset,env,start,price,nudge)
  for i=1,cfg.trials do
    local t=sessionTrial(reset,env,start,nudge,cfg)
    if cfg.funded then
       local prior=t.setupLines and "win" or "loss"
       local blast=t.blast and (t.blastLines and "win" or "loss")or "none"
       local state=table.concat({prior,blast,t.baseCost},"/")
       addCount(result.breakdown,state)
       if t.receipt then
          local r=t.receipt
          flag("delivery",r.award and r.phase==t.outcome and r.guaranteed==t.reward)
          addCount(result.receipts,table.concat({r.phase,r.guaranteed,r.targets,r.grants},"/"))
       elseif t.outcome then flag("unpaid",false)end
       if t.setupLines then result.winsOnSetup=result.winsOnSetup+1 end
       local key=table.concat({t.grant,t.cash,t.baseCost,t.cost,t.left,t.remaining,t.paid,t.nextPrice},"/")
       addCount(result.money,key)
       if t.cube then
          result.extras.cube=result.extras.cube+1
          if not result.rotation then result.rotation=t end
       end
       if t.rebound then
          result.extras.rebound=result.extras.rebound+1
          if not result.follow then result.follow=t end
       end
       if i<=2 then result.sample[i]=t end
    end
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
    local golden=false
    for _,id in ipairs(cfg.ids)do
       if id=="23"and(cfg.offset+2)%5==0 then golden=true end
    end
    flag("golden",t.gold==golden)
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
    for _,name in ipairs({"draw","drawTorch","assist","assistTorch","cube","cubeTorch","rebound","reboundTorch"})do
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
suites.funded_trials=function()
 local out={}
 local larger={reference=true,torchCandle=true,torchReverse=true,hotSecond=true,
               tornCandle=true,tornHot=true,tornOff=true,tornHotOff=true,hotTooth=true}
 local function test(key,ids,second,offset,symbol,amount)
   status("funded "..key)
   local cfg={ids={},funded=true,double=ids:find("07")~=nil,reverse=ids:find("36")~=nil,
              cube=ids:find("25")~=nil,rebound=ids:find("35")~=nil,
              chili=ids:find("41")~=nil,machine=ids:find("45")and "blast" or "nudge",
              second=second or false,offset=offset or 0,target=symbol or "W",trials=amount or (larger[key] and 18000 or 7400)}
   for x in ids:gmatch("%d+")do table.insert(cfg.ids,x)end
   out[key]=trialGroup(cfg)
 end
 local reference="04 07 12 13 15 19 22 39"
 local candle="04 07 12 15 19 22 27 39"
 local reverse="04 07 12 15 19 27 36 39"
 local hot="04 07 12 15 22 27 41 45"
 local aligned="04 07 12 14 15 19 27 39"
 local alignedBlast="04 07 12 14 15 27 41 45"
 test("reference",reference)
 test("torchCandle",candle)
 test("torchReverse",reverse)
 test("hotSecond",hot,true)
 test("tornCandle",aligned,false,4)
 test("tornHot",alignedBlast,true,4)
 test("tornOff",aligned)
 test("tornHotOff",alignedBlast,true)
 test("leafCandle","04 07 11 12 15 19 27 39")
 test("leafHot","04 07 11 12 15 27 41 45",true)
 test("rebound","04 07 12 15 19 27 35 39")
 test("cube","04 07 12 15 19 25 27 39")
 test("cubeReverse","04 07 12 15 19 25 27 36")
 test("cubeBoth","04 07 12 15 19 25 27 35")
 test("reverseRebound","04 07 12 15 19 27 35 36")
 test("hotTooth","04 07 12 15 27 31 41 45",true)
 test("hotClock","04 07 12 15 16 27 41 45",true)
 test("clockCandle","04 07 12 15 16 19 27 39")
 test("reverseSingle","04 12 15 19 22 27 36 39")
 test("hotSingle","04 12 13 15 22 27 41 45",true)
 test("tornSingle","04 12 14 15 19 27 36 39",false,4)
 test("tornHotSingle","04 12 14 15 22 27 41 45",true,4)
 test("hotBlack","04 07 12 15 19 27 41 45",true)
 test("blastSecond","04 07 12 15 19 22 27 45",true)
 test("tornReverse","04 07 12 14 15 19 27 36",false,4)
 test("tornRebound","04 07 12 14 15 19 27 35",false,4)
 -- Candidates also covered by the direct jackpot screen and W1 paths.
 test("freshClover","04 07 12 13 15 19 22 30",false,0,"W",12000)
 test("goldOnly","04 07 12 13 15 19 22 23",false,3,"W",12000)
 test("tornSeed","04 07 12 13 14 15 19 22",false,4,"W",12000)
 test("tornSeedOff","04 07 12 13 14 15 19 22",false,0,"W",12000)
 test("tornGold","04 07 12 14 15 19 22 23",false,28,"W",12000)
 test("tornGoldNote","04 07 12 14 15 19 22 23",false,4,"W",12000)
 test("tornWild","04 07 12 14 15 19 22 27",false,4,"W",12000)
 test("tornWildOff","04 07 12 14 15 19 22 27",false,0,"W",12000)
 test("tornClover","04 07 12 14 15 19 22 30",false,4,"W",12000)
 for _,target in ipairs({"A","S","M","H","D"})do
   test("reference"..target,reference,false,0,target,5600)
   test("reverse"..target,reverse,false,0,target,5600)
   test("hot"..target,hot,true,0,target,5600)
   test("torn"..target,aligned,false,4,target,5600)
   test("tornHot"..target,alignedBlast,true,4,target,5600)
 end
 return out
end
end
