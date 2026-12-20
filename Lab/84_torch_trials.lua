-- Preserve the result and mark original lines paid before requesting a
-- Witch's Torch reroll. The game decides which cells can be changed.
local function torchStudy(set,ids,n,offset,finishBefore)
  local active,owned={},{}
  for uid in ids:gmatch("%S+") do active[#active+1]=uid;owned[uid]=true end
  local out={ids=active,trials=n,priorPaid=offset,finishBefore=finishBefore,direct=0,
             firstWins=0,queued=0,resolved=0,changed=0,protectedChanges=0,
             rerollJackpots=0,prismSteps=0,samples={},draws={},nudges=0,nudgeSteps=0,
             nudgeJackpots=0,nudgeCalls=0,candles=0}
  for trial=1,n do
    local _,ui=set(active)
    assert(#K.getRuntimeActive()==#active)
    for i=1,offset do
      local ctx=spinContext(40,i==1,true,false)
      ctx.spinIndexInWave=i
      K.prepareSpin(ctx);K.finishSpinModifiers()
    end
    local s=labSlot()
    s.grid=board("WASMDHAWM")
    local c=spinFixture(s,ui,41,1)
    assert(K.selectOldCrownSymbol("W",c))
    assert(K.selectBanStampSymbol("A",c))
    if owned["45"] then assert(K.spore_shroom.noteBlast(41,"W")) end
    absorbCore("W")
    if owned["07"] then
      assert(K.setX2Armed(true,c))
      assert(K.markX2BetPaid(c,200))
    end
    local m=K.prepareSpin(c)
    s._coreSpinMods=m
    s:startSpin()
    local pending=gridString(s.pendingGrid)
    for tick=1,35 do s:update(0.1) end
    assert(s.result.checked and not s.spin.active)
    local code=gridString(s.grid)
    if pending~=code then out.changed=out.changed+1 end
    if s.result.won then out.firstWins=out.firstWins+1 end
    local jackpot=S.isJackpotGrid(s.grid)
    if jackpot then out.direct=out.direct+1 end
    s:recordPaidWinningLines(s.result.winningLines)
    if finishBefore then K.finishSpinModifiers();s._coreSpinMods=nil end
    local queued=K.witch_torch.queue(s,s.result,41)
    if queued then
      out.queued=out.queued+1
      local protected=copy(s._witchTorchPending.protectedCells)
      local resolved=s:resolveWitchTorchReroll(41)
      if resolved then
        out.resolved=out.resolved+1
        local after=gridString(s.grid)
        for j=1,9 do
          local k=math.ceil(j/3)..":"..((j-1)%3+1)
          if protected[k] then
            if after:sub(j,j)~=code:sub(j,j) then out.protectedChanges=out.protectedChanges+1 end
          else addCount(out.draws,after:sub(j,j)) end
        end
        local seq=payoutSteps(s.result,s.result.winningLines)
        if S.isJackpotGrid(s.grid) then
          out.rerollJackpots=out.rerollJackpots+1
          if s:sequenceJackpot(seq) then
            local p=s:jackpotPrismStep(seq)
            if p and seq.steps[p].sym=="W" then out.prismSteps=out.prismSteps+1 end
          end
          if #out.samples<3 then
            out.samples[#out.samples+1]={before=code,after=after,rewards=copy(s.result.winningLines)}
          end
        end
        s:recordPaidWinningLines(s.result.winningLines)
        for k=1,20 do s:update(0.1) end
      end
    end
    local after=gridString(s.grid)
    local _,mis=after:gsub("[^WJ]","")
    if mis==1 and not owned["45"] then
      local last=after:find("[^WJ]")
      if last>=7 or (last<=3 and owned["36"]) then
        local col=(last-1)%3+1
        local opt={direction=last>=7 and 1 or -1,cycle=false,waveId=41}
        out.nudgeCalls=out.nudgeCalls+1
        if owned["39"] and K.jester_candle.incoming(col,41,opt)=="Joker" then out.candles=out.candles+1 end
        s.onNudgeComplete=function(v,_,extra)
          out.nudges=out.nudges+1
          if S.isJackpotGrid(s.grid) then
            out.nudgeJackpots=out.nudgeJackpots+1
            local seq=payoutSteps(v,extra.nudgeEvent.newRewardWinningLines)
            if s:sequenceJackpot(seq) then
              local p=s:jackpotPrismStep(seq)
              if p and seq.steps[p].sym=="W" then out.nudgeSteps=out.nudgeSteps+1 end
            end
          end
        end
        if s:nudgeColumn(col,opt) then for k=1,25 do s:update(0.1)end end
      end
    end
    K.finishSpinModifiers()
  end
  return out
end
suites.torch_trials=function()
  return withCores(function(set)
    local d={}
    local function test(key,ids,n,phase,finish)
      status("torch "..key)
      d[key]=torchStudy(set,ids,n,phase or 0,finish or false)
    end
    test("torch","04 07 12 13 15 19 22 27",10000)
    test("released","04 07 12 13 15 19 22 27",10000,0,true)
    test("candle","04 07 12 15 19 22 27 39",10000)
    test("reverseAxis","04 07 12 15 19 27 36 39",10000)
    test("aligned","04 07 12 14 15 19 22 27",10000,5)
    test("alignedCandle","04 07 12 14 15 19 27 39",10000,5)
    test("noDouble","04 12 14 15 19 22 27 39",10000,5)
    local machine=M.get()
    M.set("blast")
    local ok,err=pcall(function()
      test("spore","04 07 12 15 19 22 27 45",10000)
      test("sporeAligned","04 07 12 14 15 19 27 45",10000,5)
      test("sporeReleased","04 07 12 15 19 22 27 45",5000,0,true)
    end)
    M.set(machine)
    if not ok then error(err) end
    return d
  end)
end
