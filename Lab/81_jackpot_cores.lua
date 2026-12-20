-- The private slot has no main-menu payout callback. Check the game's methods
-- on either side of that callback separately and retain the arguments.
local function forceGrid(mods,code)
 local g=unpackGrid(code)
 for row=1,3 do
  for col=1,3 do mods.forceCells[#mods.forceCells+1]={row=row,col=col,symbol=g[row][col]} end
 end
end
local function spinRun(s,mods)
 s._coreSpinMods=mods
 s:startSpin()
 for _=1,165 do s:update(1/60) end
 return s.result
end
local function spinFixture(s,ui,w,n)
 local ctx=spinContext(w,n==1,true,false)
 ctx.grid=s.grid;ctx.ui=ui;ctx.slot=s;ctx.spinKey=w..":"..n;ctx.spinIndexInWave=n
 return ctx
end

local function payoutSteps(result,lines)
  local seq={steps={}}
  for _,i in ipairs(lines or {}) do
    seq.steps[#seq.steps+1]={lineId=i,sym=assert(result.symbolsByLine[i])}
  end
  return seq
end
local function initialSetup(s,ctx,target,ban,double,amount)
  local row={}
  if target then row.crown=K.selectOldCrownSymbol(target,ctx) end
  if ban then row.ban=K.selectBanStampSymbol(ban,ctx) end
  if double then
    row.armed=K.setX2Armed(true,ctx)
    row.payment=K.markX2BetPaid(ctx,amount)
    row.paid=K.getX2State(ctx).betPaid
  end
  row.projection=copy(K.getProjectedSymbolWeights(ctx))
  return row
end
suites.crown_weights=function()
  return withCores(function(selectCores)
    local cases={}
    for _,target in ipairs(symbols)do
      local row={};cases[target]=row
      for _,ban in ipairs(symbols)do
        local b,ui=selectCores({"04","12"})
        local s=labSlot()
        s.grid=board("WASMDHAWM")
        local ctx=spinFixture(s,ui,41,1)
        local setup=initialSetup(s,ctx,target,ban)
        setup.banned=prepare(ctx).bannedSymbol
        setup.onNext=prepare(spinContext(41,false,true,false)).bannedSymbol
        row[ban]=setup
      end
    end
    return cases
  end)
end
suites.bloodline=function()
  return withCores(function(selectCores)
    local out={}
    for _,sym in ipairs({"W","A","M","H","S","D","Joker","J"}) do
      local row={};out[sym]=row
      selectCores({"15"})
      absorbCore(sym)
      row.first=copy(K.exportState()[1])
      absorbCore("M")
      row.second=copy(K.exportState()[1])
      row.spin=modifierSummary(prepare(spinContext(41,true,true,false)))
      row.next=modifierSummary(prepare(spinContext(41,false,true,false)))
      absorbCore("S")
      row.later=modifierSummary(prepare(spinContext(41,false,true,false)))
      K.onAbsorb({waveId=42,info={victim={sym="H"}}})
      row.newWave=modifierSummary(prepare(spinContext(42,true,true,false)))
    end
    return out
  end)
end

suites.jackpot_x2=function()
  return withCores(function(selectCores)
    local rows={}
    for _,code in ipairs({"WWWWWWWWW","WJJJJJJJJ","JJJJJJJJJ","WWWWWWWWA"}) do
      local cases={};rows[code]=cases
      for _,gold in ipairs({0,100,199,200,201,400}) do
        local b,ui=selectCores({"07"})
        local s=labSlot()
        local ctx=spinFixture(s,ui,41,1)
        local row=initialSetup(s,ctx,nil,nil,true,gold)
        row.gold=gold
        row.cost=K.getX2ExtraCost(ctx)
        local mods=K.prepareSpin(ctx)
        row.multiplier=mods.rewardMul
        row.consumed=not K.getX2State(ctx).betPaid
        -- Inject a board at the evaluation boundary. A Joker on a forced
        -- ordinary cell is not equivalent to an ordinary weighted draw.
        s.grid=unpackGrid(code)
        local result=s:evaluateWin()
        local sequence=payoutSteps(result,result.winningLines)
        row.jackpot=s:sequenceJackpot(sequence)
        row.index=s:jackpotPrismStep(sequence)
        row.spawn={}
        if row.index then
          local step=sequence.steps[row.index]
          row.sym=step.sym
          -- Explicit link between two exported game APIs. This does not
          -- execute the full game's local reward dispatcher.
          b:spawn(step.sym,mods.rewardMul,{grade="normal",specialJackpot5th=true})
          for j,meta in ipairs(b.rosterSpawnMeta) do
            row.spawn[j]=take(meta,"grade gradeChance specialJackpot5th")
          end
        end
        K.finishSpinModifiers()
        cases[#cases+1]=row
      end
    end
    return rows
  end)
end

suites.jackpot_nudge=function()
  return withCores(function(selectCores)
    local out={}
    for _,direction in ipairs({1,-1}) do
      for _,cycle in ipairs({false,true}) do
        for _,linked in ipairs({false,true})do
          local b,ui=selectCores({"36","37","38","39","40"})
          local s=labSlot()
          local c=spinFixture(s,ui,41,1)
          local mods=K.prepareSpin(c)
          forceGrid(mods,"WASMDHAWM")
          spinRun(s,mods)
          local match=assert(K.jester_candle.getState(41).col)
          local col=linked and match or (match%3+1)
          local opts={waveId=41,direction=direction,cycle=cycle}
          local g=board("WWWWWWWWW")
          g[direction==1 and 3 or 1][col]="A"
          s.grid=g
          local ls,sym,perLine=s:evaluateGrid(g)
          s.result={checked=true,won=true,winningLines=ls,symbol=sym,symbolsByLine=perLine}
          s:recordPaidWinningLines(ls)
          local row={direction=direction,cycle=cycle,linked=linked,candle=match,column=col,
                     before=gridString(g),paid=copy(ls),incoming=K.jester_candle.incoming(col,41,opts)}
          s.onNudgeComplete=function(result,success,extra)
            local event=extra.nudgeEvent
            row.success=success
            row.received=event.newSymbol
            row.removed=copy(event.removedSymbols)
            row.after=gridString(s.grid)
            row.fresh=copy(event.freshWinningLines)
            row.rewards=copy(event.newRewardWinningLines)
            row.resolved=event.resolved
            row.gold=K.greedy_pearl.apply(event,c)
            row.refund=K.golden_crest.apply(event,c)
            local sequence=payoutSteps(result,event.newRewardWinningLines)
            row.award=s:sequenceJackpot(sequence)
            row.index=s:jackpotPrismStep(sequence)
          end
          row.started=s:nudgeColumn(col,opts)
          for i=1,100 do s:update(1/60) end
          K.finishSpinModifiers()
          out[#out+1]=row
        end
      end
    end
    return out
  end)
end
