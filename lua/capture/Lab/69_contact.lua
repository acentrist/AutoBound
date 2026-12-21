-- Matched pre-skill controls, synthesized contact and real effect handlers.
-- This test uses empty selections on the admitted actor only. Check J15 as
-- soon as the owner is bound, before its opening shield. For every other
-- effect prepare() provides an upper bound on the time of removal.
local function preparedAwakening(owner,key,v,active,n)
 local b,a
 local fired=0
 local function watch(set)
    local function mark(x)
       if A.level(x,key)~=1 or fired>0 then return end
       fired=fired+1
       if not active then
          local c=copy(x.awakening)
          c.selected={}
          c.levels={}
          x.awakening=c
          x._awakeningRuntime=nil
       end
    end
    set(A,"has",function(x,id)
       if id==key and type(x)=="table"and x._awakeningBattle and x.rosterIndex==1 then mark(x) end
    end)
    set(A,"prepare",mark)
 end
 observed(watch,function()b,a=withChoice(owner,v,n or 2,active and 1 or 0)end)
 local u=a[1]
 assert(fired==1 and A.level(u,key)==(active and 1 or 0) and A.has(u,key)==active)
 return b,a
end
do
-- For these abilities, inspect the first response with native projectile and
-- skill callbacks. Maintain the formation each tick and fix attack power at
-- 100. Supplying a ready cooldown tests delivery, not time to acquire a cast.
local replayKeys={S12=true,A23=true,D19=true,H17=true,M27=true,M28=true}
local function nativeCast(owner,key,v,active,diagonal)
 local b,a=preparedAwakening(owner,key,v,active)
 local u=a[1]
 local projectiles=module("game.projectiles")
 for i=1,6 do assert(b:sandboxSpawnEnemy("Orc Veteran",{}))end
 local tick=0
 local r={first={},observed={},outcomes={}}
 local z=r.outcomes
 local function count(label)
    if not r.first[label]then r.first[label]=tick end
    addCount(r.observed,label)
 end
 local function install(set)
    set(A,"skillBegin",function(x)if x==u then count("cast")end end)
    set(A,"basicRelease",function(_,x)if x==u then count("basicRelease")end end)
    set(A,"afterDamage",function(field,who,target,n,opts)
       if who~=u or opts.basicAttack then return end
       count(opts.awakeningGlacialSecond and "second"or "primary")
    end)
    set(A,"extra",function(field,who,target,n)
       if who~=u then return end
       if key=="S12" and r.first.cast then return end
       count("extra")
       if r.observed.extra==1 then z.firstRequest=n end
       z.extraRequested=z.extraRequested+n
    end)
    set(A,"summon",function(field,who,pet)
       if who==u and pet.isFireSpirit then
          count("spirit");z.maxHP=pet.maxhp
       end
    end)
    set(projectiles.flame_descent,"launch",function(field,who,pet,target,n)
       if who==u then
          count("fireball");z.fireball=n
       end
    end)
    set(U.hollow_arrow,"strike",function(field,arrow,target)
       if arrow.owner==u then count("strike")end
    end)
 end
 local function run()
   for j,x in ipairs(a)do
      x.maxhp=5000;x.hp=5000;x._baseMaxHP=5000;x.dmg=100;x._awakening.startHP=5000
   end
   z.extraRequested=0;z.fireball=0;z.firstRequest=0
   for i=1,(key=="S12"and 330 or 1150)do
      tick=i
      for j,x in ipairs(a)do x.x=400-j*12;x.y=240;x.hp=5000 end
      for j,e in ipairs(b.enemies)do
         if key=="S12"then
            e.x=410+j*(diagonal and 4 or 2)
            e.y=diagonal and 220+j*5 or 240
         else e.x=423+j*10;e.y=240 end
         e.hp=50000;e.maxhp=50000;e._baseMaxHP=50000;e.dmg=1
         if key=="H17"then e.knockbackImmune=true end
      end
      if i>10 and i<140 and (key=="H17"or key=="A23")then u.skill.ready=true;u.skill.cdT=u.skill.cd end
      b:update(1/60)
      if key=="D19" and r.first.second or (key=="M27"or key=="M28") and r.first.spirit
          or key=="H17"and r.first.extra or key=="A23"and r.first.strike and i>=r.first.strike+80 then break end
      if b.gameOver or b.mode~="battle"then break end
   end
   r.updates=tick
   if key=="D19"then z.delay=assert(r.first.second)-assert(r.first.primary)end
   if key=="A23"then z.strikes=r.observed.strike or 0 end
   return r
 end
 return observed(install,run)
