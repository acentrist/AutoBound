-- Measure opening effects on newly constructed actors. A maxed inventory is
-- a controlled test input, not an assertion that every loadout is purchasable.
local function opening(sym,gear,trait)
  local b,a,ui=fixture(sym,"normal",1,nil,gear,trait)
  local row=take(a,"maxhp dmg atkPeriod atkTicks speed distance power")
  row.allies=#b.allies
  if #ui._itemPurchased>#(gear or {}) then
    row.temporary={}
    for i=#(gear or {})+1,#ui._itemPurchased do
      row.temporary[#row.temporary+1]=assert(ui._itemPurchased[i].id)
    end
  end
  return row
end
local function stageItems()
  local t={}
  for _,d in ipairs(I.getAll()) do
    if I.isAvailableForStage(d,1) then t[#t+1]=d.id end
  end
  table.sort(t)
  return t
end
suites.item_opening=function()
  local items=stageItems()
  local data={}
  for _,symbol in ipairs({"W","A","S","H","D","M"}) do
    local row={baseline=opening(symbol),items={}}
    for _,id in ipairs(items) do
      local item=I.getById(id)
      row.items[id]=seq(1,item.maxLevel,function(level)
        return opening(symbol,{{id,level}})
      end)
    end
    data[symbol]=row
  end
  return data
end
suites.item_pairs=function()
  local items=stageItems()
  local data={}
  for i,id in ipairs(items) do
    for j=i+1,#items do
      local second=items[j]
      local fwd=opening("W",{{id},{second}})
      local rev=opening("W",{{second},{id}})
      data[id.."+"..second]={forward=fwd,reverse=rev}
    end
  end
  return data
end
suites.trait_opening=function()
  local data={}
  for _,d in pairs(R.catalog) do
    local cases={}
    local sum=0
    for i,v in ipairs(d.variants or {}) do
      local x=sum+(v.chance or 1)/2
      local option=R.rollForId(d.id,function() return x end)
      if option then
        cases[i]={value=option.variant and option.variant.value,warrior=opening("W",nil,copy(option)),
                  archer=opening("A",nil,copy(option))}
      else
        cases[i]={returned=false}
      end
      sum=sum+(v.chance or 1)
    end
    data[d.id]=cases
  end
  return data
end
