-- Scratch battle fields, one fixed 1/60 update per tick. The enemy buffer
-- changes HP-dependent effects. Never interpret this as a real wave or a score.
local function fixture(sym,grade,rank,choice,gear,trait,other)
  local b,ui=field(1)
  for i,slot in ipairs(gear or {}) do
    local item=copy(assert(I.getById(slot[1])))
    item.level=slot[2] or item.maxLevel
    ui._itemPurchased[i]=item
  end
  local opts={grade=grade,rankOverride=rank}
  if choice then
    opts.subclass=choice.id
    opts.subclassKey=choice.id
    opts.subclassName=choice.name
  end
  b:spawn(sym,1,opts)
  local meta=b.rosterSpawnMeta[1]
  -- The ordinary Joker spawn path clamps rank to 1. Supply the requested
  -- promoted rank explicitly on our scratch metadata before construction.
  local assigned=meta.rankOverride or 1
  if sym=="Joker" then meta.rankOverride=rank end
  meta.randomOption=trait
  meta.randomOptions=trait and {trait} or {}
  if other then
    b:spawn("W",1,{grade="normal",rankOverride=1})
    b.rosterSpawnMeta[2].randomOption=nil
    b.rosterSpawnMeta[2].randomOptions={}
  end
  assert(b:beginBattle(area(),{}))
  local actor
  for _,ally in ipairs(b.allies) do
    if ally.rosterIndex==1 then actor=ally;break end
  end
  assert(actor,"Missing original ally")
  return b,actor,ui,assigned
end
local function combatSetup(b,a,targets)
  for _=2,targets do assert(b:sandboxSpawnEnemy("Goblin",{})) end
  for _=1,40 do b:update(1/60) end
  assert(#b.enemies>=targets,"No enemy to test")
  a.x=450
  a.y=280
  for _,ally in ipairs(b.allies) do
    if ally~=a and ally.rosterIndex==2 then
      ally.x=395;ally.y=270;ally.hp=math.max(1,math.floor(ally.maxhp/2))
    end
  end
  for i,e in ipairs(b.enemies) do
    e.x=488+17*(i-1);e.y=280+5*(i-1)
    e.hp=100000;e.maxhp=100000;e._baseMaxHP=100000
  end
end
local function runActor(sym,grade,rank,choice,secondary)
  local b,a,ui,assigned=fixture(sym,grade,rank,choice,nil,nil,secondary)
  local skill=a.skill
  local row={requestedRank=rank,spawnRank=assigned,actorRank=a.rank or 1,primary=idOf(a.primarySkillDef),start=take(a,"hp maxhp dmg atkTicks atkPeriod distance power"),
             casts={},damageEvents={},minHp=a.hp,peakAllies=#b.allies,peakEnemies=0}
  if skill then row.skill=take(skill,"_skillDataId kind cd dur range dmgMul maxTargets releaseFrame") end
  combatSetup(b,a,secondary and 3 or 1)
  local lastSkill=0
  local lastDamage=0
  local seen={}
  for tick=1,900 do
    local prev=skill and skill.cdT or 0
    local was=skill and skill.active
    b:update(1/60)
    row.ticks=tick
    if b.mode~="battle" then row.stop="transition";break end
    if skill and ((skill.active and not was) or (skill.cdT or 0)<prev-0.25) then
      if #row.casts<12 then
        row.casts[#row.casts+1]={tick=tick,entered=skill.active and not was or false,
                                 cooldownDrop=(skill.cdT or 0)<prev-0.25}
      end
    end
    local damage=a._battleDamageDealt or 0
    local dealt=a._battleSkillDamageDealt or 0
    if damage~=lastDamage or dealt~=lastSkill then
      if #row.damageEvents<24 then
        row.damageEvents[#row.damageEvents+1]={tick=tick,total=damage-lastDamage,skill=dealt-lastSkill}
      end
      lastDamage=damage;lastSkill=dealt
    end
    if a.anim and a.anim.name then seen[a.anim.name]=true end
    row.minHp=math.min(row.minHp,a.hp)
    row.peakAllies=math.max(row.peakAllies,#b.allies)
    row.peakEnemies=math.max(row.peakEnemies,#b.enemies)
    if a.hp<=0 then row.stop="ally_hp";break end
    if #b.enemies==0 or b.enemies[1].hp<=0 then row.stop="enemy_hp";break end
    if b.gameOver then row.stop="game_over";break end
  end
  row.stop=row.stop or "time"
  row.animations=sortedKeys(seen)
  row.finish=take(a,"hp maxhp _battleDamageDealt _battleTaken _battleTakenShield _battleSkillDamageDealt _battleHealed _battleKills _battleDeaths")
  return row
end

suites.combat_samples=function()
  local tests={}
  local function test(sym,grade,rank,choice,code)
    local row=runActor(sym,grade,rank,choice,false)
    tests[code]=row
    if row.primary and #row.casts==0 and (row.finish._battleSkillDamageDealt or 0)==0 then
      row.group=runActor(sym,grade,rank,choice,true)
    end
  end
  for _,sym in ipairs(symbols) do
    local choices=sym=="Joker" and {"special"} or C.unitGrades.order
    for _,grade in ipairs(choices) do
      local key=sym.."/"..grade.."/"
      test(sym,grade,1,nil,key.."1")
      local base=spawnForm(sym,grade,1)
      for i,m in ipairs(G.getPromotionOptions(base,2)) do
        test(sym,grade,2,m,key.."2."..i)
        local mid=spawnForm(sym,grade,2,m)
        for j,v in ipairs(G.getPromotionOptions(mid,3)) do
          test(sym,grade,3,v,key.."3."..i.."."..j)
        end
      end
    end
  end
  return tests
end
