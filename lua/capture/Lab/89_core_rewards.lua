-- A spin observed at the evaluation boundary. K.prepareSpin still executes.
-- Layout and completion order are explicit fixture inputs.
do
local function resolvedBoard(n,code,paidDouble)
 local s,b,ui=labSlot()
 local ctx=spinFixture(s,ui,41,n)
 if paidDouble then
   assert(K.setX2Armed(true,ctx))
   assert(K.markX2BetPaid(ctx,200))
 end
 local m=K.prepareSpin(ctx)
 s._coreSpinMods=m
 s.grid=unpackGrid(code)
 ctx.grid=s.grid
 local res=s:evaluateWin()
 s.result=res
 return res,ctx,m
end
local function auxSummary(r)
  local out={}
  for i,d in ipairs(r._coreExtraSpawns or {})do
    out[i]=take(d,"sym count sourceKey lineId ordinaryGradeRoll noAbsorbEssence expandedReward")
  end
  return out
end

suites.golden_claims=function()
 return withCores(function(set)
  local out={upgrade={},best={},grin={},cases={}}
  for _,g in ipairs(grades)do
    out.upgrade[g]={}
    out.best[g]={}
    for _,h in ipairs(grades)do
      out.upgrade[g][h]=K.upgradeGoldenLeverGrade(g,h,C.unitGrades.probabilities)
      local grade,chance=K.joker_grin.chooseGrade(g,.13,h,.27)
      out.best[g][h]={grade=grade,chance=chance}
    end
  end
  for _,code in ipairs({"WWWAMDHAS","WJWAMDHAS","JJJAMDHAS","WJWWWWWWW","WWWWWWWWW","JJJJJJJJJ","WWJJJAWWJ","WWWAAAMMM"})do
    local rows={};out.cases[code]=rows
    for i=1,9 do
      set({"23"})
      for j=1,4 do prepare(spinContext(41,j==1,true,false))end
      local r,c,m=resolvedBoard(5,code)
      local row={onCycle=m.goldenCell~=nil,max=m.goldenMaxGrade,claims={},repeatClaims={}}
      rows[i]=row
      m.goldenCell={row=math.ceil(i/3),col=(i-1)%3+1}
      c.goldenCell=m.goldenCell
      c.goldenMaxGrade=m.goldenMaxGrade
      K.applyWinPostEvaluate(r,c)
      for _,id in ipairs(r.winningLines)do
        row.claims[tostring(id)]=K.goldenLeverClaim(r,id,c.slot) or false
        row.repeatClaims[tostring(id)]=K.goldenLeverClaim(r,id,c.slot) or false
      end
      K.finishSpinModifiers()
    end
    local gr={};out.grin[code]=gr
    for _,grade in ipairs({"none","normal","prism","special"})do
      set({"29"})
      local x={};gr[grade]=x
      for n=1,2 do
        local r,c=resolvedBoard(n,code)
        local hits={}
        for _,id in ipairs(r.winningLines)do
          local opts={}
          if grade~="none"then opts.grade=grade end
          if K.joker_grin.claim(r,id,r.symbolsByLine[id],c.grid,41,opts)then hits[#hits+1]=id end
        end
        x[n]=hits
        K.finishSpinModifiers()
      end
    end
  end
  return out
 end)
end

suites.repeat_wins=function()
 return withCores(function(set)
   local out={}
   for _,equipped in ipairs({"02","18","20","22","02 18 20 22","22 20 18 02","07 18 20 22","07 18 20 22 30"})do
     local rows={};out[equipped]=rows
     local ids={}
     for id in equipped:gmatch("%S+") do ids[#ids+1]=id end
     set(ids)
     for n,code in ipairs({"WWAAMWHDW","WWWAMDHAS","WWAAMWHDW","WJWWWWWWW","WJWWWWWWW","WJJJJJJJJ",
                           "JJJJJJJJJ","WWWAAAMMM","AAAWMDSHD","WJWWWWWWW"})do
       local r,c,m=resolvedBoard(n,code,n==4 and equipped:find("07",1,true))
       local row={multiplier=m.rewardMul,code=code,won=r.won,lines=copy(r.winningLines),sym=r.symbol}
       if n==10 then r.isStoneSpin=true;c.isStoneSpin=true end
       rows[n]=row
       if equipped:find("30",1,true) then row.clover=copy(K.four_leaf_clover.getCell(41)) end
       K.applyPostEvaluate(r,c)
       row.extra=auxSummary(r)
       K.applyWinPostEvaluate(r,c)
       row.repeatSize=#auxSummary(r)
       local first=K.onSpinResult(r,c) or {}
       row.cascade=copy(first.doubleLedgerCascade)
       local again=K.onSpinResult(r,c) or {}
       row.duplicate=again.doubleLedgerCascade~=nil
       K.finishSpinModifiers()
     end
   end
   return out
 end)
end
suites.clover_cells=function()
 return withCores(function(set)
   local out={}
   for _,mode in ipairs({"paid","stone","repeatSpin"})do
     local boards={};out[mode]=boards
     for _,code in ipairs({"WWWAMDHAS","JJJAMDHAS","JJJJJJJJJ","WJWWWWWWW","WWJJJAWWJ","WWWAAAMMM","WWAAMWHDW","WAWAWAWAW"})do
       local cells={};boards[code]=cells
       local count=0
       for trial=1,256 do
         set({"30"})
         local r,c=resolvedBoard(1,code)
         local p=assert(K.four_leaf_clover.getCell(41))
         local i=(p.row-1)*3+p.col
         if not cells[i] then
           if mode=="stone" then r.isStoneSpin=true;c.isStoneSpin=true end
           if mode=="repeatSpin" then c.repeatSpin=true;c.isAutomaticCoreRepeat=true end
           K.applyPostEvaluate(r,c)
           local x={cell=copy(p),extra=auxSummary(r),remaining=K.four_leaf_clover.getCell(41)~=nil}
           cells[i]=x
           K.applyWinPostEvaluate(r,c)
           x.again=#auxSummary(r)
           count=count+1
         end
         K.finishSpinModifiers()
         if count==9 then break end
       end
       assert(count==9,"Incomplete clover cell matrix")
     end
   end
   return out
 end)
end
suites.echo_usage=function()
 return machineTrials(function(machine,set)
  local out={}
  for _,id in ipairs(K.getIds())do
    local d=K.getById(id)
    if M.coreFits(d,machine) and id~="32" then
      local rows={};out[id]=rows
      for _,condition in ipairs({"open","blocked","started","noEcho"})do
        set(condition=="noEcho" and {id} or {id,"32"})
        local e=K.echo_shell
        local status={waveSpins=condition=="started" and 1 or 0,blocked=condition=="blocked"}
        local row={selected=e.selectTarget(d.key,41,status) and true or false,key=e.targetKey()}
        rows[condition]=row
        if condition=="open" or condition=="noEcho" then
          if id=="04" or id=="08" or id=="20" or id=="29" or id=="30" then
            row.used={}
            for n=1,3 do
              local r,c,m=resolvedBoard(n,id=="08" and "WWAAMWHDW" or "WJWWWWWWW")
              e.beginSpin(c)
              if id=="04" then row.used[n]=K.selectBanStampSymbol("W",c) and 1 or 0 end
              K.applyPostEvaluate(r,c)
              K.applyWinPostEvaluate(r,c)
              local result=K.onSpinResult(r,c)or{}
              if id=="08" then row.used[n]=result.essence or 0
              elseif id=="29" then row.used[n]=K.joker_grin.claim(r,1,"W",c.grid,41,{}) and 1 or 0
              elseif id=="20" or id=="30" then
                local total=0
                for _,v in ipairs(auxSummary(r))do total=total+v.count end
                row.used[n]=total
              end
              K.finishSpinModifiers()
            end
          end
        end
      end
    end
  end
  return out
 end)
end

suites.spin_economy=function()
 return withCores(function(set)
  local out={sack={},chalice={},tooth={},clock={},mercenary={}}
  for _,outcome in ipairs({"all","drop","lost"})do
    set({"05"})
    local series={};out.sack[outcome]=series
    for i=1,12 do
      local w=40+i
      local won=outcome=="all" or (outcome=="drop" and i~=5)
      local left=i<=6 and 3 or (i%4)
      local start=K.onBattleStart({waveId=w,remainingBaseSpins=left})
      local finish=K.onBattleEnd({waveId=w,victory=won})
      series[i]={left=left,victory=won,start=copy(start),finish=copy(finish),bank=K.getCoinSackSavedAmount(K.getRuntimeActive()[1])}
    end
  end
  for _,codes in ipairs({"WWWW","WLW","LWWW","WWLW","WWWS","WWWL","WWWR"})do
    set({"28"})
    local a=K.chalice_greed
    local row={spins={}};out.chalice[codes]=row
    for n=1,#codes do
      local k=codes:sub(n,n)
      local r,c=resolvedBoard(n,k=="L"and "WWAAMWHDW" or "WWWAMDHAS")
      if k=="S"then r.isStoneSpin=true;c.isStoneSpin=true end
      if k=="R"then c.repeatSpin=true end
      local serial=a.beginSpin(c)
      local x={serial=serial};row.spins[n]=x
      x.accepted=a.noteOutcome(r,41,serial)
      x.first=a.getState(41).amount
      x.duplicate=a.noteOutcome(r,41,serial)
      x.afterRepeat=a.getState(41).amount
      x.done=a.finishSpin(41)
      x.final=a.getState(41).amount
      K.finishSpinModifiers()
    end
    row.payout=a.cashOut(41)
    row.second=a.cashOut(41)
  end
  for _,amount in ipairs({-1,0,1,2,3,6,100,200})do
    local group={};out.tooth[tostring(amount)]=group
    for _,nextValue in ipairs({0,1,2,100})do
      set({"31"})
      local g=K.gold_tooth
      local row={};group[tostring(nextValue)]=row
      for n=1,3 do
        local r,c=resolvedBoard(n,n==1 and "WWAAMWHDW" or "WWWAMDHAS")
        local serial=g.beginSpin(c)
        local x={serial=serial};row[n]=x
        x.accepted=g.noteWin(r,41,serial,amount)
        x.armed=g.getState(41).pending
        x.pending=g.hasPending(41,nextValue)
        x.consumed=g.consume(41,nextValue)
        x.repeatUse=g.consume(41,nextValue)
        K.finishSpinModifiers()
      end
    end
  end
  for _,ids in ipairs({{"16"},{"11"},{"16","11"}})do
    set(ids)
    local rows={};out.clock[table.concat(ids," ")]=rows
    for i,code in ipairs({"WWAAMWHDW","WWAAMWHDW","WWWAMDHAS","WWWAMDHAS"})do
      if i==2 or i==3 then absorbCore("W")end
      local x={pre=K.getSpinPriceFlatReduction(),discount=K.getSpinPriceDiscount()}
      rows[i]=x
      local r,c,m=resolvedBoard(i,code)
      x.applied=take(m,"costStepReduction priceDiscount")
      K.onSpinResult(r,c)
      x.after=K.getSpinPriceFlatReduction()
      K.finishSpinModifiers()
    end
  end
  for _,echo in ipairs({false,true})do
    set(echo and {"10","32"} or {"10"})
    local row={limit=K.mercContractMaxUses(),waves={}}
    out.mercenary[tostring(echo)]=row
    if echo then row.target=K.echo_shell.selectTarget("MercContract",41,{})end
    for w=41,45 do
      local group={};row.waves[#row.waves+1]=group
      for n=1,3 do
        local x={};group[n]=x
        local state=K.getMercContractState(w)
        x.before=take(state or {available=false,removed=true},"cost uses echo ordinary remainingUses used available removed")
        local candidates,opened=K.beginMercContract(w)
        x.opened=opened or false
        if candidates then
          local v=K.getMercContractState(w)
          local chosen=candidates[n]
          x.count=#candidates
          x.valid=K.canCompleteMercContract(w,v.instance,chosen)
          x.stale=K.canCompleteMercContract(w+1,v.instance,chosen)
          x.copied=K.canCompleteMercContract(w,v.instance,copy(chosen))
          x.done=K.completeMercContract(w,v.instance,chosen)
          x.duplicate=K.completeMercContract(w,v.instance,chosen)
        end
        x.after=take(K.getMercContractState(w) or {available=false,removed=true},"cost uses echo ordinary remainingUses used available removed")
      end
      K.onBattleStart({waveId=w,remainingBaseSpins=0})
      K.onBattleEnd({waveId=w,victory=true})
    end
  end
  return out
 end)
end
end
