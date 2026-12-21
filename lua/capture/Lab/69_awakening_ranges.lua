-- Proximity, mixed projectiles, guards and marks. Use the installed battle engine.
local function withChoice(owner,accepted,n,expectedStage)
 local def=module("data.awakening").units[owner]
 local spec={{def.sym,def.grade,3,def.key},{"A","normal"}}
 if n>=1 then spec[3]={"W","normal"} end
 if n>=2 then spec[4]={"H","normal"}end
 if n>=3 then spec[5]={"M","normal"}end
 if n==4 then
    -- Spell Echo needs two allies with active attack skills.
    for j,id in ipairs({"A01","W02"})do
       local helper=module("data.awakening").units[id]
       spec[2+j]={helper.sym,helper.grade,3,helper.key}
    end
 end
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
 assert(A.identity(actors[1])==owner and A.stage(actors[1])==(expectedStage or 1))
 return b,actors
end
do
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

-- Mechanic probes at the same owner, stage offset and geometry. The control
-- has an empty awakening after battle setup. Keep all other stats equal.
local function isolatedEffect(owner,key,accepted,enabled)
 local b,a=withChoice(owner,accepted,2)
 local u,helper,other=a[1],a[2],a[3]
 if not enabled then u.awakening=nil end
 for j=1,3 do assert(b:sandboxSpawnEnemy("Orc Veteran",{}))end
 for i=1,40 do b:update(1/60)end
 for j,actor in ipairs(a)do
    actor.x=({430,414,451})[j];actor.y=250
    actor.maxhp=5000;actor.hp=j==1 and 4400 or 1300;actor._baseMaxHP=actor.maxhp
 end
 local e=assert(b.enemies[1])
 for j,v in ipairs(b.enemies)do
   v.x=565+j*5;v.y=250;v.hp=10000;v.maxhp=10000
 end
 local r={measurements={},reads={},hit=A.has(u,key)==true,actor=A.identity(u),dmg=u.dmg}
 local m=r.measurements
 local action
 local function inspect(watch)
   for _,name in ipairs({"has","param","level","value"})do
      watch(A,name,function(who,id)
        if who==u and id==key then addCount(r.reads,action.."/"..name)end
      end)
   end
 end
 local function distance(x)
    e.x=u.x+x
    local opts={basicAttack=true}
    m["basic_"..x]=A.beforeDamage(b,u,e,100,opts)
 end
 local function probes()
    action="basic"
    for _,n in ipairs({30,45,46,99,100,135})do distance(n)end
    if key=="A02"or key=="A01"then
       local ax,ay=A.groundPoint(u,b)
       local tx,ty=A.groundPoint(e,b)
       r.ground={ax=ax,ay=ay,tx=tx,ty=ty}
       local oldX,oldY=e.x,e.y
       for _,d in ipairs({44.99,45,45.01,99.99,100,100.01})do
          e.x=oldX+ax+d-tx;e.y=oldY+ay-ty
          local x,y=A.groundPoint(e,b)
          m["d_"..d]=math.sqrt((x-ax)^2+(y-ay)^2)
          m["ground_"..d]=A.beforeDamage(b,u,e,100,{basicAttack=true})
          e.x=oldX+ax-tx;e.y=oldY+ay+d-ty
          m["vertical_"..d]=A.beforeDamage(b,u,e,100,{basicAttack=true})
       end
       e.x=oldX;e.y=oldY
     end
     m.pierce=A.defensePierce(b,u,{basicAttack=true})
    m.effective=A.pierceDefense(b,u,{basicAttack=true},100,50)
    m.passive=A.statusDuration(b,u,"stun",1,e)
    m.silence=A.statusDuration(b,u,"silence",1,e)
    m.trap=A.statusDuration(b,u,"root",1,e)
    for i,v in ipairs(a)do
       action="defense"..i
       local function hit(opts)return A.damageReduction(b,v,e,opts)end
       m["projectile"..i]=hit({projectile={x=565,y=250,vx=-100,vy=0,source=e},basicAttack=true})
       m["skill"..i]=hit({skillDamage=true,skillAttack=true,battleSkillDamage=true})
       m["area"..i]=hit({areaDamage=true,battleSkillDamage=true})
       m["poison"..i]=hit({poison=true,dot=true,dotKind="poison"})
       m["slow"..i]=A.slowRelief(v)
       m["stun"..i]=A.statusDuration(b,v,"stun",1,e)
    end
    action="casting"
    e.casting=true;e._casting=true;e.isCasting=true;e.usingSkill=true
    e.skill={active=true,casting=true}
    m.casting=A.beforeDamage(b,u,e,100,{basicAttack=true})
    action="special"
    if key=="H12"then
       helper._victorySignalBuffs={[u]={t=6,unit=u,owner=u}}
       m.protected=A.damageReduction(b,helper,e,{areaDamage=true,battleSkillDamage=true})
    elseif key=="H19"then
       helper.stunT=3;other.stunT=3
       A.cleanseSignal(b,u)
       m.cleansed=(helper.stunT==0 and 1 or 0)+(other.stunT==0 and 1 or 0)
    elseif key=="M14"then
       A.nativeHeal(b,u,u,800,{skill={maxTargets=3}})
       m.shared=helper.hp+other.hp-2600
    elseif key=="M10"then
       A.skillBegin(u)
       m.spell=A.beforeDamage(b,u,e,100,{battleSkillDamage=true,skillDamage=true,skillAttack=true})
    elseif key=="S25"then
       m.spear=A.skillBonus(u,e,{skillDamage=true,awakeningExtraSpear=true,battleSkillDamage=true})
    elseif key=="A27"then
       A.snipeKill(u);A.snipeKill(u)
       m.charge=u._awakening and u._awakening.a27 or 0
       A.basicStart(b,u,e);A.basicRelease(b,u)
       m.released=u._awakening and u._awakening.action and u._awakening.action.a27 or 0
       m.remaining=u._awakening and u._awakening.a27 or 0
    elseif key=="H20"then
       e.alive=false;e.hp=0
       local seq={target=e,awakeningKilled=true,owner=u,step=1,stabs={},hits=1,t=0}
       local function valid(target)return target~=e end
       local function reach()return 5 end
       m.stab=0
       for _,enemy in ipairs(b.enemies)do enemy.x=440;enemy.y=250 end
       u.skill=copy(u.skill);u.skill.flurryCast=seq
       U.nightmare_flurry.stab(b,u,seq,2,100,valid,reach,function(target,amount)
          assert(target~=e)
          m.stab=amount
       end)
       m.transferred=seq.awakeningTransferred and 1 or 0
    elseif key=="J13"or key=="J14"then
       for j=2,3 do a[j].skill={kind="RuinTremor",cd=5,cdT=1,ready=false,maxTargets=3}end
       local pet={owner=u,ferretCourier=true,ferretMoveSpeed=100,ferretCourierTargets={helper},
                  ferretMaxDeliveries=1,ferretCooldownReduction=2}
       A.courier(b,pet)
       m.speed=pet.ferretMoveSpeed;m.capacity=pet.ferretMaxDeliveries;m.extra=0
       for i,target in ipairs(pet.ferretCourierTargets)do
          A.deliver(b,pet,target,function(who,cooldown)
            if who==helper then m.original=cooldown else m.extra=cooldown end
          end)
       end
    elseif key=="J11"then
       m.fallback=0
       b._awakeningDamage=function(enemy,amount) m.fallback=amount/u.dmg end
       A.charmFallback(b,u,function()return true end,function()end)
    elseif key=="J12"or key=="W25"or key=="H22"then
       -- Read requested values at the outgoing dispatch point. This does
       -- not measure final HP loss or any later resistance.
       local toDamage,toShield=A.extra,A.shield
       m.sent=0;m.shields=0
       A.extra=function(field,who,target,amount)m.sent=m.sent+amount/u.dmg end
       A.shield=function(field,who,origin,amount)m.shields=m.shields+amount end
       local ok,err=pcall(function()
          if key=="J12"then
             A.charm(b,u,e,true,{});A.charm(b,u,e,false,{})
          elseif key=="W25"then
             for _,enemy in ipairs(b.enemies)do enemy.x=440;enemy.y=250 end
             local opts={}
             A.nativeShieldBreak(b,u,e,"RuinTremor",123,opts,opts)
          else
             U.moonlit_memory.heal(b,{stored=1000,owner=u,heals={
               {ally=helper,split=.5,amount=100},{ally=other,split=.5,amount=100}}})
          end
       end)
       A.shield=toShield;A.extra=toDamage
       if not ok then error(err)end
    end
    action="params"
    m.range=A.basicRange(b,u,e,100,{})
    m.enemyRange=A.basicRange(b,e,u,100,{})
    m.period=A.attackPeriod(b,u,1)
    m.allySpeed=A.speed(b,u,1)
    m.rivalSpeed=A.speed(b,e,1)
    m.rivalAttack=A.attackSpeedMultiplier(b,e,1)
    m.healSingle=A.healMultiplier(u,1)
    m.heals=A.healCapacity(u,3)
    m.cost=A.nativeCost(u,100)
    m.healDouble=A.healMultiplier(u,2)
    if key=="M19" or key=="M20"or key=="M22" or key=="M23" or key=="M24" or key=="M31" or key=="M35"then
       action="summon"
       local function pet(x)
          local v={hp=100,maxhp=100,_baseMaxHP=100,sym="W",grade="normal",rank=1,x=x,y=250,lane=1,alive=true,
                   isSummon=true,side="ally",master=u,dmg=10,speed=50}
          A.summon(b,u,v)
          return v
       end
       local first=pet(480)
       m.familiar=A.speed(b,first,1)
       m.guard=A.damageReduction(b,first,e,{basicAttack=true})
       m.firstShield=A.shieldCapacity(b,first)
       first.hp=0;first._awakening.combatHurt=true
       A.onDeath(b,first)
       local second=pet(256)
       m.summonX=second.x
       m.shield=A.shieldCapacity(b,second)
       local third=pet(256)
       m.thirdX=third.x
       m.thirdShield=A.shieldCapacity(b,third)
    end
    action="isolated"
    helper.x=815;other.x=845
    m.isolated=A.damageReduction(b,u,e,{aoe=true,skillDamage=true,areaDamage=true})
 end
 observed(inspect,probes)
 return r
end
suites.awakening_effects=function()
 local out={}
 for _,owner in ipairs(sortedKeys(module("data.awakening").units))do
   status("paired effect "..owner)
   local tests={};out[owner]=tests
   eachChoice(owner,function(key,v)
     local cases={};tests[key]=cases
     for _,condition in ipairs({"control","selected"})do
       cases[condition]=isolatedEffect(owner,key,v,condition=="selected")
     end
   end)
 end
 return out
end
end
