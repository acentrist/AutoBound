-- Direct startSpin draws on the private slot. Prepare the same pre-spin
-- state for each trial. No post-evaluation callback, luck correction, stone
-- or end-of-spin reward is run in this experiment.
local function addCount(map,key,n)
  map[key]=(map[key] or 0)+(n or 1)
end
-- A one-miss board is eligible for an immediate correction only if the
-- off-target cell would leave the selected column in this direction.
-- The result method uses the actual new reward lines, excluding old claims.
local function trySingleNudge(slot,owned,last,trial)
  local down=last>=7
  if last<=3 and not owned["36"] or last>=4 and last<=6 then return end
  local col=(last-1)%3+1
  local row=trial.assist
  row.attempts=row.attempts+1
  local expected=gridString(slot.pendingGrid)
  for tick=1,120 do slot:update(1/30) end
  if expected~=gridString(slot.grid) then row.changed=row.changed+1;return end
  slot:recordPaidWinningLines(slot.result.winningLines)
  local opts={direction=down and 1 or -1,cycle=false,waveId=41}
  local linked=down and owned["39"] and K.jester_candle.getState(41).col==col
  if linked then row.candle=row.candle+1 end
  slot.onNudgeComplete=function(result,success,extra)
    local e=extra.nudgeEvent
    row.resolved=row.resolved+1
    local v=e.newSymbol
    if linked then
      if v~="Joker" and v~="J" then row.candleMiss=row.candleMiss+1 end
    else
      addCount(row.random,v)
    end
    if S.isJackpotGrid(slot.grid) then
      row.jackpots=row.jackpots+1
      local sequence=payoutSteps(result,e.newRewardWinningLines)
      if slot:sequenceJackpot(sequence) then
        row.awards=row.awards+1
        local index=slot:jackpotPrismStep(sequence)
        if index and sequence.steps[index].sym==trial.target then row.prismSteps=row.prismSteps+1 end
      end
    end
  end
  if slot:nudgeColumn(col,opts) then
    for i=1,90 do slot:update(1/30) end
  end
