do
local function playBoard(start,s,code)
  local original=s.startSpin
  s.startSpin=function(self,...)
    forceGrid(self._coreSpinMods,code)
    return original(self,...)
  end
  assert(start(false))
  s.startSpin=original
  for i=1,35 do s:update(.1)end
  assert(s.result.checked and gridString(s.grid)==code)
end
suites.clock_settlement=function()
 return withSession("nudge",function(reset,env,start,price,nudge,flags)
  local cases={}
  for _,id in ipairs({"baseline","clock"})do
   local out={};cases[id]=out
   for _,kind in ipairs({"freeLoss","paidLoss","freeWin","paidWin","otherWave"})do
    local s,b,ui=reset(id=="clock"and {"16"}or {},2000)
    local row={};out[kind]=row
    local paid=kind:sub(1,4)~="free"
    env.freeSpinCredits=paid and 0 or 1
    row.before=price()
    playBoard(start,s,kind:find("Win",1,true)and "WWWAMDHAS"or "WWAAMWHDW")
    row.first=2000-env.coins
    if s.result.winSeq then s.result.winSeq.active=false end
    row.after=price()
    row.available=K.getSpinPriceFlatReduction()
    if kind=="otherWave"then
      K.onBattleStart({waveId=41,remainingBaseSpins=env.spinsLeft})
      K.onBattleEnd({waveId=41,victory=true})
      b.wave.id=41;b.endless.wave=42
      env.spinsInWave=0;env.paidSpinsInWave=0;env.spinsLeft=6;env.spinCost=100
    end
    row.next=price()
    local first=env.coins
    assert(start(false))
    row.cost=first-env.coins
    row.following=price()
    K.finishSpinModifiers()
   end
  end
  return cases
 end)
end
suites.paid_steps=function()
 return withSession("nudge",function(reset,env,start,price,nudge)
  local out={}
  for _,code in ipairs({"WWWWWWWWW","WJJJJJJJJ","JJJJJJJJJ","WWJJJAWWJ","AAAJAAJAA","WWWWWWWWA","WWWAAAMMM","WWAAMWHDW","WWWWWWWAW","WWWWWWWAA","WWWWWWAWA",
                          "WWWWWWJAJ","WWWWWAAWA","WWWWAWAWA","WWAAWWWAA","JJJJJJJJW","WWWMHHADS"})do
   local cases={};out[code]=cases
   for _,mult in ipairs({1,2})do
    local s,b,ui=reset({"07","27"},200)
    local c=spinFixture(s,ui,41,1)
    local r={events={}};cases[mult]=r
    if mult==2 then assert(K.setX2Armed(true,c))end
    observed(function(watch)
     for _,key in ipairs({"prepareSpin","finishSpinModifiers","onSpinResult"})do
       watch(K,key,function()table.insert(r.events,key)end)
     end
     for _,key in ipairs({"onWin","onSpinEnd","recordPaidWinningLines"})do
       watch(s,key,function()table.insert(r.events,key)end)
     end
     watch(K.witch_torch,"queue",function()table.insert(r.events,"queue")end)
    end,function()playBoard(start,s,code)end)
    r.coins=env.coins;r.essence=env.jungsu
    r.queued=s._witchTorchPending~=nil
    r.won=s.result.won
    r.after=s._coreSpinMods.rewardMul
    local seq=s.result.winSeq
    if seq then
      r.steps=copy(seq.steps)
      r.award=s:sequenceJackpot(seq)
      r.prism=s:jackpotPrismStep(seq)
      if r.prism then
        local v=seq.steps[r.prism]
        -- Supply the flagged step explicitly. The animation loop is not run.
        env.spawnWinningLineUnits(s.result,v.lineId,v.sym,r.after,{grade="normal",specialJackpot5th=true})
        r.spawn={}
        for i,t in ipairs(b.rosterSpawnMeta)do
          r.spawn[i]=take(t,"grade gradeChance specialJackpot5th")
          r.spawn[i].sym=b.rosterSymbols[i]
        end
      end
    end
   end
  end
  return out
 end)
