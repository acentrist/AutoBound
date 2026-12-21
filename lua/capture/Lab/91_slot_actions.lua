-- Bring up real reels, then submit explicit post-evaluation plans to their
-- game methods. No global input event or main reward callback is needed.
do
local function actualSpin(code,id,delay)
 local s,b,ui=labSlot()
 local c=spinFixture(s,ui,41,id=="09" and 3 or 1)
 local m=K.prepareSpin(c)
 forceGrid(m,code)
 local r=spinRun(s,m)
 c.grid=s.grid
 c.deferAnimation=delay
 c.isPlayerSpin=true
 return s,c,r,m
end
local function endBoard(s)
  local r=s.result
  local lines=s:evaluateGrid(s.grid)
  local out=take(r,"won _jackpot _twistedBellRerolled _completedCoreRespinPhase symbol checked _allowCorePostEvaluateChain _corePostEvaluateComplete _completedCoreRespinKey _magicLampShifted _doubleLedgerCascade _copycapApplied _twinCherriesApplied _crookedFangApplied _tricksterCube _luckyNailResolved")
  out.grid=gridString(s.grid)
  out.lines=copy(lines)
  out.reported=copy(r.winningLines)
  out.new=copy(r.newWinningLines)
  out.unpaid=copy(s:unpaidWinningLines(lines))
  return out
end

suites.swap_actions=function()
 return withCores(function(set)
   local out={}
   for _,code in ipairs({"WWAAMWHDW","WAWASMWHD","WASMDHAWM","WAASMHHMW","WWWAMDHAS","WWWWWWWWW","WJWAMDHAS","JJJJJJJJJ"}) do
     local r={fang={},cube={}};out[code]=r
     for i=1,3 do
       for j=1,3 do
         local k=i..","..j
         set({"21"})
         local s,c,x=actualSpin(code,"21",true)
         if not x.won then
           K.onVisibleSpinLoss(x,c)
           local q=K.beginCrookedFangSwap(i,j,c)
           local v={allowed=q~=nil and q~=false};r.fang[k]=v
           if q then
             v.move=take(q,"row col centerSymbol targetSymbol")
             v.completed=K.completeCrookedFangSwap(q,x,s.grid)~=nil
             v.final=endBoard(s)
             v.repeated=K.beginCrookedFangSwap(i,j,c) and true or false
           end
         end
         K.finishSpinModifiers()
         if i<3 and j<3 then
           set({"25"})
           local slot,ctx,res=actualSpin(code,"25",true)
           local v={};r.cube[k]=v
           if res.won then slot:recordPaidWinningLines(res.winningLines)end
           v.legal=slot:canRotateTricksterCube()
           local p=K.trickster_cube.plan(slot.grid,i,j)
           v.plan=gridString(p.finalGrid)
           v.completed=K.trickster_cube.use(slot,i,j,41) and true or false
           if v.completed then
             v.final=endBoard(slot)
             v.repeated=K.trickster_cube.use(slot,i,j,41) and true or false
           end
           K.finishSpinModifiers()
         end
       end
     end
   end
   return out
 end)
end

suites.respin_actions=function()
 return withCores(function(set)
   local out={}
   for _,id in ipairs({"01","02","03","06","09","17","24"})do
     local code=id=="17" and "WAWASMWHD" or id=="02" and "WWWAMDHAS" or "WWAAMWHDW"
     local series={code=code,rows={}};out[id]=series
     for n=1,60 do
       set({id})
       local s,c,r=actualSpin(code,id,true)
       assert(gridString(s.grid)==code)
       local row={};series.rows[n]=row
       local p=K.applyPostEvaluate(r,c)
       if id=="02" then
         local evt=assert(K.onSpinResult(r,c))
         row.lines=copy(evt.doubleLedgerCascade.lineIds)
         s:recordPaidWinningLines(r.winningLines)
         row.started=s:startDoubleLedgerCascade(row.lines)
       else
         row.plan=take(p,"key respinPhase row col newSymbol newWinsOnly direction guaranteedCount guaranteedLines firstLineCount secondLineCount choseSecond allowPostEvaluateChain")
         if id=="06" then
           local pick=p.candidates[1]
           row.pick=take(pick,"lineId symbol rerollCol lockedCells")
           row.choice=s:beginLuckyNailChoice(p.candidates)
           row.selected=s:selectLuckyNailCandidate(pick)
           row.waitTicks=10+n
           for _=1,row.waitTicks do s:update(1/60)end
           row.started=s:requestLuckyNailStop()
         elseif id=="24"then
           row.started=s:startMagicLampShift(p)
         elseif id=="17"then
           row.started=s:prepareCopycapMorph(p.row,p.col,p.newSymbol,p)
           row.released=s:releaseCopycapMorph()
         else
           local opts={coreKey=p.key,coreRespinPhase=p.respinPhase,twistedBellReroll=id=="01",
                       allowPostEvaluateChain=p.allowPostEvaluateChain,newWinsOnly=p.newWinsOnly}
           row.started=s:startMultiReelRespin(p.reels,opts)
         end
       end
       for _=1,210 do s:update(1/60)end
       row.final=endBoard(s)
       if id=="09"then
         c.grid=s.grid
         local p2=K.prepareGreedyTailRetry(s.result,c,1)
         row.retry=type(p2)=="table"
         if row.retry then
           row.retryPlan=take(p2,"key respinPhase choseSecond firstLineCount secondLineCount")
           row.startedAgain=s:startMultiReelRespin(p2.reels,{coreKey=p2.key,coreRespinPhase=p2.respinPhase,allowPostEvaluateChain=p2.allowPostEvaluateChain})
           for _=1,210 do s:update(1/60)end
           row.second=endBoard(s)
         end
       end
       K.finishSpinModifiers()
     end
   end
   return out
 end)