end
local function numeric(out,s,prefix,n)
 if type(s)~="table"then return end
 for k,v in pairs(s)do
    if type(k)=="number" or type(k)=="string" and k:match("^[_%a][_%w]*$") and #k<=64 then
       local label=prefix.."."..k
       if type(v)=="number" and v<1e20 and v> -1e20 or type(v)=="boolean"then
          out[label]=v
       elseif type(v)=="table" and n>0 then numeric(out,v,label,n-1)end
    end
 end
end
local function scene(owner,key,v,active)
 local b,a=preparedAwakening(owner,key,v,active)
 local u,m,d=a[1],a[2],a[3]
 local vals,read={},{}
 local response={reads=read,values=vals,runtime={},actor=A.identity(u),stage=A.stage(u),
                 level=A.level(u,key),has=A.has(u,key),skill=(u.skill or {}).kind}
 numeric(response.runtime,A.runtime(u),"runtime",3)
 vals.originalShield=A.shieldCapacity(b,m)+A.shieldCapacity(b,d)
 for j=1,4 do assert(b:sandboxSpawnEnemy("Orc Veteran",{}))end
 for i=1,40 do b:update(1/60)end
 local e=assert(b.enemies[1])
 for j,x in ipairs(a)do
   x.x=415-(j-1)*18;x.y=230;x.hp=5000;x.maxhp=5000;x._baseMaxHP=5000
   x.alive=true;x.side="ally";x.lane=1;x.dmg=100;x._awakening.startHP=x.maxhp
 end
 for j,x in ipairs(b.enemies)do
   x.x=425+j*7;x.y=230;x.hp=3000;x.maxhp=10000;x._baseMaxHP=10000
   x.alive=true;x.side="enemy";x.lane=1;x.dmg=100
 end
 local what="init"
 local function setup(watch)
   for _,k in ipairs({"has","param","level","value"})do
     watch(A,k,function(x,id)
        if x==u and id==key then addCount(read,what.."/"..k)end
     end)
   end
 end
 local function run()
   local p={basicAttack=true,attackDamage=true,directDamage=true}
   local o={skillDamage=true,skillAttack=true,battleSkillDamage=true,directDamage=true}
   local sent=0
   b._awakeningDamage=function(t,n)sent=sent+n;return n end
   local function props(k)
      what=k
      vals[k.."Hit"]=A.beforeDamage(b,u,e,100,copy(p))
      vals[k.."Spell"]=A.beforeDamage(b,u,e,100,copy(o))
      vals[k.."Skill"]=A.skillBonus(u,e,copy(o))
      vals[k.."Team"]=A.beforeDamage(b,m,e,100,copy(p))
      vals[k.."Received"]=A.damageReduction(b,u,e,copy(p))
      vals[k.."Nearby"]=A.damageReduction(b,m,e,copy(p))
      vals[k.."Guard"]=A.shieldCapacity(b,m)
      vals[k.."Personal"]=A.shieldCapacity(b,u)
      vals[k.."Advance"]=A.speed(b,m,1)
      vals[k.."Slow"]=A.speed(b,e,1)
      vals[k.."SlowAttack"]=A.attackSpeedMultiplier(b,e,1)
      vals[k.."Ranged"]=A.basicRange(b,e,u,100,{})
   end
   props("near")
   e.target=u;e.attackTarget=u;e._target=u;e.attacking=true;e.targetUnit=u
   u.target=e;u.attackTarget=e;u.attacking=true
   m.target=e;m.attackTarget=e;m.attacking=true
   e.distance=140;e.role="archer";e.ranged=true;e.isRanged=true;e.originalMelee=false
   m.hp=1500;d.hp=1600
   u.moving=true;u.isMoving=true;u.move=true;u.vx=90
   e._awakening.originalMelee=false
   e._awakening.originalTypeBound=true
   props("engaged")
   what="hurt"
   A.onHurt(b,u,e,100,{directDamage=true,basicAttack=true,projectile={source=e,x=445,vx=-100}})
   vals.reflected=sent
   props("afterHurt")
   what="release"
   A.basicStart(b,m,e);A.basicRelease(b,m)
   A.basicStart(b,u,e);A.basicRelease(b,u)
   props("release")
   for i=1,6 do
      what="series"
      local opts=copy(p)
      vals["series"..i]=A.beforeDamage(b,u,e,100,opts)
      A.afterDamage(b,u,e,100,opts)
      A.basicStart(b,u,e);A.basicRelease(b,u)
   end
   props("series")
   for j=2,#b.enemies do b.enemies[j].x=930 end
   m.x=60;d.x=88
   props("alone")
   what="last"
   e.hp=2999
   props("below")
   what="aloneRelease"
   A.basicStart(b,u,e);A.basicRelease(b,u)
   vals.aloneRelease=A.beforeDamage(b,u,e,100,copy(p))
   for j,v in ipairs(b.enemies)do v.x=425+j*7 end
   m.x=399;d.x=389
   what="counter"
   e.anim={name="attack",frame=1};u.anim={name="attack",frame=1};m.anim={name="attack",frame=1}
   A.observeTarget(b,e,u);A.observeTarget(b,m,e);A.observeTarget(b,u,e)
   A.basicStart(b,e,u);A.basicRelease(b,e)
   e._awakening.moving=false;e.pendingTarget=u;e._lastAttackTarget=u
   u._awakening.moving=true;u._awakening.groundMoving=true
   vals.movingGuard=A.damageReduction(b,u,e,copy(p))
   u._awakening.moving=false;u._awakening.groundMoving=false
   u.pendingTarget=e;u._lastAttackTarget=e
   m.pendingTarget=e;m._lastAttackTarget=e
   vals.rivalRange=A.basicRange(b,e,u,140,{})
   vals.rivalSpeed=A.attackSpeedMultiplier(b,e,1)
   e.shotPending={target=u}
   u.shotPending={target=e}
   vals.aimRange=A.basicRange(b,e,u,140,{})
   vals.counter=A.beforeDamage(b,u,e,100,copy(p))
   vals.scale=A.skillScale(u)
   vals.triggerDistance=A.skillMetric(u,e,(u.x-e.x)^2,true)
   vals.directGuard=A.damageReduction(b,u,e,{basicAttack=true,awakeningPreDefenseDamage=500})
   vals.smallGuard=A.damageReduction(b,u,e,{basicAttack=true,awakeningPreDefenseDamage=499})
   vals.charged=A.damageReduction(b,u,e,{skillDamage=true,awakeningPreDefenseDamage=750})
   vals.castMetric=A.skillMetric(u,e,(u.x-e.x)^2)
   u.shotPending=nil;e.shotPending=nil
   -- skillMetric consumes squared distance. Supply a lateral offset of 50 too.
   if key=="D14"then
      local old=e.x
      for _,v in ipairs({15,45,105,135})do
         e.x=u.x+v
         u.facing=1;u._attackFacing=1
         vals["squared"..v]=A.skillMetric(u,e,v*v,true)
         vals["native"..v]=A.skillMetric(u,e,v*v)
         vals["angled"..v]=A.skillMetric(u,e,v*v+2500,true)
      end
      e.x=old
   end
   what="targeted"
   sent=0
   local function cast()
      local c={target=e,success=true,hits={[e]=true},extras={},directTotals={},nativePerTarget=100,contains=function()return true end,
               capacity=1,multiShot=true,owner=u,at=0,projectiles={}}
      u._awakening.cast=c
      return c
   end
   if key=="W04"or key=="W11"or key=="S12"or key=="W13"then
      local ax,ay=A.groundPoint(u,b)
      for i,x in ipairs(b.enemies)do
         local tx,ty=A.groundPoint(x,b)
         vals["pos"..i]=math.sqrt((tx-ax)^2+(ty-ay)^2)
         x.x=x.x-tx+ax+12+(i%2)*2
         x.y=x.y-ty+ay+(i-1)*3
      end
      local mx,my=A.groundPoint(m,b)
      m.x=m.x-mx+ax-15;m.y=m.y-my+ay
      d.x=50
      u.facing=1;u._attackFacing=1
      A.basicStart(b,u,e);A.basicRelease(b,u)
      vals.tightHit=A.beforeDamage(b,u,e,100,copy(p))
      vals.tightGuard=A.damageReduction(b,u,e,copy(p))
      if key=="W04"or key=="W11"then
         for i=3,#b.enemies do b.enemies[i].x=890 end
         local x=b.enemies[2]
         local ax,ay=A.groundPoint(u,b)
         for _,range in ipairs({39.99,40,40.01,45,45.01})do
            local tx,ty=A.groundPoint(x,b)
            x.x=x.x+ax+range-tx;x.y=x.y+ay-ty
            A.basicStart(b,u,e);A.basicRelease(b,u)
            vals["guardAt"..range]=A.damageReduction(b,u,e,copy(p))
            vals["hitAt"..range]=A.beforeDamage(b,u,e,100,copy(p))
         end
      end
      sent=0
   end
   if key=="A24"then
      m.alive=true;m.dying=false;m.hp=1;m._salvationUsed=nil;m._salvation=nil
      vals.intercept=not not U.salvation_arrow.intercept(b,m,function()return true end)
      vals.pending=m._salvation~=nil
      vals.pendingHP=m.hp
      vals.chosen=(m._salvation or {}).owner==u
      vals.surviving=m.alive==true
      assert(vals.intercept and vals.pending and vals.chosen,"No Celestial Return")
      U.salvation_arrow.revive(b,m)
      vals.revivalHP=m.hp;vals.revivalShield=A.shieldCapacity(b,m)
      vals.consumed=m._salvation==nil
   elseif key=="J08"then
      local t=A.redirectBasic(b,e,u)
      vals.redirect=(t and t~=u)and true or false
      vals.confused=e._awakening.redirect and true or false
      vals.redirectPower=(e._awakening.redirect or {}).p or 0
   elseif key=="J09"or key=="J10"then
      A.charm(b,u,e,true,{})
      e._tricksterCharm={owner=u,source=u,t=5}
      local rival=b.enemies[2]
      vals.charmDamage=A.beforeDamage(b,e,rival,100,copy(p))
      vals.charmGuard=A.damageReduction(b,e,rival,copy(p))
   elseif key=="D06"then
      for _,n in ipairs({499,500,501,1000})do
         local opts=copy(p)
         opts.awakeningAction={}
         A.impactSnapshot(b,u,opts,n)
         vals["impact"..n]=A.damageReduction(b,u,e,opts)
         vals["actionTotal"..n]=opts.awakeningAction.nativeActionDamage or 0
         local function hit(action,total,current)
            return A.damageReduction(b,u,e,{basicAttack=true,awakeningAction=action,awakeningPreDefenseDamage=current,
                        nativeActionDamage=total,nativeActionHitCount=2})
         end
         vals["tagged"..n]=hit({},n,n)
         vals["sum"..n]=hit({nativeActionDamage=n},n,n/2)
         vals["single"..n]=hit({nativeActionDamage=n},n/2,n/2)
         vals["half"..n]=hit({nativeActionDamage=n/2},n,n/2)
         vals["bare"..n]=hit({},nil,n)
         local action={}
         vals["first"..n]=hit(action,n,n/2)
         vals["changed"..n]=hit(action,n<500 and 900 or 100,n/2)
      end
   elseif key=="M12"then
      e.skill={kind="SpearCyclone",state="active"}
      A.enemySkillBegin(b,e)
      o.awakeningCast=e._awakening.cast
      vals.weakened=A.damageReduction(b,u,e,o)
   elseif key=="M13"then
      d.hp=5000
      local ring={awakeningRecipient=d,awakeningTarget=d,dur=3,kind="HealingSanctuary",x=d.x,y=d.y,t=1}
      local sk=u.skill
      sk.activeT=1;sk.dur=3
      cast()
      A.healRelayTick(b,u,ring,d,sk)
      vals.relay=ring.awakeningTransfer~=nil
      A.healTransfer(b,u,ring,sk,100)
      vals.relayHP=m.hp
   elseif key=="M31"then
      U.life_siphon.heal(b,{owner=u,ally=m,amount=100,awakeningATK=100,x=m.x,y=m.y},m)
      vals.orb=A.shieldCapacity(b,m)
   elseif key=="M22"or key=="M23"or key=="M24"or key=="M36"then
      local pet={hp=100,maxhp=100,_baseMaxHP=100,sym="W",grade="normal",rank=1,x=420,y=230,lane=1,alive=true,
                 isSummon=true,side="ally",master=u,dmg=10,speed=50,role="warrior",distance=60,anim={name="attack"}}
      A.summon(b,u,pet);table.insert(b.allies,pet)
      A.observeTarget(b,u,e);A.observeTarget(b,e,u)
      vals.guarding=A.damageReduction(b,pet,e,copy(p))
      vals.protected=A.damageReduction(b,u,e,copy(p))
      vals.summonHit=A.beforeDamage(b,pet,e,100,copy(p))
      vals.masterHit=A.basicBonus(b,pet,e,{target=e})
      vals.aim=A.guardTarget(b,pet,b.enemies[2],function()return true end)==e

   elseif key=="H21"then
      u._awakeningOpeningFlurry=false;u.skill.flurryCooldown=0;u.skill.flurryForced=nil
      u.skill.state="idle";u.skill.active=false
      local opts={basicAttack=true,target=e,dmg=100}
      local res=U.nightmare_flurry.roll(b,u,opts)
      vals.roll=not not res;vals.cast=u.skill.flurryCast~=nil
      vals.forcedAttack=not not opts.flurryForced;vals.trigger=not not u._awakeningOpeningFlurry
      vals.flurryCool=u.skill.flurryCooldown
      vals.flurryInitiated=not not opts.awakeningOpening
      vals.forced=u.skill.flurryForced and true or false
      vals.flurry=(u.skill.flurryCast or {}).awakeningOpening or false
   elseif key=="W16"then
      local burn={damage=25,source=u,awakeningDerived=false,t=3,tickT=0,visualT=0}
      e._flameEruptionBurn=burn
      A.spreadBasicBurn(b,u,e,burn)
      local dps=0
      for i=2,#b.enemies do dps=dps+((b.enemies[i]._flameEruptionBurn or{}).damage or 0)end
      vals.spread=dps
   elseif key=="W20"then
      U.guardian_oath.begin(b,u)
      vals.oath=A.shieldCapacity(b,m)
      for _,r in ipairs(b._guardianOathPools or {})do numeric(vals,r,"pool",0)end
   elseif key=="W24"then
      local q={atk=100,burstRadius=100,dmgMul=.9,maxTargets=3,owner=u,target=e,x=e.x,y=e.y}
      local function valid(t)return t.alive end
      local function deal(t,n)if t==e then vals.central=n end;return n end
      U.arcane_collapse.explode(b,q,valid,deal)
      vals.extra=sent
   elseif key=="W29"then
      -- Remove enemies to isolate blocking from the subsequent break attack.
      local sword={ally=m,owner=u,state="guard",atk=100,group={},t=1,breakHits={},maxHits=1}
      sword.x=m.x;sword.footY=m.y+16;sword.pixel=2;sword.side=1;sword.breakDmgMul=.5
      b._guardianSwords={sword}
      b.enemies={}
      for i=1,3 do
         local opts=copy(p)
         local block=U.guardian_swordfall.tryBlock(b,m,100,e,opts,function()end)
         vals["intercept"..i]=block and true or false
         vals["fraction"..i]=opts.awakeningSwordReduction or 0
         vals["intact"..i]=sword.state=="guard"
      end
   elseif key=="D13"then
      u.hp=2000
      A.nativeHeal(b,u,u,600,{root=true})
      vals.drainSelf=u.hp-2000;vals.drainShared=m.hp+d.hp-3100
   elseif key=="W06"then
      vals.transit=A.transferDamage(b,m,e,100,copy(p))
      vals.personalLoss=5000-u.hp
   elseif key=="D15"or key=="D16"then
      e._condemningSealT=3;e._frostSpikeFreezeT=3
      A.sealApplied(b,e,u)
      vals.sealGuard=A.damageReduction(b,m,e,copy(p))
      vals.sealTeam=A.beforeDamage(b,m,e,100,copy(p))
   elseif key=="A16"or key=="D21"then
      e[key=="A16"and "_shatterCannon" or "_shrinkRay"]={source=u,t=3}
      vals.marked=A.basicBonus(b,u,e,u._awakening.action)
      vals.markDamage=A.beforeDamage(b,u,e,100,copy(p))
   elseif key=="A11"or key=="W14"or key=="A13"or key=="A15"then
      local c=cast()
      c.capacity=3
      c.targets={e,b.enemies[2],b.enemies[3]}
      c.hits[b.enemies[2]]=true;c.hits[b.enemies[3]]=true
      local opts=copy(o);opts.awakeningCast=c
      A.afterDamage(b,u,e,100,opts)
      vals.followup=c.followup or false
      if key=="A15"then
         c.explosion={x=e.x,y=e.y,radius=100,lane=1};c.radius=100
         c.explosionProjectile={owner=u,x=e.x,y=e.y,scale=2,colX=e.x-10,colY=e.y-10,colW=20,colH=20,asset="ConcussionBombExplosion"}
         for _,en in ipairs(b.enemies)do en.colX=en.x-4;en.colY=en.y-4;en.colW=8;en.colH=8 end
         A.explodeAgain(b,u,c)
         vals.again=c.a15 or false
      end
      A.finishSkill(b,u,c)
      vals.sent=sent
      vals.count=#b.projectiles
      vals.projectile=0
      for _,r in ipairs(b.projectiles)do vals.projectile=vals.projectile+(r.dmg or 0)end
   elseif key=="S24"or key=="D24"or key=="D26"or key=="S21"or key=="S15"then
      local tags={S24="awakeningFirstSpear",D24="heavensJudgment",D26="awakeningDescentSlam",S21="chainSpear",S15="cycloneFinal"}
      e.isBoss=key=="S21"
      o[tags[key]]=key=="D24"and 1 or true
      vals.eventBonus=A.skillBonus(u,e,o)
      vals.eventSpell=A.beforeDamage(b,u,e,100,o)
   elseif key=="D18"or key=="A22"or key=="D23"or key=="A18"or key=="S19"then
      local c=cast()
      o.awakeningCast=c
      if key=="D18"then o.awakeningGlacialSecond=true end
      if key=="A22"then o.hollowArrow=true end
      if key=="S19"then o.cyclonePulse=1 end
      if key=="D23"then o.reapersDance=true end
      vals.shieldStart=A.shieldCapacity(b,u)
      vals.knock=0;vals.pull=0
      observed(function(watch)
          watch(A,"knock",function(_,_,_,n)vals.knock=vals.knock+(tonumber(n) or 1) end)
          watch(A,"pull",function(_,_,_,n)vals.pull=vals.pull+(tonumber(n) or 1)end)
      end,function()A.afterDamage(b,u,e,100,o)end)
      vals.shieldEnd=A.shieldCapacity(b,u)
      A.afterDamage(b,u,e,100,o)
      vals.shieldSecond=A.shieldCapacity(b,u)
   elseif key=="D25"then
      A.judgmentExtra(b,u,e,100)
      vals.judgment=sent
   elseif key=="H26"or key=="H27"then
      A.temporalSupport(b,u,m,3)
      vals.partnerSpeed=m._aspdBuff or 0;vals.partnerDuration=m._aspdBuffT or 0
      vals.ownerShield=A.shieldCapacity(b,u);vals.partnerShield=A.shieldCapacity(b,m)
   elseif key=="H14"then
      local total=0
      for i=1,8 do
          local a={target=e,hits={[e]=true}}
          local r=A.victoryHit(b,u,e,{basicAttack=true,awakeningAction=a},false)
          if r then total=total+1 end
          vals["wings"..i]=u._awakening.wingHits or 0
          vals["gain"..i]=total
      end
   elseif key=="S18"or key=="S23"or key=="S27"or key=="S16"or key=="W13"or key=="S13"then
      local sk=copy(u.skill)
      u.skill=sk
      sk.state="active";sk.active=true
      sk.cycloneCast={t=0.1,dur=5};sk.lancePhase="extended";sk.counterCast={state="active",t=1}
      u.anim={name="attack2",frame=1}
      u._spectralRushWraith={state="flight"}
      if key=="W13"then
         vals.beforeGuard=A.damageReduction(b,m,e,copy(p))
         if sk.kind=="GuardianOath"then U.guardian_oath.begin(b,u) end
         if sk.kind=="Guardblade"then u.guardbladeDR={source=u,t=.5,dur=2,damageReduction=.2} end
         vals.protection=A.damageReduction(b,m,e,copy(p))
      end
      vals.guarded=A.damageReduction(b,u,e,copy(p))
      vals.neighborGuard=A.damageReduction(b,m,e,copy(p))
      vals.link=A.linkedGuard(b,m,e,500,copy(p))
      -- Scan the animation frame, then retain the consumed guard on a second hit.
      for j=1,10 do
         sk.counterCast.s16Used=nil;u.anim.frame=j
         vals["block"..j]=A.linkedGuard(b,m,e,500,copy(p))
      end
      sk.counterCast.s16Used=nil;u.anim.frame=3
      vals.linkActive=A.linkedGuard(b,m,e,500,copy(p))
      vals.linkAgain=A.linkedGuard(b,m,e,500,copy(p))
      u._awakening.defending=true
      sk.state="ready";sk.active=false;sk.counterCast=nil
      A.update(b,1/60)
      vals.ready=u._awakening.s13 and true or false
      A.basicStart(b,u,e);A.basicRelease(b,u)
      vals.consumed=u._awakening.action.s13 or 0
   elseif key=="S22"then
      u.hp=2000
      U.spectral_rush.merged(u,{owner=u})
      vals.returnHealth=u.hp
   elseif key=="S14"then
      e._bleed={source=u,dmg=100,t=4,dur=4,tickInterval=1,nextTick=1}
      A.bleedBurst(b,u,e)
      numeric(vals,take(e._bleed,"t dmg dur tickInterval nextTick"),"bleed",0)
   elseif key=="S06"or key=="S12"or key=="D04"or key=="J04"or key=="H05"or key=="W21"then
      local x=key=="J04"and m or u
      u._awakening.travel=150
      x._attackFacing=1;x.facing=1
      A.basicStart(b,x,e);A.basicRelease(b,x)
      local act=x._awakening.action
      act.capacity=1;act.hits={[e]=true};act.success=true;act.firstVictim=e
      p.awakeningAction=act
      p.awakeningHPBefore=e.hp+100
      A.afterDamage(b,x,e,100,p)
      sent=0
      A.finishBasic(b,x,act)
      vals.addhit=sent
      vals.burn=(e._flameEruptionBurn or {}).damage or 0
      vals.shots=#b.projectiles
      vals.follow=0
      for _,v in ipairs(b.projectiles)do vals.follow=vals.follow+(v.dmg or 0) end
   elseif key=="M11"then
      A.coreExpired(b,{owner=u,x=e.x,y=e.y,lane=1})
      vals.expiry=sent
   elseif key=="W26"then
      A.ruinShield(b,u,{origin="RuinTremor"})
      vals.sharedGuard=A.shieldCapacity(b,m)+A.shieldCapacity(b,d)
   elseif key=="W28"then
      for i=2,#b.enemies do b.enemies[i].alive=false;b.enemies[i].hp=0 end
      vals.leftOver=A.missingSlashes(b,u,function(who)return who.alive and who.hp>0 end)
   elseif key=="A17"or key=="S20"then
      local proj={atk=100,owner=u,x=550,y=250,startX=410,startY=250}
      for j,x in ipairs(b.enemies)do x.colX=x.x-12;x.colY=234;x.colW=32;x.colH=32 end
      e.x=600
      A.pathExtra(b,u,e,proj,key,key=="A17"and"extra_target_atk_pct"or"chain_path_atk_pct")
      vals.pathHit=sent
   elseif key=="W10"then
      A.update(b,1/60)
      vals.emergency=A.shieldCapacity(b,m)+A.shieldCapacity(b,d)
   end
 end
 observed(setup,run)
 return response
end
suites.awakening_responses=function()
 local rows={}
 for _,owner in ipairs(sortedKeys(module("data.awakening").units))do
    status("preparation and contact "..owner)
    rows[owner]={}
    eachChoice(owner,function(key,v)
       local pair={};rows[owner][key]=pair
       for _,label in ipairs({"control","selected"})do
          local active=label=="selected"
          local r=seeded(781,scene,owner,key,v,active)
          if replayKeys[key]then r.native=seeded(781,nativeCast,owner,key,v,active) end
          if key=="S12"then r.diagonal=seeded(781,nativeCast,owner,key,v,active,true) end
          pair[label]=r
       end
    end)
 end
 return rows
end
end