end

suites.spore_carry=function()
 return withSession("blast",function(reset,env,start,price)
   local out={}
   for _,target in ipairs(ordinary)do
    local rows={};out[target]=rows
    for _,path in ipairs({"same","next","battle","win","loss"})do
     local s,b,ui=reset({"45","12"},500,40)
     local c=spinFixture(s,ui,40,1)
     assert(K.selectOldCrownSymbol(target,c))
     local code=("WWAAMWHDW"):gsub(target,"X"):gsub("W",target):gsub("X","W")
     local row={before=select(2,env.canUseBlastNow())};rows[path]=row
     playBoard(start,s,code)
     assert(gridString(s.grid)==code and not s.result.won)
     row.allowed=env.canUseBlastNow()
     assert(row.allowed)
     row.started=s:startBlast(target,{waveId=40})
     for i=1,35 do s:update(.1)end
     local w=path=="same"and 40 or 41
     if path=="battle" or path=="win" or path=="loss"then
       K.onBattleStart({waveId=40,remainingBaseSpins=env.spinsLeft})
       if path~="battle"then K.onBattleEnd({waveId=40,victory=path=="win"})end
     end
     row.pending=K.exportState()[1]._sporePendingSym
     local m=K.prepareSpin(spinFixture(s,ui,w,w==41 and 1 or 2))
     row.active=m.sporeSymbol
     row.weight=tonumber(("%.12f"):format(C.slot.symbolWeights[target]))
     K.finishSpinModifiers()
     row.again=K.prepareSpin(spinFixture(s,ui,w,w==41 and 2 or 3)).sporeSymbol
     K.finishSpinModifiers()
    end
   end
   return out
 end)
end
end

suites.assist_gates=function()
  return map({"nudge","blast"},function(machine)
   return withSession(machine,function(reset,env,start,price,nudge)
     local out={}
     local function reason(ok,why)
       return ok and "ok"or why or "declined"
     end
     for _,space in ipairs({"initial","initial1","fresh","noSpins","noCredits","empty","jackpot","stale","busy","lock","paid","same","used","usedBoth","loss","mirror","spinning","battle","paused","full","stone","class"})do
       local ids={"04","07","10","12","21","25","26",machine=="blast" and "41" or "37"}
       local s,b,ui=reset(ids,500)
       s.grid=unpackGrid("WWAAMWHDW")
       s:evaluateWin()
       env.spinsInWave=space=="initial"and 0 or (space=="initial1"and 1 or 2)
       if space=="empty"then env.coins=0 end
       if space=="noSpins"then env.spinsLeft=0 end
       if space=="noCredits"then env.freeSpinCredits=0 end
       if space=="paid"then env.coins=150;env.freeSpinCredits=0 end
       if space=="jackpot"then s.grid=unpackGrid("WWWJWWWWW");s:evaluateWin()end
       if space=="busy"then s.result.winSeq={active=true} end
       if space=="lock"then s._witchTorchPending={} end
       local obj=({stale=ui,same=ui,used=ui,usedBoth=ui})[space]
       if obj then
         local id=space=="stale" and 40 or 41
         obj._blastUsedWaveId=id
         if space~="same"then obj._nudgeUsedWaveId=id end
         if space~="used"then obj._nudgeUsedSpinWaveId=id;obj._nudgeUsedSpinIndex=2 end
       end
       if space=="loss"then s.result.checked=true;s.result.won=false end
       if space=="mirror"then s._copycapPending={} end
       if space=="spinning"then s.spin.active=true end
       if space=="battle"then b.mode="battle"end
       if space=="paused"then env.pauseOverlayState={active=true}end
       if space=="full"then ui._coreSelect={active=true}end
       if space=="class"then b.classSelect={active=true}end
       if space=="stone"then ui._stoneActivated={active=true,phase="spinning"}end
       local r={blast=reason(env.canUseBlastNow()),nudge=reason(nudge(2)),manual={}}
       for i,def in ipairs(ids)do
         local d=K.getById(def)
         r.manual[def]=env.isManualCoreUsable(d,K) and 1 or 0
       end
       out[space]=r
     end
     return out
   end)
  end)
