suites.item_levels=function()
  local data={}
  for _,d in ipairs(I.getAll()) do
    if I.isAvailableForStage(d,1) then
      local row={id=d.id,key=d.key,cap=d.maxLevel,levels={},kind=I.getType(d),
                 rarity=I.getRarity(d),unowned=I.owns({},d)}
      for level=1,d.maxLevel+1 do
        local x=copy(d)
        x.level=level
        local v={input=level,effective=I.levelOf(x),owned=I.owns({x},d),
                 maxed=I.isMaxed(d,{x}),values={},price=d.prices and d.prices[level]}
        for k,list in pairs(d) do
          if type(list)=="table" and type(list[1])=="number" and k~="prices" then
            v.values[k]=I.levelValue(x,k,list)
          end
        end
        row.levels[#row.levels+1]=v
      end
      data[d.id]=row
    end
  end
  return data
end
suites.core_filters=function()
  local result={}
  for _,id in ipairs(K.getIds()) do
    local c=assert(K.getById(id))
    result[id]={key=c.key,rarity=K.getRarity(c),machine=M.coreMachine(c),
                nudge=M.coreFits(c,"nudge"),blast=M.coreFits(c,"blast")}
  end
  return result
end
suites.stone_rules=function()
  local b,ui=field(41)
  local stones,pools={},{}
  for _,g in ipairs({"C","B","A","S"}) do
    local pool={}
    for i,stone in ipairs(T.poolForGrade(g)) do pool[i]=stone.id end
    pools[g]=pool
  end
  for _,d in ipairs(T.getAll()) do
    local p=T.effectiveProbs(copy(d.probs))
    stones[d.id]={id=d.id,key=d.key,grade=d.grade,stand=T.sellsOnStand(d),
                  price=T.standPrice(d,b,ui),effective=p,special=d.special}
  end
  return {prices=T.standPriceTable(b,ui),pools=pools,stones=stones}
end
suites.quest_contexts=function()
  local result={}
  local b,ui=field(1)
  local function create(count)
    local roster={}
    for i=1,count do
      local sym=symbols[(i-1)%6+1]
      local rank=(i-1)%3+1
      local choice=b:getSandboxClassOptions(sym,rank)[1]
      local u=options(b,sym,rank,choice)
      u.sym=sym
      u.rank=rank
      u.absorbLV=i*2
      u.faction=F.getForUnit(u)
      roster[i]=u
    end
    return roster
  end
  for _,machine in ipairs({"nudge","blast"}) do
    for _,w in ipairs({1,2,5,10,20,29,30,31,40,41,100}) do
      for _,count in ipairs({0,1,6,12}) do
        local t={machine=machine,wave=w,initial=w==1,coins=1000,essence=20,roster=create(count),
                 difficulty=3,finalWave=30,ui=ui}
        local f=Q.features(t)
        local row={machine=machine,wave=w,count=count,features=take(f,"units rank1 rank2 evenLV familyCount maxSame"),
                   available={}}
        for id,def in pairs(Q.byId) do
          row.available[id]=Q.isAvailable(def,t) and true or false
        end
        result[#result+1]=row
      end
    end
  end
  return result
end
suites.trait_rolls=function()
  local results={}
  for _,d in pairs(R.catalog) do
    local row={id=d.id,variants={},context=R.isContextEligible(d,{sym="W",rank=1,grade="normal"})}
    local sum=0
    for i,v in ipairs(d.variants or {}) do
      local delta=v.chance or 1
      local x=sum+delta/2
      local function draw() return x end
      local t=R.rollForId(d.id,draw)
      row.variants[i]={draw=x,id=t and t.id,value=t and t.variant and t.variant.value,
                       expected=v.value}
      sum=sum+delta
    end
    row.mass=sum
    results[d.id]=row
  end
  return results
end
suites.door_samples=function()
  local records={}
  for depth=1,40 do
    local b,ui=field(30+10*depth)
    b.wave.id=30+10*depth
    b.endless.doorDepth=depth
    local offer=assert(E.doorOffer(b,ui))
    local row={depth=depth,doors={},picks=E.doorPicks(depth)}
    for j,d in ipairs(offer.doors) do
      row.doors[j]=take(d,"body gear reward depth")
    end
    local repeatOffer=E.doorOffer(b,ui)
    row.retained=json(offer)==json(repeatOffer)
    records[depth]=row
  end
  return records
end
