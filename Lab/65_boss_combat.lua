-- W09 is a fixed melee attacker. Expose one enemy at a time. Use both
-- sandbox bosses and actual spawns from a Stage 1 gatekeeper wave.
local function bossTrial(kind,w,id,seeds)
  local held=id=="none" and {} or {assert(seeds[id])}
  local b=leveledUnit("W09",29,held)
  if w then b.wave.id=w-1;b.endless.wave=w end
  assert(b:beginBattle(area(),{}))
  local a=b.allies[1]
  for i=1,40 do b:update(1/60) end
  local e
  if not w then
    assert(b:sandboxSpawnEnemy(kind,{}))
    e=b.enemies[#b.enemies]
  else
    for _,v in ipairs(b.enemies)do if v.isBoss then e=v;break end end
    assert(e,"no gatekeeper on W"..w.." at "..b.wave.id)
  end
  local fields="hp maxhp speed atkPeriod dmg kind isBoss _baseMaxHP _baseDmg"
  local t={wave=b.wave.id,before=take(e,fields),gate=copy(e.endlessBoss),
           elite=copy(e.endlessElite),tribes=copy(e.endlessTribes),poisonScale=E.poisonScale(b)}
  b.enemies={e}
  e.x=485;e.y=280
  a.x=450;a.y=280
  if id=="execute"then e.hp=e.maxhp*.15 end
  if not w and kind=="Goblin"then e.hp=8000;e.maxhp=8000;e._baseMaxHP=8000 end
  t.start=take(e,fields)
  for j=1,600 do
    b:update(1/60)
    if j==30 then t.early=take(e,fields)end
    if e.chill and not t.chill then t.chill=take(e.chill,"dur slowFrac");t.chillTick=j end
    if e.poison and not t.poison then
      t.poison=take(e.poison,"dur maxHPFrac stacks tickDmgBase timer")
      t.poisonTick=j
    end
    if not t.firstChange and (e.hp~=t.start.hp or e.maxhp~=t.start.maxhp) then
      t.firstChange=take(e,fields);t.firstTick=j
    end
    t.lowestMax=math.min(t.lowestMax or e.maxhp,e.maxhp)
    t.highestMax=math.max(t.highestMax or e.maxhp,e.maxhp)
    t.stop=j
    if e.hp<=0 or b.mode~="battle" or a.hp<=0 then break end
  end
  t.after=take(e,fields)
  t.actor=take(a,"hp maxhp _battleDamageDealt _battleTaken _battleSkillDamageDealt")
  return t
end
suites.boss_combat=function()
  local seeds=imprintSeeds()
  local results={}
  local function run(kind,w)
    local rows={}
    for _,id in ipairs({"none","majesty","chill","poison","timeless","execute"})do
      rows[id]=bossTrial(kind,w,id,seeds)
    end
    results[w and "wave"..w or kind]=rows
  end
  for _,kind in ipairs({"Goblin","Grimwolf Orc","Howl Orc","Orc Arch Shaman"})do run(kind) end
  for _,w in ipairs({100,150,200,300,350,500,1000})do run(nil,w)end
  return results
end
