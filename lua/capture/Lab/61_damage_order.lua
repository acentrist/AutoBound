-- Observe public gameplay callbacks only for the duration of a synchronous
-- synthetic test. The original functions run once with all arguments and returns.
local function observed(install,task)
  local previous={}
  local function watch(obj,key,callback)
    local original=assert(obj[key],"Missing callback "..key)
    assert(type(original)=="function")
    previous[#previous+1]={obj,key,original}
    obj[key]=function(...)
      callback(...)
      return original(...)
    end
  end
  local ok,result=pcall(function() install(watch);return task() end)
  for i=#previous,1,-1 do
    local v=previous[i]
    v[1][v[2]]=v[3]
  end
  if not ok then error(result) end
  return result
end
-- Install treatment inputs for one synchronous call. Restore even if the
-- installer itself fails. A replacement must name an existing function.
local function substituted(install,task)
  local previous={}
  local function replace(obj,key,nextFn)
    local fn=assert(obj[key],"Missing treatment dependency "..key)
    assert(type(fn)=="function"and type(nextFn)=="function")
    previous[#previous+1]={obj,key,fn}
    obj[key]=nextFn
  end
  local ok,value=pcall(function()install(replace);return task()end)
  for i=#previous,1,-1 do
    local x=previous[i]
    x[1][x[2]]=x[3]
  end
  if not ok then error(value)end
  return value
end
local function argLabel(v,actors)
  local kind=type(v)
  if kind=="number" or kind=="boolean" then return v end
  if kind=="table" then return actors[v] or v.kind or v.sym or "table" end
  return kind
end
local function parameters(actors,...)
  local args={}
  for i=1,select("#",...) do args[i]=argLabel(select(i,...),actors) end
  return args
end
suites.hit_traces=function()
  local scenarios={
    {id="base",sym="W",grade="normal"},{id="fist",sym="W",grade="normal",items={{"01",3}}},
    {id="shield",sym="W",grade="normal",items={{"02",3}}},
    {id="both",sym="W",grade="normal",items={{"01",3},{"02",3}}},
    {id="reverse",sym="W",grade="normal",items={{"02",3},{"01",3}}},
    {id="titan",sym="D",grade="legendary",rank=3}
  }
  local rows={}
  for _,spec in ipairs(scenarios) do
    local choice
    if spec.id=="titan" then
      local t=module("data.awakening").units.D07
      choice={id=t.key,name=t.name}
    end
    local b,a=fixture(spec.sym,spec.grade,spec.rank or 1,choice,spec.items)
    combatSetup(b,a,1)
    local e=b.enemies[1]
    local actors={[b]="field",[a]="ally",[e]="enemy"}
    local events={}
    local tick=0
    local function hooks(watch)
      local function add(parent,keys,prefix)
        for key in keys:gmatch("%S+") do
          local name=prefix.."."..key
          watch(parent,key,function(...)
            if #events<500 then events[#events+1]={tick=tick,call=name,args=parameters(actors,...)} end
          end)
        end
      end
      add(A,"basicStart basicRelease beforeDamage afterDamage actualLoss consumeShields onHurt","awakening")
      add(Z.battle_meter,"hit shielded","meter")
      add(E,"modifyDamageToEnemy modifyDamageToAlly","endless")
      add(X,"modifyDamageToEnemy modifyDamageToAlly","boss")
      add(Z.sturdy_shield,"absorb","sturdy_shield")
      add(Z.faction,"absorbEmpireShield modifyOutlawDamage markAbyssGrudge scaleSkillDamage abyssGrudgeMul","faction")
    end
    local deltas={}
    observed(hooks,function()
      for j=1,260 do
        tick=j
        local lastHp,lastEnemy,shield=a.hp,e.hp,a._battleTakenShield or 0
        b:update(1/60)
        if a.hp~=lastHp or e.hp~=lastEnemy or (a._battleTakenShield or 0)~=shield then
          deltas[#deltas+1]={tick=j,loss=lastHp-a.hp,damage=lastEnemy-e.hp,shield=(a._battleTakenShield or 0)-shield}
        end
        if a.hp<=0 or e.hp<=0 then break end
      end
    end)
    rows[spec.id]={events=events,deltas=deltas}
  end
  return rows
end
