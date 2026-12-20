-- A few opening items can remove the Wave 1 enemy during warm-up.
-- Give each present target a buffer on every warm-up tick, then refill
-- the target set if an opening effect delayed an entry.
local function itemWarmup(b,a,n)
  for i=2,n do assert(b:sandboxSpawnEnemy("Goblin",{})) end
  for t=1,40 do
    for _,e in ipairs(b.enemies)do e.hp=100000;e.maxhp=e.hp;e._baseMaxHP=e.hp end
    b:update(1/60)
  end
  local initial=#b.enemies
  for i=initial+1,n do assert(b:sandboxSpawnEnemy("Goblin",{})) end
  assert(#b.enemies==n,"Unexpected initial target count "..#b.enemies.."/"..n)
  a.x=450;a.y=280
  for i,e in ipairs(b.enemies)do e.x=488+17*(i-1);e.y=280+5*(i-1) end
  return initial
end
-- Sample a battle after 40 warm-up frames, with fixed placement. Record
-- distinct meters and target HP. Death, charm and summons can diverge from DPS.
local function arena(b,a,kind,limit,buffered)
  local warmup=(buffered and itemWarmup or combatSetup)(b,a,kind=="single" and 1 or 4)
  local original={}
  local team={}
  local r={ticks=0,warmup=warmup,initialTotal=0,finalTotal=0,initialMax=0,finalMax=0,
           peak=#b.allies,enemyPeak=#b.enemies,effects={},revived=0}
  for _,v in ipairs(b.allies)do
    if v.rosterIndex and v.rosterIndex>1 then
      team[#team+1]=v
      v.x=415;v.y=284;v.hp=math.max(1,math.floor(v.maxhp*0.38))
    end
  end
  for i,e in ipairs(b.enemies)do
    original[i]=e
    local hp=kind=="pressure" and i<4 and 180 or 18000
    e.hp=hp;e.maxhp=hp;e._baseMaxHP=hp
    if kind=="pressure" and i<4 then e.hp=18 end
    if kind=="single" then e.x=552 end
    if kind=="pressure" then
      e.x=478+(i-1)*17
      if i==4 then e.x=556 end
    end
    r.initialTotal=r.initialTotal+e.hp
    r.initialMax=r.initialMax+e.maxhp
  end
  if kind=="pressure" then a.hp=math.max(1,math.floor(a.maxhp*0.27)) end
  if kind=="death" then a.hp=1 end
  r.initial=take(a,"hp maxhp dmg atkPeriod distance _battleDamageDealt _battleHealed _battleTaken _battleTakenShield _battleKills _battleItemDamageDealt _battleHealedItem _battleSkillDamageDealt")
  r.firstHit=0
  r.lastHit=0
  r.lowest=a.hp
  r.allyStart=team[1] and team[1].hp
  local effects={"stunT","poison","chill","shrinkDebuff","fear","blind","_storedDamage","_skywardRestWave","bindT","burn","bleed"}
  for j=1,limit do
    local prev=a.hp
    local loss=a._battleDamageDealt
    b:update(1/60)
    if a._battleDamageDealt>loss then
      if r.firstHit==0 then r.firstHit=j end
      r.lastHit=j
    end
    r.ticks=j
    r.peak=math.max(r.peak,#b.allies)
    r.enemyPeak=math.max(r.enemyPeak,#b.enemies)
    r.lowest=math.min(r.lowest,a.hp)
    for _,v in ipairs(original)do
      for _,name in ipairs(effects) do
        local x=v[name]
        if x and (type(x)~="number" or x>0) and not r.effects[name] then r.effects[name]=j end
      end
    end
    if prev<=0 and a.hp>0 then r.revived=r.revived+1 end
    if b.mode~="battle" or b.gameOver or #b.enemies==0 then break end
  end
  for _,v in ipairs(original)do
    r.finalTotal=r.finalTotal+math.max(0,v.hp)
    r.finalMax=r.finalMax+v.maxhp
  end
  r.finish=take(a,"hp maxhp dmg atkPeriod distance _battleDamageDealt _battleHealed _battleTaken _battleTakenShield _battleKills _battleItemDamageDealt _battleHealedItem _battleSkillDamageDealt _battleDeaths")
  r.allyEnd=team[1] and team[1].hp
  r.allyDamage=team[1] and team[1]._battleDamageDealt
  return r
end
