-- Recreate each branch from the same pending door. Keep action order and
-- distinguish the returned reward from any currency applied by the caller.
suites.door_choices=function()
  local data={}
  for depth=1,40 do
    local w=30+10*depth
    local _,ui=field(w)
    local b=battle(w)
    b.endless.doorDepth=depth
    local offer=copy(assert(E.doorOffer(b,ui)))
    local row={offer=offer,picks=E.doorPicks(depth),choices={}}
    data[depth]=row
    for j=1,#offer.doors do
      local u=battle(w)
      u.endless=copy(b.endless)
      local after=E.chooseDoor(u,j,ui)
      local r={selected=copy(after),pending=u.endless.doorDepth,
               repeatAllowed=E.chooseDoor(u,j,ui)~=nil}
      r.body,r.gear=E.depthTribes(u,depth)
      r.encoded=u.endless.tribes and u.endless.tribes[depth]
      r.tribes=E.waveTribes(u,w+1)
      r.cards=copy(E.fateCards(u))
      r.card=copy(E.fateCard(u))
      r.fatePending=u.endless.fatePending
      row.choices[j]=r
    end
    row.invalid={}
    for i,v in ipairs({0,4,99})do
      local u=battle(w)
      u.endless=copy(b.endless)
      row.invalid[i]=copy(E.chooseDoor(u,v,ui)) or false
    end
  end
  return data
end
-- Assign the same serialized depth state used by chooseDoor to complete
-- the cross product. Some pairs may never occur for one fixed seed.
local function eliteDummy(b,kinds)
  local e={kind="Goblin",hp=500,maxhp=1000,dmg=50,side="enemy",x=480,y=280,
           speed=60,atkPeriod=1,alive=true}
  E.decorate(b,e)
  if kinds then
    local set={}
    for _,k in ipairs(kinds)do set[k]=true end
    e.endlessElite={set=set,kinds=kinds,scale=1}
  end
  local a={sym="W",distance=50,side="ally",x=450,y=280,dmg=10,hp=1000,maxhp=1000,alive=true}
  b.allies={a};b.enemies={e}
  return e,a
end
suites.tribe_effects=function()
  local out={}
  for _,body in ipairs(E.TRIBES)do
    for _,gear in ipairs(E.TRIBES)do
      local b=battle(151)
      b.endless.tribes={}
      for i=1,11 do b.endless.tribes[i]="deep|deep" end
      local id=body.."|"..gear
      b.endless.tribes[12]=id
      local e,a=eliteDummy(b)
      local t={active=E.waveTribes(b,151),raw=copy(e.endlessTribes),
               attackRate=e._aspdMul or 1,sums={},hits={}}
      out[id]=t
      for _,key in ipairs({"hp","atk","aspd","rangedTaken","meleeTaken","dotTaken","originite","healCut","healCutDur"})do
        t.sums[key]=E.traitSum(b,key)
      end
      t.hp,t.attack=E.enemyScale(b)
      t.healing0=E.healMultiplier(a)
      t.incoming=E.modifyDamageToAlly(a,e,100)
      t.healing1=E.healMultiplier(a)
      for _,key in ipairs({"directDamage","isSkill","dot","burn","bleed","indirect","reflected",
                           "poison","damageOverTime","ranged","melee","empty"})do
        local hit={};t.hits[key]=hit
        local flags=key=="empty" and {} or {[key]=true}
        for _,distance in ipairs({0,50,79,80,81,150})do
          a.distance=distance
          for _,gap in ipairs({25,150})do
            a.x=e.x-gap
            hit[#hit+1]=E.modifyDamageToEnemy(b,e,a,100,flags)
          end
        end
      end
    end
  end
  return out
end
-- Manually tag a previously decorated base enemy. These tests measure
-- post-spawn damage, death and update handlers separately from spawn stats.
local function eliteTest(kinds,hp)
  local b=battle(41)
  local e,a=eliteDummy(b,kinds)
  e.hp=hp
  local v=copy(e);v.endlessElite=nil;v.x=481
  b.enemies[2]=v
  local r={}
  r.first=E.modifyDamageToEnemy(b,e,a,300,{directDamage=true})
  r.next=E.modifyDamageToEnemy(b,e,a,300,{directDamage=true})
  r.dot=E.modifyDamageToEnemy(b,e,a,300,{dot=true})
  r.incoming=E.modifyDamageToAlly(a,e,20)
  r.again=E.modifyDamageToAlly(a,e,20)
  r.hp0=e.hp
  r.neighbor=E.modifyDamageToEnemy(b,v,a,100,{})
  r.slow=copy(a.observerSlow)
  local p=e.endlessElite and e.endlessElite.poisons
  if p then r.poison={n=#p,first=take(p[1],"dps left tick")} end
  for i=1,30 do
    E.updateEnemy(b,e,0.1)
    if i==19 or i==20 or i==30 then r["hp"..i]=e.hp end
  end
  r.attack=e.dmg
  r.rate=e._aspdMul or 1
  r.scale=e.endlessElite and e.endlessElite.scale
  r.guard=E.modifyDamageToEnemy(b,v,a,100,{})
  E.onEnemyDeath(b,e)
  r.gold=E.takeWaveGold(b);r.goldAgain=E.takeWaveGold(b)
  r.endHp=a.hp;r.children={}
  for i=3,#b.enemies do
    r.children[i-2]=take(b.enemies[i],"hp maxhp dmg kind endlessSplitChild")
  end
  return r
end
suites.elite_effects=function()
  local r={control=eliteTest(nil,500),single={},pairs={},gates={}}
  local ids=sortedKeys(E.ELITES)
  for i,key in ipairs(ids)do
    local set={}
    for _,hp in ipairs({250,499,500,501,1000})do set[tostring(hp)]=eliteTest({key},hp) end
    r.single[key]=set
    for j=i+1,#ids do
      local b=ids[j]
      r.pairs[key.."+"..b]=eliteTest({key,b},500)
    end
  end
  for _,hp in ipairs({500,501})do
    r.gates[tostring(hp)]=eliteTest({"charger","ironclad","berserk"},hp)
  end
  return r
end
suites.shade_trials=function()
  local data={}
  for _,flag in ipairs({"directDamage","dot","bleed","indirect","poison","reflected"}) do
    local b=battle(41)
    local e,a=eliteDummy(b,{"shade"})
    local stats={trials=5000,miss=0,hit=0,other=0}
    for i=1,stats.trials do
      local n=E.modifyDamageToEnemy(b,e,a,100,{[flag]=true})
      local key=n==0 and "miss" or (n==100 and "hit" or "other")
      stats[key]=stats[key]+1
    end
    data[flag]=stats
  end
  return data
end
