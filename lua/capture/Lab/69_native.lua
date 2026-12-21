do
-- Follow each selected skill beyond runtime(). Placement and HP are fixed
-- every update. Measurements are observed dispatches on this timeline.
local executionKeys={}
for key in ("A19 A20 A21 A26 D20 D22 D27 H16 H18 H23 H24 H25 M32 M33 M34 M35 S17 S26 W19 W23 W27 W30"):gmatch("%S+")do executionKeys[key]=true end
local function execution(owner,key,v,active)
 local mirror=(key=="M33"or key=="M34")
 local b,a=preparedAwakening(owner,key,v,active,mirror and 4 or 3)
 local u=a[1]
 local p=module("game.projectiles")
 for i=1,8 do assert(b:sandboxSpawnEnemy("Orc Veteran",{}))end
 local idx,first,times={},{},{}
 local z={damage=0,hits=0,firstDamage=0,firstTarget=0,targets=0,heals=0,healing=0,firstBurst=0,burstHits=0}
 local r={owner=owner,skill=u.skill.kind,first=first,events=times,outcomes=z,hits={},heals={},
          level=A.level(u,key),stage=A.stage(u)}
 local t=0
 local function count(label)
    if not first[label]then first[label]=t end
    addCount(times,label)
 end
 local function install(set)
    set(A,"skillBegin",function(x)
       if x==u then count("cast")end
    end)
    set(A,"afterDamage",function(field,who,target,n,opts)
       if who~=u or (opts.basicAttack and not(key=="S26"and U.lance_extension.extended(u)))then return end
       local id=idx[target]or 0
       count("hit")
       if z.hits==0 then z.firstTarget=id;z.firstDamage=n end
       if t==first.hit then z.firstBurst=z.firstBurst+n;z.burstHits=z.burstHits+1 end
       r.hits[#r.hits+1]={tick=t,id=id,amount=n,basic=not not opts.basicAttack}
       z.hits=z.hits+1;z.damage=z.damage+n
    end)
    set(A,"nativeHeal",function(field,who,recipient,n)
       if who==u then
          count("heal");z.heals=z.heals+1;z.healing=z.healing+n
          r.heals[#r.heals+1]={tick=t,id=recipient.rosterIndex,amount=n}
       end
    end)
    set(U.rupturing_descent,"reaches",function(field,who,x,y,radius)
       if key=="D27"then
          count("reaches")
          if not z.openingRadius then z.openingRadius=radius end
          z.maxRadius=math.max(z.maxRadius or 0,radius)
       end
    end)
    set(p.arrow_rain,"launch",function(field,who,list,n,metric,limit,params)
       if who==u then
          count("shower")
          z.released=#list;z.baseTargets=limit;z.fall=params.fall;z.gap=params.gap
       end
    end)
    set(U.spell_echo,"charge",function(field,who,ally)
       if who==u then count("charge");z.copies=(z.copies or 0)+1 end
    end)
    set(U.call_of_the_dead,"begin",function(field,who,fill)
       if who==u then count("refill");z.requested=#fill end
    end)
 end
 local function run()
   z.cooldown=u.skill.cd or 0
   for i,x in ipairs(a)do
      x.hp=5000;x.maxhp=5000;x._baseMaxHP=5000;x._awakening.startHP=5000;x.dmg=100
   end
   if mirror then
      -- Give the two legal attack casters equal readiness. Test the actual
      -- cooldown threshold before any other unit can start its animation.
      z.slots=U.spell_echo.remainingSlots(b,u);z.copies=0;z.ratio=0
      local sk=u.skill
      sk.ready=false;sk.state="idle";sk.active=false;sk.echoCast=nil
      sk.cdT=key=="M34"and 7.95 or 8.95
      for i=1,12 do
         t=i
         U.spell_echo.updateCast(b,u,.1,function()return true end)
         if i==1 then z.beganOnFirstUpdate=not not sk.echoCast;z.firstMeter=sk.cdT end
         if sk.echoCast then break end
      end
      for _,other in ipairs(a)do
         local orb=other._spellEchoOrb
         if orb and orb.owner==u then z.ratio=orb.ratio end
      end
      r.updates=t
      return r
   end
   local duration=520
   for i=1,duration do
      t=i
      for j,x in ipairs(a)do
         x.x=380-j*9;x.y=240
         x.hp=(key=="W19"or key=="H23"or key=="M32")and 5000-j*850 or 5000
      end
      for j,e in ipairs(b.enemies)do
         e.x=380+j*6;e.y=240;e.hp=30000+j*500;e.maxhp=50000;e._baseMaxHP=50000;e.dmg=30
         -- Isolate the cast from enemy interruptions and sword consumption.
         idx[e]=j;e.stunT=1
      end
      if key=="H23" and not z.stored then
         -- Supply the same recorded damage in both arms after the charge.
         for _,m in ipairs(b._moonlitMemories or{})do
            if m.owner==u and m.state=="memory"then
               m.stored=math.min(300,m.cap);z.stored=m.stored
            end
         end
      end
      if i==48 and key~="M35"then
         u.skill.ready=true;u.skill.cdT=u.skill.cd
         if key=="H18"then U.victory_signal.forceCharge(u);z.charge=u.skill.victoryCharge end
         if key=="W27"then u.skill.flashCharge=100 end
         if key=="A26"then for _,e in ipairs(b.enemies)do e.hp=2500 end end
      end
      if key=="M35"and i==110 then
         -- Supply vacant slots and a completed first cast for the refill gate.
         u._deadSlots={};u.skill.calledOnce=true;u.skill.ready=false
         u.skill.cdT=6.95;u.skill.deadCall=nil;u.skill.state="idle";u.skill.active=false
         first.refill=nil;times.refill=nil;z.requested=0
      end
      b:update(1/60)
      if i==123 and key=="M35"then
         z.refilledBy123=first.refill~=nil;z.meterAt123=u.skill.cdT
      end
      if key=="M35"and i>=205 then break end
      if key=="H24"or key=="D20"then
         for _,e in ipairs(b.enemies)do
            if e._shrinkRay and e._shrinkRay.source==u and not z.duration then z.duration=e._shrinkRay.dur end
            if e._bramblePrison and e._bramblePrison.owner==u and not z.cage then z.cage=e._bramblePrison.maxhp end
         end
      end
      if key=="W19"and b._guardianOathPools and #b._guardianOathPools>0 and not z.members then
         local pool=b._guardianOathPools[1];z.shared=pool.max;z.members=#pool.members
      end
      if key=="W30"then z.swords=math.max(z.swords or 0,#(b._guardianSwords or{}))end
      if key=="H18"and u._victorySignalBuffs and u._victorySignalBuffs[u]then
         z.aspd=u._victorySignalBuffs[u].aspd
      end

      if b.gameOver or b.mode~="battle"then break end
   end
   r.updates=t
   local seen={}
   for _,hit in ipairs(r.hits)do
      if not seen[hit.id]then seen[hit.id]=true;z.targets=z.targets+1 end
   end
   return r
 end
 return observed(install,run)
end
suites.awakening_delivery=function()
 local rows={}
 for _,o in ipairs(sortedKeys(module("data.awakening").units))do
    eachChoice(o,function(key,v)
       if not executionKeys[key]then return end
       assert(not rows[key],"Multiple delivery owners for "..key)
       local pair={};rows[key]=pair
       for _,label in ipairs({"control","selected"})do
          pair[label]=seeded(781,execution,o,key,v,label=="selected")
       end
    end)
 end
 return rows
end

-- Five launched arrows do not imply five hits. Reset model positions and
-- hit points until launch. Allow the nearby enemies to move in the released
-- arm, including while the projectiles are in flight. The fixed comparison
-- continues to reset them every tick, even during knockback.
local function rain(owner,key,v,active,n,immune,shift,free)
 local b,a=preparedAwakening(owner,key,v,active,3)
 local u=a[1]
 local p=module("game.projectiles")
 for j=1,8 do assert(b:sandboxSpawnEnemy("Orc Veteran",{}))end
 local t=0
 local idx={}
 local record={launched=0,arrows={},calls={},hits={},sum=0,retarget=0,free=free,immune=immune,
               spacing=shift,inside=n,owner=owner,level=A.level(u,key),stage=A.stage(u)}
 local arrow
 local function setup(set)
   set(A,"skillBegin",function(who)if who==u and not record.started then record.started=t end end)
   set(p.arrow_rain,"launch",function(field,who,list,n,metric,cap,params)
      if who~=u then return end
      assert(record.launched==0);record.cast=t;record.launched=#list;record.cap=cap
      record.fall=params.fall;record.gap=params.gap
   end)
   set(p.arrow_rain,"update",function(field,q)
      if type(q)=="table" and q.owner==u then arrow=q end
   end)
   set(U.arrow_rain,"retarget",function()record.retarget=record.retarget+1 end)
   set(U.arrow_rain,"hit",function(...)record.calls[#record.calls+1]=t end)
   set(A,"afterDamage",function(field,who,target,amount,opts)
      if who==u and opts.battleSkillDamage then
         record.hits[#record.hits+1]={at=t,damage=amount,target=idx[target]}
         record.sum=record.sum+amount
      end
   end)
 end
 return observed(setup,function()
    for i=1,410 do
      t=i
      for j,x in ipairs(a)do
         x.x=380-j*9;x.y=240;x.hp=5000;x.maxhp=5000;x._baseMaxHP=5000;x.dmg=100
      end
      for j,e in ipairs(b.enemies)do
         if j>n or not free or not arrow then
            e.x=j>n and 940 or 380+j*shift;e.y=240;e.hp=30000+j*500
         end
         e.maxhp=50000;e._baseMaxHP=50000;e.dmg=30
         idx[e]=j
         e.knockbackImmune=immune
         if not arrow then e.stunT=1 else e.stunT=0 end
      end
      -- Hold readiness until the first cast. Stop suppressing enemy
      -- actions on the tick after the projectile starts updating.
      if i>=48 and not record.started then u.skill.ready=true;u.skill.cdT=u.skill.cd end
      b:update(1/60)
      if arrow and arrow.arrows then
         for j,o in ipairs(arrow.arrows)do
            local x=record.arrows[j]or{initial=idx[o.target],index=o.index,startX=o.target and o.target.x}
            record.arrows[j]=x
            if o.aimed and not x.aim then x.aim=i end
            if o.landed and not x.land then
               x.land=i;x.target=idx[o.target];x.struck=not not o.struck
               x.lost=not not o.lost;x.air=not not o.bloom
               if o.target then x.hp=o.target.hp;x.endX=o.target.x;x.knocked=o.target._kb~=nil end
            end
         end
         if arrow.finished then break end
      end
      if b.mode~="battle"or b.gameOver then break end
    end
    record.elapsed=t
    return record
 end)
end
suites.arrow_rain=function()
 local rows={}
 eachChoice("A07",function(key,v)
    if key~="A20" then return end
    for _,n in ipairs({1,3,9})do
       for _,immune in ipairs({false,true})do
          for _,dx in ipairs({6,18})do
             for _,free in ipairs({false,true})do
                local label=n.."/"..tostring(immune).."/"..dx.."/"..(free and "released" or "fixed")
                local pair={};rows[label]=pair
                for _,mode in ipairs({"control","selected"})do
                   pair[mode]=seeded(781,rain,"A07",key,v,mode=="selected",n,immune,dx,free)
                end
             end
          end
       end
    end
 end)
 return rows
end
end
