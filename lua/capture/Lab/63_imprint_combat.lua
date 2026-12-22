local function imprintSeeds()
  local cache={}
  for id,pair in pairs(donorTypes()) do
    local b,a=intakeSequence({"W","prism"},{pair,pair,pair,pair,pair})
    assert(a.imprints[1].level==5 and a.imprints[1].id==id)
    cache[id]=copy(a.imprints[1])
  end
  return cache
end
-- Force a fixed level via one accepted transfer. Equalize imprint inventory
-- on this private roster before the game constructs the combat actor.
local function leveledUnit(key,level,imprints)
  local def=assert(module("data.awakening").units[key])
  local b,ui=lineup({{def.sym,def.grade,3,def.key},{"A","normal"}})
  local a,v=b.rosterUnits[1],b.rosterUnits[2]
  v.absorbLV=(level-2)*3
  resolveVictim(b,a,v)
  assert(a.absorbLV==level)
  a.imprints=copy(imprints)
  assert(A.identity(a)==key)
  return b,a,ui
end
local function startProbe(key,imprints,kind)
  local b,v,ui=leveledUnit(key,29,imprints)
  assert(b:beginBattle(area(),{}))
  local u
  for _,ally in ipairs(b.allies) do if ally.rosterIndex==1 then u=ally;break end end
  assert(u and u.absorbLV==29 and #u.imprints==#imprints)
  local targets=kind=="single" and 1 or 4
  for i=2,targets do assert(b:sandboxSpawnEnemy("Goblin",{})) end
  for _=1,40 do b:update(1/60) end
  assert(#b.enemies>=targets)
  u.x=450;u.y=280
  local original={}
  for i,e in ipairs(b.enemies) do
    e.x=483+12*(i-1);e.y=280+2*(i-1)
    original[i]=e
    local hp=kind=="kill" and 200 or 8000
    e.maxhp=hp;e._baseMaxHP=hp;e.hp=kind=="kill" and 35 or hp
  end
  if kind=="death"then u.hp=1 end
  return b,u,original
end
local function measureCombat(key,imprints,kind,limit)
  local b,u,enemies=startProbe(key,imprints,kind)
  local effects={}
  local r={actor=A.identity(u),rank=u.rank,lv=u.absorbLV,hp=u.hp,maxhp=u.maxhp,imprints={},
           damage0=u._battleDamageDealt,skill0=u._battleSkillDamageDealt,peak=#b.allies,
           ticks=0,revived=0,mindmg=enemies[1].dmg,lowest=u.hp,peakEnemies=#b.enemies,
           effects=effects,startTotal=0,finalTotal=0,finalMaxTotal=0}
  for _,v in ipairs(enemies) do r.startTotal=r.startTotal+v.hp end
  for i,imp in ipairs(u.imprints)do r.imprints[i]=imp.id end
  for t=1,limit do
    local before=u.hp
    b:update(1/60)
    r.ticks=t
    r.peak=math.max(r.peak,#b.allies)
    r.peakEnemies=math.max(r.peakEnemies,#b.enemies)
    r.lowest=math.min(r.lowest,u.hp)
    r.mindmg=math.min(r.mindmg,enemies[1].dmg)
    for i,v in ipairs(enemies)do
      for _,name in ipairs({"stunT","poison","chill","shrinkDebuff","fear","blind","_storedDamage","_skywardRestWave"})do
        local x=v[name]
        if x and (type(x)~="number" or x>0) then effects[name]=(effects[name] or 0)+1 end
      end
    end
    if before<=0 and u.hp>0 then r.revived=r.revived+1 end
    if b.mode~="battle" or b.gameOver or #b.enemies==0 then break end
  end
  r.unit=take(u,"_battleDamageDealt _battleSkillDamageDealt _battleKills _battleDeaths _battleTaken _battleTakenShield _battleHealed hp maxhp dmg")
  r.damage=r.unit._battleDamageDealt-r.damage0
  r.skill=r.unit._battleSkillDamageDealt-r.skill0
  r.remaining={}
  for i,e in ipairs(enemies) do
    r.remaining[i]=e.hp
    r.finalTotal=r.finalTotal+math.max(0,e.hp)
    r.finalMaxTotal=r.finalMaxTotal+e.maxhp
  end
  r.netLoss=r.startTotal-r.finalTotal
  return r,u,enemies
end
-- The compact suite keeps one evaluation per cell. It provides observations
-- of triggers and interactions, not reliable estimates of stochastic DPS.
suites.imprint_combat=function()
  local seeds=imprintSeeds()
  local out={}
  local roles=module("data.awakening").units
  for _,key in ipairs(sortedKeys(roles))do
    if roles[key].grade=="prism" then
      status("imprint combat "..key)
      local row={};out[key]=row
      local function test(name,ids,modes)
        local imps={}
        for _,id in ipairs(ids) do imps[#imps+1]=assert(seeds[id]) end
        local group={};row[name]=group
        for _,mode in ipairs(modes)do group[mode]=seeded(983,measureCombat,key,imps,mode,480) end
      end
      test("none",{},{"single","crowd","kill","death"})
      for _,id in ipairs(sortedKeys(seeds))do
        local modes={"single","crowd"}
        if id=="execute" or id=="overdrive" or id=="overlord" or id=="soul_split" then modes[3]="kill" end
        if id=="self_destruct" or id=="revival" or id=="undying_soul" then modes[3]="death" end
        test(id,{id},modes)
      end
      test("ordinary_five",{"volley","brace","pierce","transfer","relentless"},{"single","crowd"})
      test("control_five",{"bash","blind","chill","shrink","fear"},{"single","crowd"})
      test("pressure_five",{"majesty","transfer","volley","relentless","poison"},{"single","crowd"})
      test("summon_five",{"shadow_clone","colossus_descent","majesty","ruin","overlord"},{"single","crowd","kill"})
      test("survival_five",{"block","lifesteal","revival","undying_soul","self_destruct"},{"single","crowd","death"})
    end
  end
  return out
end
