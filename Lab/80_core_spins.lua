-- Core ownership is module-local. Reserve this suite for the clean title screen.
-- Restoring the original state is mandatory even if the inner test aborts.
local function withCores(task)
  local saved=copy(K.exportState())
  assert(not next(saved) and not next(K.getRuntimeActive()),"Existing run has active cores")
  local function selectCores(ids)
    K.importState({})
    local b,ui=field(1)
    for _,id in ipairs(ids) do
      K.select(copy(assert(K.getById(id))),b)
    end
    return b,ui
  end
  local ok,result=pcall(task,selectCores)
  local finished,err=pcall(K.finishSpinModifiers)
  K.importState(saved)
  assert(finished,err)
  assert(not next(K.getRuntimeActive()),"Core cleanup failed")
  if not ok then error(result) end
  return result
end
local function spinContext(w,first,paid,stone)
  return {waveId=w,isFirstSpin=first,isPaidSpin=paid,isStoneSpin=stone,
          isAutomaticCoreRepeat=false,unitGradeProbabilities=copy(C.unitGrades.probabilities)}
end

local function modifierSummary(p)
  local r=take(p,"jokerChance priceDiscount costStepReduction allyStatMul rewardMul boost boostOneShot forceWinOnce forceWinProb hammerFate goldenMaxGrade prismConvertChance")
  r.golden=p.goldenCell~=nil
  r.jokers=#p.forceJokerCells
  r.fixed=#p.forceCells
  if r.fixed>0 then
    r.forced={}
    for i,x in ipairs(p.forceCells) do r.forced[i]=x.symbol end
    table.sort(r.forced)
  end
  return r
end
local function prepare(ctx)
  local m=copy(K.prepareSpin(ctx))
  K.finishSpinModifiers()
  return m
end
local function absorbCore(sym)
  K.onAbsorb({waveId=41,info={victim={sym=sym}}})
end

suites.core_spins=function()
  return withCores(function(selectCores)
    local results={}
    for _,id in ipairs(K.getIds()) do
      local b=selectCores({id})
      local d=K.getById(id)
      local row={key=d.key,owned=K.isOwned(d),active=#K.getRuntimeActive(),
                 stored=copy(K.exportState()[1]),cases={},sequence={}}
      results[id]=row
      for name,ctx in pairs({
        first=spinContext(41,true,true,false),regular=spinContext(41,false,true,false),
        free=spinContext(41,false,false,false),stone=spinContext(41,true,false,true),
        automatic=spinContext(41,true,true,false),absorb=spinContext(41,false,true,false)
      }) do
        selectCores({id})
        if name=="absorb" then absorbCore("W") end
        if name=="automatic" then ctx.isAutomaticCoreRepeat=true end
        local pre={discount=K.getSpinPriceDiscount(),flat=K.getSpinPriceFlatReduction()}
        pre.modifiers=prepare(ctx)
        row.cases[name]=pre
      end
      selectCores({id})
      for i=1,13 do
        local ctx=spinContext(i<=12 and 41 or 42,i==1 or i==13,true,false)
        ctx.spinIndexInWave=i==13 and 1 or i
        row.sequence[i]=prepare(ctx)
      end
    end
    return results
  end)
end

-- Both inventory orders. Record only changes relative to an empty selection,
-- keeping random coordinates out of the comparison.
suites.core_pairs=function()
  return withCores(function(selectCores)
    local ids=K.getIds()
    table.sort(ids)
    local function sequence(selection,reference)
      selectCores(selection)
      assert(#K.getRuntimeActive()==#selection,"Core selection was incomplete")
      absorbCore("W")
      local r={}
      for i=1,6 do
        local ctx=spinContext(41,i==1,true,false)
        ctx.spinIndexInWave=i
        local s=modifierSummary(prepare(ctx))
        if reference then
          local changes={}
          for key,v in pairs(s) do
            if reference[i][key]~=v then changes[key]=v end
          end
          if next(changes) then r[tostring(i)]=changes end
        else r[i]=s end
      end
      return r
    end
    local baseline=sequence({})
    local out={baseline=baseline,pairs={},singles={}}
    for i,id in ipairs(ids) do
      out.singles[id]=sequence({id},baseline)
      for j=i+1,#ids do
        local id2=ids[j]
        local a,b=K.getById(id),K.getById(id2)
        if not (a.machine and b.machine and a.machine~=b.machine) then
          out.pairs[id.."+"..id2]={forward=sequence({id,id2},baseline),reverse=sequence({id2,id},baseline)}
        end
      end
    end
    return out
  end)
end
