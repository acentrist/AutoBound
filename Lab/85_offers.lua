-- The maximum-size query investigates eligibility. Only ordinary three-card
-- draws are used for measured frequencies. No purchase or ownership is saved.
suites.shop_rules=function()
  local out={weights={},inventory={}}
  for wave=1,1000 do out.weights[wave]=copy(I.weightsForWave(wave)) end
  local all=stageItems()
  for _,id in ipairs(all) do
    local item=assert(I.getById(id))
    local rec={};out.inventory[id]=rec
    for _,level in ipairs({0,item.maxLevel-1,item.maxLevel}) do
      local gear={}
      if level>0 then
        local slot=copy(item)
        slot.level=level
        gear[1]=slot
      end
      local seen={}
      for _,v in ipairs(I.offer(#all+1,41,gear)) do seen[v.id]=true end
      rec[tostring(level)]=sortedKeys(seen)
    end
  end
  return out
end

local function tallyOffer(fn,n)
  local entry={trials=n,duplicate=0,positions={},totals={},size={},legendary={},pairs={}}
  for trial=1,n do
    local choices=fn()
    local seen={}
    local count=0
    for rank,v in ipairs(choices) do
      local id=v.id
      if seen[id] then entry.duplicate=entry.duplicate+1 end
      for prior in pairs(seen) do
        local pair=prior<id and prior.."+"..id or id.."+"..prior
        addCount(entry.pairs,pair)
      end
      seen[id]=true
      addCount(entry.totals,id)
      local rarity=v.rarity or "?"
      if rarity=="L" or rarity=="LEGEND" then count=count+1 end
      entry.positions[rank]=entry.positions[rank] or {}
      addCount(entry.positions[rank],rarity)
    end
    addCount(entry.size,tostring(#choices))
    addCount(entry.legendary,tostring(count))
  end
  return entry
end
suites.shop_draws=function()
  local out={}
  for _,w in ipairs({1,4,5,10,11,14,15,20,21,41,100}) do
    out[tostring(w)]=tallyOffer(function() return I.offer(3,w,{}) end,2000)
  end
  return out
end

-- Machine selection and ownership are title-screen module state. Both are
-- restored even on failure and never carried out of the synthetic test.
local function machineTrials(task)
  local before=M.get()
  local ok,result=pcall(withCores,function(set)
    local both={}
    for _,machine in ipairs({"nudge","blast"}) do
      M.set(machine)
      both[machine]=task(machine,set)
    end
    return both
  end)
  M.set(before)
  if not ok then error(result) end
  return result
end
suites.echo_targets=function()
  return machineTrials(function(machine,set)
    local out={}
    for _,id in ipairs(K.getIds()) do
      if M.coreFits(K.getById(id),machine) then
        set({id})
        local instance=assert(K.getRuntimeActive()[1])
        local shell=K.echo_shell
        out[id]={eligible=shell.isEligible(instance)==true,offer=shell.canOffer()==true,
                 definition=shell.isEligible(K.getById(id))==true}
      end
    end
    return out
  end)
end
suites.core_draws=function()
  return machineTrials(function(machine,set)
    local d={}
    for _,w in ipairs({1,2,3,4,5,6,7,8,9,10,11,15,21,30,41,100}) do
      set({})
      d[tostring(w)]=tallyOffer(function() return K.offer(3,w,{},{}) end,1500)
    end
    for _,owned in ipairs({"04","15","07 12 15 19","04 07 12 13 15 19 22","04 07 12 13 14 15 19 22","27"}) do
      local active={}
      for id in owned:gmatch("%S+") do active[#active+1]=id end
      set(active)
      local row=tallyOffer(function() return K.offer(3,41,{},{}) end,2000)
      row.owned=active
      d["held_"..table.concat(active,"_")]=row
    end
    set({})
    d.mercenary=tallyOffer(function()return K.offer(3,41,{},{MercContract=true})end,2000)
    return d
  end)
end
