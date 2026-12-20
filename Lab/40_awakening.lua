-- Inject a bounded draw callback supported by the offer API. This selects inputs
-- on an isolated unit, never a live reward. Enumerate first-choice candidates.
suites.awakening_trials=function()
  local result={}
  local definitions=module("data.awakening").units
  for _,id in ipairs(sortedKeys(definitions)) do
    local def=definitions[id]
    local function make(level)
      return {sym=def.sym,grade=def.grade,rank=def.rank,subclass=def.key,
              subclassName=def.name,absorbLV=level}
    end
    local u=make(300)
    local pool=A.pool(u)
    local r={identity=A.identity(u),signature=idOf(B.signatureImprint(u)),pool=copy(pool),
             capacity=A.capacity(u),firstChoices={},steps={}}
    r.thresholds=map({1,28,29,30,31,59,60,61,99,100,101,159,160,249,250},function(n)
      return A.eligible(make(n))
    end)
    for index=1,#pool do
      local a=make(300)
      local function draw(n) return math.min(n,index) end
      local offer=A.offer(a,draw)
      for _,candidate in ipairs(offer or {}) do
        if not r.firstChoices[candidate] then
          local v=copy(a)
          local accepted=A.choose(v,candidate)
          r.firstChoices[candidate]={accepted=accepted,stage=A.stage(v),level=A.level(v,candidate),
                                     has=A.has(v,candidate),draw=index,offer=copy(offer)}
        end
      end
    end
    for step=1,5 do
      if not A.eligible(u) then break end
      local limits={}
      local function draw(n) limits[#limits+1]=n;return 1 end
      local offer=A.offer(u,draw)
      if not offer or not offer[1] then break end
      local data={offered=copy(offer),drawLimits=limits,selected=offer[1]}
      data.repeatOffer=copy(A.offer(u,draw))
      data.invalidChoice=A.choose(copy(u),"__not_offered__")
      data.accepted=A.choose(u,offer[1])
      data.level=A.level(u,offer[1])
      data.stage=A.stage(u)
      data.levels=copy(u.awakening.levels)
      data.nextEligible=map({29,30,59,60,99,100,159,160,249,250},function(n)
        local probe=copy(u)
        probe.absorbLV=n
        return A.eligible(probe)
      end)
      r.steps[#r.steps+1]=data
    end
    result[id]=r
  end
  return result
end