end
local function firstSpinDraws(set,ids,n,target,ban,offset)
  local owned,selection={},{}
  for id in ids:gmatch("%S+") do selection[#selection+1]=id;owned[id]=true end
  local out={ids=selection,trials=n,target=target,ban=ban,priorPaid=offset,draws={},forced={},
             jokerCells={},candle={},conflicts=0,missing=0,anyJackpot=0,targetJackpot=0,
             allWild=0,oneMiss={},missCount={},aligned=0,eligible=0,lines={},anyWin=0,
             assist={attempts=0,resolved=0,candle=0,candleMiss=0,changed=0,random={},jackpots=0,awards=0,prismSteps=0}}
  for iteration=1,n do
    local slot=labSlot()
    local b,ui=set(selection)
    assert(#K.getRuntimeActive()==#selection)
    for i=1,offset do
      local ctx=spinContext(40,i==1,true,false)
      ctx.spinIndexInWave=i
      K.prepareSpin(ctx);K.finishSpinModifiers()
    end
    local ctx=spinFixture(slot,ui,41,1)
    ctx.grid=board("WASMDHAWM")
    if owned["12"] then assert(K.selectOldCrownSymbol(target,ctx)) end
    if ban then assert(K.selectBanStampSymbol(ban,ctx)) end
    if owned["15"] then absorbCore(target) end
    if owned["45"] then assert(K.spore_shroom.noteBlast(41,target)) end
    if owned["07"] then
      assert(K.setX2Armed(true,ctx))
      local price=K.getX2ExtraCost(ctx)
      assert(K.markX2BetPaid(ctx,price),"price "..tostring(price).." trial "..iteration)
    end
    local m=K.prepareSpin(ctx)
    if iteration==1 then out.modifiers=modifierSummary(m) end
    slot._coreSpinMods=m
    slot.spin.active=false
    slot:startSpin()
    local candle=owned["39"] and K.jester_candle.getState(41).col or nil
    if candle then addCount(out.candle,candle) end
    local g=assert(slot.pendingGrid)
    local forced={}
    for _,cell in ipairs(m.forceCells) do
      local k=3*(cell.row-1)+cell.col
      if forced[k] then out.conflicts=out.conflicts+1 end
      forced[k]=cell.symbol
      addCount(out.forced,k)
    end
    for _,cell in ipairs(m.forceJokerCells) do
      local k=3*(cell.row-1)+cell.col
      if forced[k] then out.conflicts=out.conflicts+1 end
      forced[k]="Joker"
      addCount(out.jokerCells,k)
    end
    local misses,seen,last=0,0,0
    for i,row in ipairs(g)do
      for j,sym in ipairs(row)do
        local k=(i-1)*3+j
        if sym=="J" then sym="Joker" end
        if not forced[k] then addCount(out.draws,sym)
        elseif forced[k]~=sym then out.missing=out.missing+1 end
        if sym==target then seen=seen+1
        elseif sym~="Joker" then misses=misses+1;last=k end
      end
    end
    addCount(out.missCount,tostring(misses))
    if S.isJackpotGrid(g) then out.anyJackpot=out.anyJackpot+1 end
    if misses==0 then
      if seen>0 then out.targetJackpot=out.targetJackpot+1 else out.allWild=out.allWild+1 end
    elseif misses==1 then
      addCount(out.oneMiss,last)
      if last<=3 or last>=7 then out.eligible=out.eligible+1 end
      if candle and last==6+candle then out.aligned=out.aligned+1 end
    end
    local ls=slot:evaluateGrid(g)
    addCount(out.lines,tostring(#ls))
    if #ls>0 then out.anyWin=out.anyWin+1 end
    if misses==1 and owned["15"] and not owned["45"] then trySingleNudge(slot,owned,last,out) end
    K.finishSpinModifiers()
  end
  return out
end
suites.spin_trials=function()
  return withCores(function(set)
    local results={}
    local function test(key,ids,n,target,ban,offset)
      status("trial "..key)
      results[key]=firstSpinDraws(set,ids,n,target or "W",ban,offset or 0)
    end
    test("plain","",5000)
    test("weighted","12 04 13 22",5000,"W","A")
    test("bloodline","15 19",5000)
    test("candle","04 07 12 13 15 19 22 39",20000,"W","A")
    test("candleReverse","39 22 19 15 13 12 07 04",10000,"W","A")
    test("tornAligned","04 07 12 13 14 15 19 22",20000,"W","A",5)
    test("bothAligned","04 07 12 14 15 19 22 39",20000,"W","A",5)
    test("candleNoBan","07 12 13 15 19 22 39",5000)
    test("candleMage","04 07 12 13 15 19 22 39",5000,"M","A")
    test("candleD","04 07 12 13 15 19 22 39",5000,"D","A")
    test("reverseAxis","04 07 12 15 19 22 36 39",20000,"W","A")
    test("bothOffPhase","04 07 12 14 15 19 22 39",10000,"W","A")
    test("reverseAligned","04 07 12 14 15 19 36 39",10000,"W","A",5)
    return results
  end)
end
-- Conditional on a valid same-wave blast of W before the spin. This module
-- accepts the event, even when the UI might prevent the player action.
suites.spore_trials=function()
  local old=M.get()
  M.set("blast")
  local ok,results=pcall(withCores,function(set)
    return {
      base=firstSpinDraws(set,"45",3000,"W",nil,0),
      first=firstSpinDraws(set,"04 07 12 13 15 19 22 45",10000,"W","A",0),
      aligned=firstSpinDraws(set,"04 07 12 14 15 19 22 45",10000,"W","A",5)
    }
  end)
  M.set(old)
  if not ok then error(results) end
  return results
end
