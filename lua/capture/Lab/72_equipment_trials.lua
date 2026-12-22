-- Record distinct first hits, counters, HP changes and level lookups.
-- Gear above its purchase cap is a synthetic level input. Recruitment and
-- trait eligibility are separate from this controlled combat screen.
do
local function runLoadout(owner,kind,id,level,trait)
  local def=assert(module("data.awakening").units[owner])
  local choice={id=def.key,name=def.name}
  local gear=id and {{id,level}} or nil
  local calls={}
  local phase="setup"
  local function install(watch)
    if id then
      watch(I,"levelValue",function(item,param)
        if type(item)=="table" and item.id==id and type(param)=="string" then
          local k=phase.."/"..param
          calls[k]=(calls[k] or 0)+1
        end
      end)
    end
  end
  local row=observed(install,function()
    local b,a,ui=fixture(def.sym,def.grade,3,choice,gear,trait and copy(trait),kind=="pressure")
    phase="ticks"
    local x=arena(b,a,kind,720,true)
    x.actor=A.identity(a)
    x.rank=a.rank
    x.options={}
    for _,option in ipairs(a.randomOptions or {})do
      x.options[#x.options+1]={id=option.id,value=option.variant and option.variant.value}
    end
    if id then
      x.stock={}
      for _,item in ipairs(ui._itemPurchased)do
        x.stock[#x.stock+1]={id=item.id,lv=item.level,temporary=item._peddler and true or false}
      end
    end
    return x
  end)
  if id then row.requests=calls end
  return row
end

-- Start every comparison arm with the same public RNG. Effects that
-- consume their own draws can still move the subsequent stream.
local function loadoutBattle(...)
  return seeded(993,runLoadout,...)
end
local function equipmentOwners()
  return {"W09","A10","M09","S10","H09","D09"}
end
suites.combat_controls=function()
  local out={}
  for _,owner in ipairs(equipmentOwners())do
    out[owner]=map({"single","pressure","crowd","death"},function(kind)
      return loadoutBattle(owner,kind)
    end)
  end
  return out
end

-- Repeated controls bound visible variation even with the public seed fixed.
suites.equipment_repeats=function()
  local out={}
  for _,owner in ipairs(equipmentOwners())do
    out[owner]=map({"single","pressure","crowd","death"},function(kind)
      return {repeatSeed=loadoutBattle(owner,kind),otherSeed=seeded(997,runLoadout,owner,kind)}
    end)
  end
  return out
end

suites.item_combat=function()
  local out={}
  for _,id in ipairs(stageItems())do
    status("item combat "..id)
    local spec=I.getById(id)
    local row={};out[id]=row
    local train=({["31"]="W09",["32"]="A10",["33"]="S10",["34"]="M09",["35"]="H09",
                  ["36"]="D09",["37"]="W09",["38"]="A10",["40"]="M09"})[id]
    for lv=1,spec.maxLevel+1 do
      local cases={};row[lv]=cases
      local function run(owner,kind)
        local key=owner.."/"..kind
        cases[key]=loadoutBattle(owner,kind,id,lv)
      end
      run("W09","pressure")
      run("A10","crowd")
      run(train or "M09","single")
      if train and train~="W09" then run(train,"pressure") end
      if id=="03" or id=="14" or id=="16" or id=="50" then run("W09","death") end
    end
  end
  return out
end

suites.trait_combat=function()
  local out={}
  for _,d in pairs(R.catalog)do
    status("trait combat "..d.id)
    local row={};out[d.id]=row
    local sum=0
    for i,v in ipairs(d.variants or {})do
      local chance=v.chance or 1
      local option=R.rollForId(d.id,function()return sum+chance/2 end)
      if option then
        local cases={};row[i]=cases
        cases["W09/pressure"]=loadoutBattle("W09","pressure",nil,nil,option)
        cases["A10/single"]=loadoutBattle("A10","single",nil,nil,option)
        if d.id=="07" then cases["W09/death"]=loadoutBattle("W09","death",nil,nil,option) end
        if d.id=="22" or d.id=="30" then cases["M09/pressure"]=loadoutBattle("M09","pressure",nil,nil,option) end
      else row[i]={unavailable=true} end
      sum=sum+chance
    end
  end
  return out
end
end
