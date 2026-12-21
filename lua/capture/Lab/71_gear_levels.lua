-- Battle and Training bonuses are independent arguments. The shop keeps
-- tracking raw levels. Inspect temporary stock and nested restoration as well.
do
local function inspectGear(x)
  local z={effective=I.levelOf(x),bonus=I.gearBonusOf(x),maxed=I.isMaxed(I.getById(x.id),{x}),values={}}
  for k in pairs(x.gearLevel)do z.values[k]=I.levelValue(x,k,x[k]) end
  return z
end
suites.gear_levels=function()
  local out={}
  for _,id in ipairs(stageItems())do
    local group={};out[id]=group
    local def=I.getById(id)
    for lv=1,def.maxLevel+1 do
      local row={cases={}};group[lv]=row
      local x=copy(def);x.level=lv
      local temp=copy(x);temp._peddler=true
      row.base=inspectGear(x)
      for _,pair in ipairs({{0,0},{0,1},{1,0},{1,1},{2,0},{0,2},{2,2},{3,3},{5,5},{1,10},{5,1},{1.5,2.5}})do
        local c={battle=pair[1],training=pair[2]}
        row.cases[#row.cases+1]=c
        I.withGearBonus(c.battle,c.training,function()
          c.stock=inspectGear(x)
          c.peddler=inspectGear(temp)
          I.withGearBonus(0,0,function()c.nested=json(inspectGear(x))==json(row.base)end)
          c.outer=json(inspectGear(x))==json(c.stock)
        end)
        c.restored=json(inspectGear(x))==json(row.base)
      end
    end
  end
  return out
end
end
