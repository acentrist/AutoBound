-- Detached Stage 1 formations with fixed placement and a real wave.
local formationTrial
do
local function squad(config,w,level,cache,seed,provider,arrange)
 local owners,sets=config.owners,config.sets
 local defs=module("data.awakening").units
 local spec={}
 local n=#owners
 for i,key in ipairs(owners)do
    local d=assert(defs[key])
    spec[i]={d.sym,d.grade,3,d.key}
 end
 local b,ui
 if provider then
    b,ui=provider(spec)
 else
    for i=1,n do spec[n+i]={"A","normal"}end
    b,ui=lineup(spec)
 end
 for i,owner in ipairs(owners)do
    local a=b.rosterUnits[i]
    if not provider then
       for j,u in ipairs(b.rosterUnits)do u.x=680+8*j;u.y=300 end
       local v=b.rosterUnits[n+1]
       a.x=102;a.y=225
       v.absorbLV=3*(level-2)
       resolveVictim(b,a,v)
       a.imprints={}
       for _,id in ipairs(sets[i])do
          local donor=id
          if config.shares and id=="majesty"then donor=id..config.shares[i] end
          a.imprints[#a.imprints+1]=copy(assert(cache[donor]))
       end
    end
    assert(a.absorbLV==level and A.identity(a)==owner,"Bad leveling")
    while A.eligible(a)do
       local offer=assert(A.offer(a,firstDraw))
       assert(A.choose(a,offer[1]))
       assert(A.stage(a)<=3)
    end
 end
 assert(#b.rosterUnits==n)
 for j,k in ipairs(config.gear)do
   local item=copy(assert(I.getById(k)))
   item.level=item.maxLevel
   ui._itemPurchased[j]=item
 end
 local rect=StageField.configure(b,ui)
 for j,u in ipairs(b.rosterUnits)do
   u.x,u.y=StageField.place(config.layout,j)
 end
 if arrange then arrange(b)end
 b.wave.id=w-1;b.endless.wave=w;b.endless.seed=seed or 42;b.sandboxMode=false
 local r={wave=w,seedE=b.endless.seed,level=level,allies={},events={},deaths=0,taken=0,kills=0,damage=0,elapsed=0,
          leaked=false,entered=0,total=0,peak=0,initial=b.baseHP,itemReads={}}
 r.slotCost=b:getOwnedUnitCount();r.bodies=b:getActualUnitCount()
 r.capacity=5+module("ui.upgrade").getMaxUnitBonus()
 r.inventory=_G.getItemInventoryCapacity()
 assert(r.bodies==n and r.slotCost<=r.capacity and #config.gear<=r.inventory,"Capacity exceeded")
 local actors={}
 local function onWave(x)
    r.ended=take(x,"victory waveId gold coins kills allyDeaths duration time")
 end
 b.onWaveEnd=onWave
 local function attachItems(watch)
   watch(I,"levelValue",function(item,k)
     if type(item)=="table"and item.id then addCount(r.itemReads,item.id)end
   end)
 end
 observed(attachItems,function()assert(b:beginBattle(rect,{}),"blocked")end)
 r.geometry=StageField.snapshot(b)
 r.source=E.tableWave(b,w);r.poison=E.poisonScale(b);r.hosts=copy(E.waveTribes(b,w))
 for _,u in ipairs(b.allies)do
   if u.rosterIndex and not actors[u.rosterIndex] then
     actors[u.rosterIndex]=u
     local a=take(u,"sym grade rank x y absorbLV dmg hp maxhp")
     a.stage=A.stage(u);a.id=A.identity(u);a.chosen=copy((u.awakening or {}).selected or {})
     a.imprints={}
     if provider or config.shares then a.levels={};a.traits=#(u.randomOptions or {})end
     for j,imp in ipairs(u.imprints or {})do
        local level=config.levels and config.levels[j]or 5
        if config.shares and imp.id=="majesty"then level=config.shares[u.rosterIndex]end
        assert(imp.level==level)
        a.imprints[j]=imp.id
        if a.levels then a.levels[j]=imp.level end
     end
     r.allies[u.rosterIndex]=a
   end
 end
 assert(#actors==n,"Absent actor")
 local enemies={}
 local function prepare(watch)
   attachItems(watch)
   watch(E,"noteSpawn",function(test,e)
     if test~=b then return end
     enemies[#enemies+1]=e
   end)
 end
 observed(prepare,function()
  for tick=1,12000 do
   b:update(1/60)
   r.ticks=tick
   r.elapsed=math.max(r.elapsed,b._waveTimeAcc or 0)
   r.leaked=r.leaked or b._waveEnemyBreached==true or r.initial>b.baseHP
   if r.entered==0 and #b.enemies>0 then r.entered=tick end
   while r.total<#enemies do
     r.total=r.total+1
     local e=enemies[r.total]
     r.events[r.total]={id=e.kind,clock=tick,hp=e.maxhp,dmg=e.dmg,baseHp=e._baseMaxHP,baseDmg=e._baseDmg,
        boss=e.isBoss or false,elite=copy((e.endlessElite or {}).kinds or {}),hosts=copy(e.endlessTribes or {})}
   end
   for i,e in ipairs(enemies)do
      local state=r.events[i]
      if e.hp and e.maxhp and e.maxhp>0 then
         state.low=math.min(state.low or 1,e.hp/e.maxhp)
         if e.poison and not state.poisonTick then state.poisonTick=tick end
         state.last=e.hp;state.cap=e.maxhp
      end
   end
   r.peak=math.max(r.peak,#b.allies)
   -- Several units can breach before the end event. Keep the first
   -- depleted frame and the actual result, including negative base HP.
   if b.baseHP<=0 and not r.depleted then r.depleted=tick;r.firstHP=b.baseHP end
   if r.ended or b.mode~="battle" or b.gameOver then break end
  end
 end)
 for j,u in ipairs(actors)do
    local a=r.allies[j]
    a.final=take(u,"hp maxhp alive _battleDeaths _battleKills _battleDamageDealt _battleTaken _battleHealed _battleSkillDamageDealt")
    for key,m in pairs({deaths="_battleDeaths",taken="_battleTaken",kills="_battleKills",damage="_battleDamageDealt"})do r[key]=r[key]+(u[m]or 0)end
 end
 r.over=b.gameOver or false
 r.gold=b._endlessGold;r.final=b.baseHP;r.mode=b.mode;r.live=#b.enemies;r.nextWave=b.wave.id
 return r
end
formationTrial=squad
-- Keep a full 2x2 among the trios. The treatments replace Brace with
-- Majesty and Overdrive with Poison, with all other slots unchanged.
local function plans()
 local t={}
 local function add(name,ids,front,back,gear,layout)
   local r={owners={},sets={},gear={},layout=layout or "line"}
   for k in ids:gmatch("[A-Z]%d%d")do
     local a={}
     for x in ((#r.owners==0 or not back)and front or back):gmatch("%S+")do
        a[#a+1]=x
     end
     assert(#a==5)
     r.owners[#r.owners+1]=k
     r.sets[#r.sets+1]=a
   end
   for k in (gear or ""):gmatch("%d%d")do r.gear[#r.gear+1]=k end
   t[name]=r
 end
 local team="W09 A09 M09"
 local six="W09 A09 M09 D09 H09 S09"
 local five="W09 A09 M09 D09 H09"
 local eight=six.." W10 M10"
 local base="brace ruin overdrive lifesteal revival"
 local major="majesty ruin overdrive lifesteal revival"
 local venom="brace ruin poison lifesteal revival"
 local both="majesty ruin poison lifesteal revival"
 local cheap="poison volley relentless lifesteal block"
 local anchor="majesty poison chill block revival"
 local back="poison chill volley relentless revival"
 local defense="02 06 14 31 37 44"
 local offense="01 32 34 38 44 53"
 local all="02 06 14 31 34 37 44 53"
 add("base",team,base)
 add("majesty",team,major)
 add("poison",team,venom)
 add("joint",team,both)
 add("oneAura",team,both,venom)
 add("lowGrade",team,cheap)
 add("oneAnchor",team,anchor,cheap)
 add("support",team,anchor,back)
 add("front",team,both,nil,nil,"protect")
 add("guard",team,both,nil,defense)
 add("damage",team,both,nil,offense)
 add("single","W09",both)
 add("branches","W10 A10 M10",both)
 add("five",five,both)
 add("six",six,both)
 add("eight",eight,both)
 add("full",eight,both,nil,all)
 local soulFront="majesty poison block lifesteal revival"
 local soulBack="timeless poison undying_soul relentless revival"
 add("soulTeam",eight,soulFront,soulBack,all,"protect")
 add("soulBare",eight,soulFront,soulBack,nil,"protect")
 add("soulSmall",six,soulFront,soulBack,defense,"protect")
 add("soulLight",eight,soulFront,"poison undying_soul relentless volley chill",defense,"protect")
 return t
end
suites.formations=function()
 return withGates({getEarlyBaseShieldEnabled=false,getComebackGuaranteedSpinEnabled=false,getBaseHPBonus=0,getMaxUnitBonus=3,getItemInventoryAdd=2},function()
   local cache=imprintSeeds()
   local seeds={61,83,103,127,151,181,199,227,257,283,317,349}
   local teams=plans()
   local out={teams=teams,cases={}}
   local function batch(w,level,n,list)
     for k in list:gmatch("%S+")do
       local id=("%s/%d/%d"):format(k,w,level)
       assert(not out.cases[id],"Repeated group")
       local samples={};out.cases[id]=samples
       status("formation "..id)
       for j=1,n do
         local seed=seeds[j]
         samples[j]=seeded(seed,squad,assert(teams[k]),w,level,cache,seed)
       end
     end
   end
   for _,w in ipairs({41,65,80,100,150,175,200})do
     local n=(w==100 or w==150)and 12 or 6
     batch(w,100,n,"base majesty poison joint oneAura lowGrade oneAnchor support")
   end
   for _,w in ipairs({80,100,150,175,200})do
     batch(w,100,6,"guard damage single branches front five six")
   end
   for _,w in ipairs({150,175,200})do
     batch(w,100,3,"eight full")
   end
   for _,level in ipairs({250,500})do
     batch(175,level,4,"joint guard six")
     batch(200,level,4,"joint guard six")
   end
   batch(180,200,4,"eight full soulTeam soulBare soulSmall soulLight")
   batch(200,500,6,"eight full soulTeam soulBare soulSmall soulLight")
   batch(200,1000,3,"eight full soulTeam soulLight")
   return out
 end)
end
end