end

-- Vary the credits and upgrades as explicit inputs, independent of the profile.
suites.spin_budget=function()
 return withSession("nudge",function(reset,env,start,price,nudge,flags)
   local out={start={},sequences={}}
   for _,discount in ipairs({0,50}) do
    for _,remaining in ipairs({0,1,3,6})do
     for _,credits in ipairs({0,1})do
      for _,x2 in ipairs({false,true})do
        local row={remaining=remaining,free=credits,double=x2,discount=discount,cases={}}
        table.insert(out.start,row)
        for _,gold in ipairs({0,49,50,99,100,199,200,249,250,299,300,500})do
          local s,b,ui=reset({"07"},gold)
          flags.last=discount
          env.spinsLeft=remaining
          env.freeSpinCredits=credits
          local c=spinFixture(s,ui,41,1)
          if x2 then assert(K.setX2Armed(true,c))end
          local t={gold=gold,estimate=env.estimateWinPityFutureSpinCount(),price=price()}
          row.cases[#row.cases+1]=t
          t.began=start(false)
          t.coins=env.coins;t.credits=env.freeSpinCredits;t.remaining=env.spinsLeft
          t.nextPrice=env.spinCost;t.paid=env.paidSpinsInWave
          if t.began then t.multiplier=s._coreSpinMods.rewardMul end
          K.finishSpinModifiers()
        end
      end
     end
    end
   end
   for _,discount in ipairs({0,50})do
     for _,gold in ipairs({0,99,100,249,250,399,400,449,450,1200})do
       local s=reset({},gold)
       flags.last=discount
       local seq={discount=discount,gold=gold,events={}}
       table.insert(out.sequences,seq)
       for k=1,7 do
         local t={estimate=env.estimateWinPityFutureSpinCount()}
         t.began=start(false)
         if t.began then
           for i=1,35 do s:update(.1)end
           assert(s.result.checked and not s.spin.active)
           if s.result.winSeq then s.result.winSeq.active=false end
         end
         t.price=env.spinCost;t.coins=env.coins;t.free=env.freeSpinCredits;t.remaining=env.spinsLeft
         t.paid=env.paidSpinsInWave;t.count=env.spinsInWave
         seq.events[#seq.events+1]=t
         if not t.began then break end
       end
     end
   end
   return out
 end)
end

suites.spin_discounts=function()
return withSession("nudge",function(reset,env,start,price,nudge,flags)
 local out={}
 for _,ids in ipairs({{},{"11"},{"16"},{"11","16"}})do
  local tag=#ids==0 and "base" or table.concat(ids," ")
  local t={};out[tag]=t
  for _,effect in ipairs({"idle","leaf","loss","both"})do
   local s,b,ui=reset(ids,2000)
   local c=spinFixture(s,ui,41,1)
   if effect=="loss" or effect=="both"then
     local p=K.prepareSpin(c)
     s.grid=unpackGrid("WWAAMWHDW")
     s:evaluateWin()
     c.grid=s.grid
     K.onSpinResult(s.result,c);K.finishSpinModifiers()
   end
   if effect=="leaf" or effect=="both"then absorbCore("W")end
   local r={flat=K.getSpinPriceFlatReduction(),disc=K.getSpinPriceDiscount(),examples={}}
   t[effect]=r
   for _,cost in ipairs({25,49,50,75,99,100,101,150,199,200,250})do
     local k=tostring(cost)
     env.spinCost=cost
     r.examples[k]={}
     for i=0,7 do
       env.spinsLeft=i%2==1 and 1 or 4
       env.nudgeSpinDiscountPending=math.floor(i/2)%2==1
       flags.last=i>=4 and 50 or 0
       env.freeSpinCredits=0
       r.examples[k][i+1]=price()
     end
   end
  end
 end
 return out
end)
end