end

suites.loss_order=function()
 return withCores(function(set)
   local out={}
   local ids={"01","03","06","09","17","24"}
   for _,code in ipairs({"WWAAMWHDW","WAWASMWHD","WAWMWASWD","WASMDHAWM"})do
     local trials={};out[code]=trials
     local function run(selection,spin)
       set(selection)
       local s,b,ui=labSlot()
       local c=spinFixture(s,ui,41,spin)
       c.deferAnimation=true;c.isPlayerSpin=true
       s._coreSpinMods=K.prepareSpin(c)
       s.grid=unpackGrid(code)
       c.grid=s.grid
       local r=s:evaluateWin()
       assert(not r.won,code)
       local p=K.applyPostEvaluate(r,c)
       K.finishSpinModifiers()
       return type(p)=="table" and p.key or (p and "direct" or "-")
     end
     for n=1,3 do
       local row={};trials[n]=row
       for _,a in ipairs(ids)do
         row[a]=run({a},n)
         for _,b in ipairs(ids)do
           if a~=b then row[a.."+"..b]=run({a,b},n) end
         end
       end
       row.all=run(ids,n)
     end
   end
   return out
 end)
end
suites.hammer_stops=function()
 return withCores(function(set)
   local out={}
   for _,configuration in ipairs({"plain","notes","seal","both"})do
     local rows={};out[configuration]=rows
     for _,delay in ipairs({0,1,3,5,8,12,15,20,30,45,60,90,120,180,240,300,420,600,900,1200,1800,3600})do
       local ids={"26"}
       if configuration=="notes" or configuration=="both"then ids[#ids+1]="19"end
       if configuration=="seal" or configuration=="both"then ids[#ids+1]="15"end
       set(ids)
       local s,b,ui=labSlot()
       local c=spinFixture(s,ui,41,1)
       assert(K.hammer_fate.setArmed(true,41))
       absorbCore("W")
       local m=K.prepareSpin(c)
       s._coreSpinMods=m
       local row={delay=delay,armed=m.hammerFate,stops={},fixed={},jokers={}}
       rows[#rows+1]=row
       for i,v in ipairs(m.forceCells)do row.fixed[i]=take(v,"col row symbol")end
       for i,v in ipairs(m.forceJokerCells)do row.jokers[i]=take(v,"col row symbol")end
       s:startSpin()
       for t=1,delay do s:update(1/60)end
       row.timeout=s:isHammerFateTimedOut()
       for j=1,3 do
         local v=take(s.reels[j],"state speed pos")
         v.available=s:canHammerFateStop(j)
         v.accepted=s:requestHammerFateStop(j)
         v.repeatStop=s:requestHammerFateStop(j)
         v.shift=s.reels[j].targetShift
         row.stops[j]=v
       end
       for _=1,240 do s:update(1/60)end
       row.finish=take(s.spin,"active")
       if s.result and s.result.checked then row.final=endBoard(s)end
       K.finishSpinModifiers()
     end
   end
   return out
 end)
end

suites.nudge_effects=function()
 return withCores(function(set)
   local out={}
   for _,name in ipairs({"spare","axis","pearl","crest","all"})do
     local ids=({spare={"34"},axis={"35"},pearl={"38"},crest={"40"},all={"34","35","38","40"}})[name]
     local rows={};out[name]=rows
     for _,scenario in ipairs({"lost","won","rebound","joker","cycle","paid","reverse","stone","jackpot","cycleWin","unspent"})do
       set(ids)
       local group={};rows[scenario]=group
       for n=1,4 do
         local wave=n==4 and 42 or 41
         local win=scenario=="won" or scenario=="paid" or scenario=="cycleWin" or scenario=="unspent"
         local code=scenario=="paid" and "WJAAWWHDW" or win and "HWSWAWDMH" or scenario=="joker" and "WASMDHAJM" or scenario=="jackpot" and "WWWWWWWWW" or "WASMDHAWM"
         local s,b,ui=labSlot()
         local c=spinFixture(s,ui,wave,wave==42 and 1 or n)
         local m=K.prepareSpin(c)
         forceGrid(m,code)
         local r=spinRun(s,m)
         assert(gridString(s.grid)==code)
         if r.won then s:recordPaidWinningLines(r.winningLines)end
         local opts={waveId=wave,direction=scenario=="reverse" and -1 or 1,cycle=scenario=="cycle" or scenario=="cycleWin" or scenario=="paid",
                     isReboundAxisFollowup=scenario=="rebound",spentNudge=scenario~="unspent"}
         local row={wave=wave,before=code,oldLines=copy(r.winningLines)}
         group[n]=row
         s.onNudgeComplete=function(result,success,extra)
           local event=extra.nudgeEvent
           row.after=gridString(s.grid)
           row.success=success
           row.event=copy(take(event,"freshWinningLines newRewardWinningLines resolved removedSymbols spentNudge isReboundAxisFollowup direction cycle"))
           c.nudgeCol=2;c.nudgeEvent=event;c.grid=s.grid
           c.isReboundAxisFollowup=opts.isReboundAxisFollowup
           c.isStoneSpin=scenario=="stone";result.isStoneSpin=c.isStoneSpin
           local function one()
             local a=K.onNudgeComplete(result,c)or{}
             return {refund=a.refundNudge or false,col=a.reboundNudgeCol or 0,
                     gold=a.goldGain or 0,crest=a.preserveNudge or false}
           end
           row.first=one()
           row.again=one()
         end
         row.started=s:nudgeColumn(2,opts)
         for _=1,100 do s:update(1/60)end
         K.finishSpinModifiers()
       end
     end
   end
   return out
 end)
end
end
