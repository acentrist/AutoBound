-- Two consecutive real slot draws on a detached board. No draw is rejected.
-- The setup spin is either the last ordinary spin of W40 (Torch budget
-- assumed spent) or the first spin of W41 (allow its first-win Torch).
-- Require a matching donor and Crown selection. Fund X2 only when equipped.
local function slotDraw(s,c)
  local m=K.prepareSpin(c)
  s._coreSpinMods=m
  s:startSpin()
  for i=1,35 do s:update(.1)end
  assert(s.result.checked and not s.spin.active)
  return m
end
local function settleWin(s,lines,target)
  local seq=payoutSteps(s.result,lines)
  local step=s:sequenceJackpot(seq) and s:jackpotPrismStep(seq)
  local w=step and seq.steps[step].sym==target
  s:recordPaidWinningLines(lines)
  return w
end
local function reroll(s,w,target)
  if not K.witch_torch.queue(s,s.result,w) then return false,false end
  if not s:resolveWitchTorchReroll(w) then return false,false end
  local winner=settleWin(s,s.result.winningLines,target)
  for i=1,20 do s:update(.1)end
  return true,winner
end
local function release(s)
  K.finishSpinModifiers()
  s._coreSpinMods=nil
end
local function playSetup(set,cfg,out)
  local target=cfg.target
  local _,ui=set(cfg.ids)
  assert(#K.getRuntimeActive()==#cfg.ids)
  local s=labSlot()
  s.grid=board("WASMDHAWM")
  -- Construct an aligned Torn Note counter independently of the retained board.
  for i=1,cfg.offset do
    local previous=spinContext(39,i==1,false,false)
    previous.spinIndexInWave=i
    K.prepareSpin(previous);K.finishSpinModifiers()
  end
  local prior=spinFixture(s,ui,cfg.second and 41 or 40,cfg.second and 1 or 3)
  prior.isPaidSpin=false
  assert(K.selectOldCrownSymbol(target,prior))
  slotDraw(s,prior)
  local priorWin=s.result.won
  if priorWin then out.setupWins=out.setupWins+1 end
  local priorStep=settleWin(s,s.result.winningLines,target)
  if priorStep then out.setupStep=out.setupStep+1 end
  if cfg.released then release(s) end
  if cfg.second and cfg.torch then
    local done,step=reroll(s,41,target)
    if done then out.setupTorch=out.setupTorch+1 end
    if step then out.setupStep=out.setupStep+1 end
  end
  if not cfg.released then release(s)end
  local code=gridString(s.grid)
  local _,count=code:gsub(target,"")
  addCount(out.targetCount,tostring(count))
  local eligible=M.blastable(s.grid,target)
  if eligible then out.eligible=out.eligible+1 end
  local hotRow
  if not eligible and cfg.chili and count==1 then
    for i=1,3 do
      local part=code:sub(3*i-2,3*i)
      if part:match("[^J]")==target and M.blastableRow(s.grid,i) then
        hotRow=i
        out.extraRows=out.extraRows+1
        K.hot_chili.setArmed(true,41)
        break
      end
    end
  end
  local blast=false
  if (eligible or hotRow) and cfg.spore then
    s.onBlastComplete=function(v,success,extra)
      local event=extra.blastEvent
      assert(event.waveId==41 and event.resolved)
      out.blasts=out.blasts+1
      if hotRow then out.rowBlasts=out.rowBlasts+1 end
      blast=true
      if settleWin(s,event.newRewardWinningLines,target) then out.blastStep=out.blastStep+1 end
    end
    local ok,why=s:startBlast(target,{waveId=41,row=hotRow})
    if ok then
      for tick=1,40 do s:update(.1)end
      assert(blast)
    else
      addCount(out.declined,why or "unknown")
    end
  end
  if hotRow then K.hot_chili.consume(41) end
  local before=gridString(s.grid)
  local ctx=spinFixture(s,ui,41,cfg.second and 2 or 1)
  ctx.isPaidSpin=false
  local ban="none"
  for _,sym in ipairs({"W","A","S","M","H","D"})do
    if sym~=target and before:find(sym) and K.selectBanStampSymbol(sym,ctx)then ban=sym;break end
  end
  addCount(out.bans,ban)
  absorbCore(target)
  if cfg.double then assert(K.setX2Armed(true,ctx) and K.markX2BetPaid(ctx,200)) end
  local m=slotDraw(s,ctx)
  assert(m.rewardMul==(cfg.double and 2 or 1) and #m.forceCells==3)
  for _,p in ipairs(m.forceCells)do assert(p.symbol==target)end
  addCount(out.jokers,tostring(#m.forceJokerCells))
  if m.sporeSymbol==target then out.applied=out.applied+1 end
  if m.bannedSymbol~=nil and m.bannedSymbol~=ban then out.banIssues=out.banIssues+1 end
  local group=blast and out.active or out.fallback
  group.n=group.n+1
  if s.result.won then group.wins=group.wins+1 end
  local direct=settleWin(s,s.result.winningLines,target)
  if direct then group.direct=group.direct+1 end
  local initial=gridString(s.grid)
  if cfg.released then release(s) end
  local success=direct and "direct" or nil
  if not success and cfg.torch then
    local done,step=reroll(s,41,target)
    if done then group.torches=group.torches+1 end
    if step then group.reroll=group.reroll+1;success="reroll" end
  end
  local post=gridString(s.grid)
  local _,misses=post:gsub("[^"..target.."J]","")
  if not success and not cfg.spore and misses==1 then
    local last=post:find("[^"..target.."J]")
    if last>=7 or (last<=3 and cfg.reverse) then
      local col=(last-1)%3+1
      local opt={waveId=41,cycle=false,direction=last>=7 and 1 or -1}
      group.attempts=group.attempts+1
      s.onNudgeComplete=function(v,ok,h)
        group.nudges=group.nudges+1
        if settleWin(s,h.nudgeEvent.newRewardWinningLines,target)then
          group.assisted=group.assisted+1;success="nudge"
        end
      end
      if s:nudgeColumn(col,opt)then for t=1,25 do s:update(.1)end end
    end
  end
  if success then
    group.total=group.total+1
    if #group.traces<4 then
      group.traces[#group.traces+1]={prior=code,before=before,ban=ban,first=initial,
                                    post=post,final=gridString(s.grid),step=success}
    end
  end
  if not cfg.released then release(s) end
end
local function policyTrials(ids,n,second,released,offset,target)
  local cfg={ids={},offset=offset,target=target or "W",double=ids:find("07")~=nil,spore=ids:find("45")~=nil,second=second,torch=ids:find("27")~=nil,
             chili=ids:find("41")~=nil,reverse=ids:find("36")~=nil,released=released}
  for id in ids:gmatch("%S+")do cfg.ids[#cfg.ids+1]=id end
  return inMachine(cfg.spore and "blast" or "nudge",function(set)
    local function group()
      return {n=0,wins=0,direct=0,reroll=0,torches=0,attempts=0,nudges=0,assisted=0,total=0,traces={}}
    end
    local out={config=cfg,trials=n,eligible=0,bans={},jokers={},targetCount={},setupWins=0,setupStep=0,
               setupTorch=0,extraRows=0,rowBlasts=0,blasts=0,blastStep=0,declined={},applied=0,banIssues=0,
               active=group(),fallback=group()}
    for i=1,n do playSetup(set,cfg,out)end
    return out
  end)
end
suites.setup_trials=function()
  local o={}
  local function test(key,ids,second,released,offset,target)
    status("setup "..key)
    o[key]=policyTrials(ids,10000,second or false,released or false,offset or 0,target)
  end
  local reference="04 07 12 13 15 19 22 39"
  local nudge="04 07 12 15 19 27 36 39"
  local blast="04 07 12 15 19 22 27 45"
  test("reference",reference)
  test("nudge",nudge)
  test("nudgeReleased",nudge,false,true)
  test("retained",blast)
  test("retainedReleased",blast,false,true)
  test("second",blast,true)
  test("secondReleased",blast,true,true)
  test("retainedAligned","04 07 12 14 15 19 27 45",false,false,4)
  test("nudgeAligned","04 07 12 14 15 19 27 39",false,false,4)
  local single="04 12 13 15 19 22 27 45"
  test("single",single)
  test("singleReleased",single,false,true)
  test("singleAligned","04 12 14 15 19 22 27 45",false,false,4)
  test("nudgeSingle","04 12 15 19 22 27 36 39")
  test("reverseAligned","04 07 12 14 15 19 27 36",false,false,4)
  test("retainedM",blast,false,false,0,"M")
  test("retainedD",blast,false,false,0,"D")
  local hot="04 07 12 15 19 27 41 45"
  local freeHot="04 12 15 19 22 27 41 45"
  for _,sym in ipairs({"W","M","D"})do
    test("hot"..sym,hot,false,false,0,sym)
    test("freeHot"..sym,freeHot,false,false,0,sym)
    test("hotReleased"..sym,hot,false,true,0,sym)
  end
  test("hotAligned","04 07 12 14 15 19 41 45",false,false,4)
  test("freeHotAligned","04 12 14 15 19 27 41 45",false,false,4)
  return o
end
