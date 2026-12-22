-- A stat-table key is not a unique recruit. Keep symbol, rank, grade and option.
suites.roster=function()
  local base=field(1)
  local roster={}
  for _,sym in ipairs(symbols) do
    for rank=1,3 do
      for index,obj in ipairs(base:getSandboxClassOptions(sym,rank)) do
        local rec=options(base,sym,rank,obj)
        local u=copy(rec)
        u.rank=rank
        u.sym=sym
        u.absorbLV=1
        local code=sym.."/"..rank.."/"..index
        local b=field(1)
        addUnit(b,sym,rank,obj)
        assert(b:beginBattle(area(),{}),"Could not start "..code)
        local live=assert(b.allies[1],"No initial actor "..code)
        local stats=take(live,"sym grade rank absorbLV hp maxhp dmg atkPeriod atkTicks distance speed power role faction subclass subclassKey subclassName maxImprintSlots attackTarget")
        stats.randomOption=idOf(live.randomOption)
        stats.skillIds=skillIds(live)
        stats.skill=idOf(live.primarySkillDef)
        stats.typeKey=F.getUnitTypeKey(live)
        local target=rank+1
        local choices={}
        if target<=3 then choices=details(G.getPromotionOptions(u,target)) end
        local record={
          key=code,symbol=sym,rank=rank,index=index,grade=rec.grade,
          option=take(obj,"id name asset g maxG"),base=H.getSubclassBaseStats(obj),
          skills=skillIds(u),faction=F.getForUnit(u),awakeningOwner=A.identity(u),
          signature=idOf(B.signatureImprint(u)),promotions=choices,battle=stats
        }
        roster[#roster+1]=record
      end
    end
  end
  return roster
end
suites.signatures=function()
  return map({"W","A","M","H","S","D","J","Joker"},function(sym)
    return map(grades,function(grade)
      local base={sym=sym,grade=grade}
      local plain=idOf(B.signatureImprint(base)) or false
      base.jackpot5th=true
      return {plain=plain,jackpot5th=idOf(B.signatureImprint(base)) or false}
    end)
  end)
end
suites.power=function()
  local rows={}
  for _,hp in ipairs({0,1,35,70,120,650,10000}) do
    for _,atk in ipairs({0,1,9,25,124,500}) do
      for _,rate in ipairs({0,0.1,0.8,1,1.5,2,3.3,10,20,100}) do
        local v={hp=hp,atk=atk,rate=rate}
        v.dps=P.dps(atk,rate)
        v.power=P.power(hp,atk,rate)
        v.simple=P.powerSimple(hp,atk,rate)
        v.h,v.a,v.r=P.norms(hp,atk,rate)
        if rate>0 then
          v.combat=P.combatPower({maxhp=hp,dmg=atk,atkPeriod=1/rate})
        end
        rows[#rows+1]=v
      end
    end
  end
  return rows
end
suites.growth=function()
  return seq(0,1000,function(n)
    local evo=C.evolution
    local t=evo.getAbsorbLvMultipliers(n)
    return {input=n,hp=t.hp,atk=t.atk,aspd=t.aspd,
            generalLevels=evo.effectiveAbsorbLevels(n,evo.absorbGrowthEfficiency),
            speedLevels=evo.effectiveAbsorbLevels(n,evo.absorbAspdEfficiency)}
  end)
end

-- Query the six ordinary families and the Joker. Resolve the next promotion on
-- the actor created by beginBattle, which may have acquired a default subclass.
local function spawnForm(sym,grade,rank,choice)
  local b=field(1)
  local opts={grade=grade,rankOverride=rank}
  if choice then
    opts.subclass=choice.id
    opts.subclassKey=choice.id
    opts.subclassName=choice.name
  end
  b:spawn(sym,1,opts)
  b.rosterSpawnMeta[1].randomOption=nil
  b.rosterSpawnMeta[1].randomOptions={}
  assert(b:beginBattle(area(),{}))
  return assert(b.allies[1])
end
local function describeForm(actor,choice,rank)
  local t=take(actor,"sym grade subclass subclassKey subclassName hp maxhp dmg atkPeriod atkTicks distance speed power role maxImprintSlots")
  t.rank=rank
  t.skills=skillIds(actor)
  t.primary=idOf(actor.primarySkillDef)
  t.faction=F.getForUnit(actor)
  t.owner=A.identity(actor)
  t.signature=idOf(B.signatureImprint(actor))
  if choice then t.id=choice.id; t.name=choice.name end
  return t
end
suites.branches=function()
  local rows={}
  for _,sym in ipairs(symbols) do
    local eligible=sym=="Joker" and {"special"} or C.unitGrades.order
    for _,grade in ipairs(eligible) do
      local base=spawnForm(sym,grade,1)
      local record=describeForm(base,nil,1)
      record.choices={}
      for _,m in ipairs(G.getPromotionOptions(base,2) or {}) do
        local promoted=spawnForm(sym,grade,2,m)
        local leaf=describeForm(promoted,m,2)
        leaf.next={}
        for _,v in ipairs(G.getPromotionOptions(promoted,3) or {}) do
          local dest=spawnForm(sym,grade,3,v)
          leaf.next[#leaf.next+1]=describeForm(dest,v,3)
        end
        record.choices[#record.choices+1]=leaf
      end
      rows[#rows+1]=record
    end
  end
  return rows
end
suites.factions=function()
  return map(F.ids,function(id)
    return seq(0,12,function(n)
      return {count=n,value=F.getSynergyValue(id,n),next=F.getNextThreshold(id,n),
              maximum=F.getMaxThreshold(id)}
    end)
  end)
end
