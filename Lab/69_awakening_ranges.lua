-- Proximity, mixed projectiles, guards and marks. Use the installed battle engine.
do
local function withChoice(owner,accepted,n)
 local def=module("data.awakening").units[owner]
 local spec={{def.sym,def.grade,3,def.key},{"A","normal"}}
 if n>=1 then spec[3]={"W","normal"} end
 if n>=2 then spec[4]={"H","normal"}end
 if n>=3 then spec[5]={"M","normal"}end
 local b=lineup(spec)
 local u=b.rosterUnits[1]
 for i,a in ipairs(b.rosterUnits)do a.x=880;a.y=210+15*i end
 u.x=125;u.y=305
 b.rosterUnits[2].absorbLV=84
 resolveVictim(b,u,b.rosterUnits[2])
 assert(u.absorbLV==30 and A.identity(u)==owner)
 u.imprints={}
 if u.sym=="Joker" then
   u.rank=3
   b.rosterSpawnMeta[1].rankOverride=3
   u.needsClassSelect=false
   u.pendingRank=nil
   u.classSelectTargetRank=nil
   u.classSelectBaseStats=nil
 end
 u.awakening=copy(accepted.awakening)
 for j,v in ipairs(b.rosterUnits)do v.x=175+20*j;v.y=220 end
 assert(b:beginBattle(area(),{}),"blocked actor")
 local actors={}
 for _,a in ipairs(b.allies)do if a.rosterIndex then actors[a.rosterIndex]=a end end
 assert(A.identity(actors[1])==owner and A.stage(actors[1])==1)
 return b,actors
end
local function extended(owner,key,accepted,mode)
 local crowded=mode=="surround"
 local guarded=mode=="escort"
 local b,actors=withChoice(owner,accepted,guarded and 3 or 0)
 local u=actors[1]
 local r={calls={},first={},other={},owner=owner,stage=A.stage(u),ticks=0,attacks=0,hurt=0,
         maxAllies=#b.allies,enemyTypes={}}
 for _,kind in ipairs(crowded and {"Orc War Chief","Orc Veteran","Howl Orc"}or
                      {"Orc Axe Raider","Orc Arch Shaman","Orc Berserker"})do assert(b:sandboxSpawnEnemy(kind,{}))end
 for t=1,40 do
   for _,e in ipairs(b.enemies)do e.hp=40000;e.maxhp=e.hp;e._baseMaxHP=e.hp end
   b:update(1/60)
 end
 for j,a in ipairs(actors)do
   a.x=425+({0,26,-20,-7})[j];a.y=250+({0,0,0,15})[j]
   a.maxhp=5000;a.hp=j==1 and 4400 or 1300;a._baseMaxHP=a.maxhp
 end
 for i,e in ipairs(b.enemies)do
   r.enemyTypes[i]=e.kind
   e.x=(crowded and 438 or 536)+10*(i%3);e.y=250+(i-2)*6
   e.hp=8000;e.maxhp=e.hp;e._baseMaxHP=e.hp
   if e.kind=="Goblin"then e.x=825;e.y=320 end
 end
 local function install(watch)
   for _,name in ipairs({"has","level","param","value"})do
     watch(A,name,function(who,id,k)
       if id==key then
         if who==u then
           addCount(r.calls,name)
           if not r.first[name]then r.first[name]=r.ticks end
         else addCount(r.other,name)end
       end
     end)
   end
 end
 observed(install,function()
  for i=1,900 do
    local dmg,hp=u._battleDamageDealt,u.hp
    r.ticks=i
    b:update(1/60)
    if u._battleDamageDealt>dmg then r.attacks=r.attacks+1 end
    if u.hp<hp then r.hurt=r.hurt+1 end
    r.maxAllies=math.max(r.maxAllies,#b.allies)
    if b.mode~="battle"or b.gameOver then break end
  end
 end)
 r.endHP=u.hp
 return r
end
suites.awakening_ranges=function()
 local out={}
 for _,owner in ipairs(sortedKeys(module("data.awakening").units))do
   status("range test "..owner)
   local rows={};out[owner]=rows
   eachChoice(owner,function(key,u)
     local row={};rows[key]=row
     for _,mode in ipairs({"range","surround","escort"})do
       row[mode]=extended(owner,key,u,mode)
     end
   end)
 end
 return out
end
end
