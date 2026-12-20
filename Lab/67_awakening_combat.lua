do
-- The Joker path clamps rank to one on spawn. Restore the explicitly
-- requested final branch on the private roster and clear its pending choice.
local function preparedOwner(owner,lv,accepted,support)
  local def=assert(module("data.awakening").units[owner])
  local spec={{def.sym,def.grade,3,def.key},{"A","normal"}}
  if support then spec[3]={"W","normal"} end
  local b,ui=lineup(spec)
  local a,v=b.rosterUnits[1],b.rosterUnits[2]
  if support then b.rosterUnits[3].x=805;b.rosterUnits[3].y=350 end
  a.x=150;a.y=265
  v.absorbLV=(lv-2)*3
  resolveVictim(b,a,v)
  assert(a.absorbLV==lv and A.identity(a)==owner)
  a.imprints={}
  if a.sym=="Joker" then
    a.rank=3
    b.rosterSpawnMeta[1].rankOverride=3
    a.needsClassSelect=false
    a.pendingRank=nil
    a.classSelectTargetRank=nil
    a.classSelectBaseStats=nil
  end
  if accepted then a.awakening=copy(accepted.awakening) end

  return b,a,ui
end
local function awakeBattle(owner,accepted,level,kind)
  local b,a=preparedOwner(owner,level,accepted,kind=="pressure")
  local seen,selected={},{}
  if accepted then
    for _,id in ipairs(accepted.awakening.selected)do
      selected[id]=true
      seen[id]={}
    end
  end
  local u,active,lvAtStart
  local function install(watch)
    for _,fn in ipairs({"has","level","param","value"})do
      watch(A,fn,function(who,id,key)
        if not selected[id] then return end
        local loc
        if active then
          if who~=u then return end
          loc="ticks"
        elseif who==a or (type(who)=="table" and who.rosterIndex==1) then
          loc="setup"
        else return end
        local entry=seen[id]
        local label=loc.."_"..fn
        if fn=="param" and type(key)=="string" then label=label.."_"..key end
        entry[label]=(entry[label] or 0)+1
      end)
    end
  end
  local x=observed(install,function()
    assert(b:beginBattle(area(),{}),"Battle blocked "..owner.."/"..level)
    for _,ally in ipairs(b.allies) do if ally.rosterIndex==1 then u=ally;break end end
    assert(u,"Missing awakening owner "..owner)
    lvAtStart=u.absorbLV
    active=true
    return arena(b,u,kind,720)
  end)
  x.actor=A.identity(u)
  x.level=lvAtStart
  x.endLevel=u.absorbLV
  x.rank=u.rank
  x.stage=A.stage(u)
  x.selected={}
  for id in pairs(selected)do
    x.selected[id]={has=A.has(u,id),level=A.level(u,id)}
  end
  x.lookups=seen
  return x
end
suites.awakening_combat=function()
  local out={}
  for _,owner in ipairs(sortedKeys(module("data.awakening").units))do
    status("awakening combat "..owner)
    local row={choices={}};out[owner]=row
    row.boundary={single=awakeBattle(owner,nil,29,"single"),pressure=awakeBattle(owner,nil,29,"pressure")}
    eachChoice(owner,function(first,v)
      local cases={}
      row.choices[first]=cases
      cases.single=awakeBattle(owner,v,30,"single")
      cases.pressure=awakeBattle(owner,v,30,"pressure")
      for step=2,3 do
        local offer=assert(A.offer(v,firstDraw))
        assert(A.choose(v,offer[1]))
      end
      cases.triple=awakeBattle(owner,v,100,"pressure")
    end)
  end
  return out
end
end
