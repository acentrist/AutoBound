local function factionPools()
 local pool={}
 local owners=module("data.awakening").units
 for _,id in ipairs(sortedKeys(owners))do
  local def=owners[id]
  local f=F.getForUnit({sym=def.sym,grade=def.grade,rank=3,subclass=def.key,
                        subclassKey=def.key,subclassName=def.name})
  if f then
   pool[f]=pool[f]or{}
   pool[f][#pool[f]+1]=id
  end
 end
 return pool
end
local function factionLine(ids,n,dupes)
 local spec={}
 for i=1,n do
   local id=ids[dupes and 1 or i]
   local def=module("data.awakening").units[id]
   spec[i]={def.sym,def.grade,3,def.key}
 end
 local b,u=lineup(spec)
 assert(b:beginBattle(area(),{}))
 return b,u
end
local function factionTest(f,ids,n,duplicates)
  local b,ui=factionLine(ids,n,duplicates)
  local a=b.allies[1]
  local z=Z.faction
  local row={total=n,count=F.countUniqueTypes(b.allies)[f],
             synergy=copy(b.factionSynergy[f]),owner=A.identity(a),maxhp=a.maxhp,
             aspd=a._factionAspdBonus,shield=a._factionShieldMax,
             healing=z.healMultiplier(b,a),gear={z.gearOf(b)},
             basic=z.scaleSkillDamage(b,a,100,false),skill=z.scaleSkillDamage(b,a,100,true)}
  local e={maxhp=1000,hp=400,side="enemy",kind="Goblin",x=475,y=280,speed=60}
  if f=="outlaw"then
    row.hits={}
    for _,hp in ipairs({0,1,390,399,400,401,500,1000})do
      e.hp=hp
      row.hits[tostring(hp)]=z.modifyOutlawDamage(b,e,100,a)
    end
  elseif f=="abyss" then
    row.first=z.abyssGrudgeMul(b,a,e)
    z.markAbyssGrudge(b,a,e,{})
    row.next=z.abyssGrudgeMul(b,a,e)
    row.time=z.abyssGrudgeLeft(b,e)
  elseif f=="empire" then
    row.absorbed={z.absorbEmpireShield(a,10,b,true)}
    row.left=a._factionShieldHP
    row.overflow={z.absorbEmpireShield(a,1000,b,true)}
  elseif f=="forest"then
    local hp=a.hp
    row.forest={}
    for _,v in ipairs({0.51,0.5,0.4,0.1})do
      a.hp=math.floor(hp*v)
      local r={before=a.hp}
      r.out=z.tryForestRecovery(b,a,hp)
      r.after=a.hp
      row.forest[#row.forest+1]=r
    end
  elseif f=="tribe"and n>1 then
    b.allies[2].hp=0;b.allies[2].alive=false
    z.onAllyDeath(b,b.allies[2])
    row.weakened=a._factionAspdBonus
  elseif f=="undead"then
    row.aura={}
    for i=0,12 do
      if i>0 then z.onEnemyDeath(b,copy(e)) end
      row.aura[i+1]=z.auraOfDeathMul(b,a)
    end
  end
  return row
end
suites.faction_teams=function()
  local pool=factionPools()
  local out={}
  for _,f in ipairs(sortedKeys(pool))do
    local ids=pool[f]
    local t={ids=ids,distinct={},duplicate={}};out[f]=t
    for n=1,#ids do
      t.distinct[n]=factionTest(f,ids,n,false)
      t.duplicate[n]=factionTest(f,ids,n,true)
    end
  end
  return out
end
-- A death must be processed through the combat update. Merely assigning
-- hp=0 and notifying the faction leaves the downed queue empty.
suites.miracle=function()
  local ids=factionPools().celestial
  local others={}
  for _,id in ipairs(ids)do
    if id~="A09" then others[#others+1]=id end -- Seraph has a separate revive
  end
  local out={}
  for _,n in ipairs({2,3})do
    local samples={};out[tostring(n)]=samples
    for j=1,6 do
      local b=factionLine(others,n)
      local u=b.allies[1]
      combatSetup(b,u,3)
      local row={ids={},tier=copy(b.factionSynergy.celestial),used=false,down={},returned={}}
      local fallen={}
      samples[j]=row
      for i,ally in ipairs(b.allies) do
        row.ids[i]=A.identity(ally)
        if i>1 then
          ally.x=462;ally.y=278;ally.hp=1
          fallen[i-1]=ally
        end
      end
      u.x=320;u.y=280
      for _,e in ipairs(b.enemies) do e.x=481;e.y=277;e.dmg=12 end
      for t=1,360 do
        b:update(1/60)
        for i,v in ipairs(fallen)do
          if v.hp<=0 or v._factionDowned then row.down[tostring(i)]=row.down[tostring(i)] or t end
        end
        if b.factionSynergy and b.factionSynergy.miracleUsed then
          row.used=true;row.tick=row.tick or t
          local done=true
          for i,v in ipairs(fallen)do
            if v.hp>1 and not row.returned[tostring(i)]then
              local record=take(v,"hp maxhp alive dying _factionDowned")
              record.tick=t;row.returned[tostring(i)]=record
            end
            if not row.returned[tostring(i)]then done=false end
          end
          if done then break end
        end
        if b.mode~="battle" then break end
      end
    end
  end
  return out
end
