-- One fixed formation at spaced checkpoints. All recipients, donors and gear
-- are supplied. Enemies, HP, elapsed time and combat actions are left to the
-- game once each wave starts. Skipped waves and grants are explicit in the route.
do
function late.drive(s,w,cap,allowSkip)
 local b,ui=s.b,s.ui
 local gear=Journey.inventory(ui)
 local rect=StageField.configure(b,ui)
 local slot=0
 for j,v in ipairs(b.rosterUnits)do
    if v.isShadowMinion then
       v.x=390;v.y=({210,176,242,195})[1+slot%4];slot=slot+1
    else
       v.x=362-45*math.floor((j-1)/3);v.y=176+33*((j-1)%3)
    end
    v.x,v.y=b:clampToRosterArea(v.x,v.y)
 end
 local prior=b.wave.id
 if allowSkip then
    b.wave.id=w-1;b.endless.wave=w
 else
    assert(prior==w-1,"Missing wave before W"..w)
 end
 assert(not b.sandboxMode and not b.endless.doorDepth,"Unresolved field")
 local line=Journey.snapshot(s)
 s.update(1/60)
 local can=s.env.__slotCanStartBattleNow()
 s.request(true)
 local r={w=w,prior=prior,skipped=allowSkip,preparation=line,can=can,manual=s.env.waveTimer.manualStart,gear=gear,pre=late.stats(b),owned=b:getOwnedUnitCount(),actual=b:getActualUnitCount(),capacity=5+module("ui.upgrade").getMaxUnitBonus(),
          inventory=_G.getItemInventoryCapacity(),start=b.baseHP,damage={},friends={},foes={},hurt={},roll={},samples={},checks=0,miss=0,hits=0}
 assert(#gear<=r.inventory and r.owned<=r.capacity,"inventory")
 local finish=b.onWaveEnd
 b.onWaveEnd=function(o)
    r.result=take(o,"victory waveId duration allyDeaths kills")
    return finish(o)
 end
 assert(can and s.enter(copy(rect)) and b.wave.id==w,"Admission W"..w)
 r.rosterStart=#b.rosterUnits
 r.count=r.rosterStart;r.new={}
 r.actualHP=0;r.damageKind={}
 r.assign={}
 local function link()
    for j,x in ipairs(b.rosterUnits)do
       if x.isShadowMinion then
          local key=tostring(Journey.identity(s,x))
          if not r.assign[key]then
             r.assign[key]={slot=j,kind=x.kind,start=r.t or 0,initial=not r.t,atk=x.stats.atk,hp=x.stats.hp}
          end
          r.assign[key].last=r.t or 0
       end
    end
 end
 link()
 r.field=StageField.snapshot(b)
 r.source=E.tableWave(b,w)
 r.hosts=copy(E.waveTribes(b,w))
 local allies,enemy={},{}
 r.onset={};r.casts={};r.breaches={}
 for j,x in ipairs(b.allies)do
    local i=x.rosterIndex or 100+j
    allies[i]=x
    r.friends[tostring(i)]=take(x,"kind sym hp maxhp dmg distance atkPeriod rosterIndex isShadowMinion x y")
 end
 local tick=0
 local function identify(e)
    if not e then return 0 end
    if enemy[e]then return enemy[e]end
    local j=#r.foes+1;enemy[e]=j
    local q=take(e,"kind hp maxhp dmg _baseMaxHP _baseDmg isBoss x y")
    q.elites=copy((e.endlessElite or{}).kinds or{})
    q.start=tick;q.actions=0;q.locked=0;q.double=0;q.stopped=0;q.exposed=0;q.miss=0;q.highBlind=0;q.highStun=0
    r.foes[j]=q
    return j
 end
 local function attach(set)
    local f=Z.status_effects.blindMiss
    set(Z.status_effects,"blindMiss",function(e,...)
       local yes=f(e,...)
       if e and enemy[e]then
          local q=r.foes[enemy[e]]
          q.actions=q.actions+1;r.checks=r.checks+1
          if yes then q.miss=q.miss+1;r.miss=r.miss+1
          elseif not q.open then q.open=tick end
          if #r.roll<6 then r.roll[#r.roll+1]={tick=tick,enemy=enemy[e],miss=not not yes}end
       end
       return yes
    end)
    local cast=A.enemySkillBegin
    set(A,"enemySkillBegin",function(test,x,...)
       if test==b and x then
          addCount(r.casts,x.kind or "unknown")
          if enemy[x]then
             local q=r.foes[enemy[x]]
             q.firstCast=q.firstCast or tick
             q.casts=(q.casts or 0)+1
          end
       end
       return cast(test,x,...)
    end)
    local hurt=A.onHurt
    set(A,"onHurt",function(test,x,e,n,o,...)
       if test==b and x and x.side=="ally"then
          r.hits=r.hits+1
          local label=x.isShadowMinion and "shadow"or x.rosterIndex and "team"or "other"
          local q=r.onset[label] or {count=0,first=tick}
          r.onset[label]=q;q.count=q.count+1;q.last=tick
          if #r.hurt<24 then r.hurt[#r.hurt+1]={t=tick,i=x.rosterIndex,attacker=e and e.kind,enemy=e and enemy[e],n=n,key=take(o or{},"basicAttack area_damage skillBig reflected")}end
       end
       return hurt(test,x,e,n,o,...)
    end)
    local exe=Z.execute.onSuccess
    set(Z.execute,"onSuccess",function(...)
       r.execute=r.execute or {}
       r.execute[#r.execute+1]={t=tick,args=parameters({},...)}
       return exe(...)
    end)
    local hit=A.afterDamage
    set(A,"afterDamage",function(test,x,e,n,o,...)
       if test==b and e and enemy[e]and x then
          local label=x.isShadowMinion and "shadow"or x.rosterIndex and "team"or "other"
          local z=r.damageKind[label]or{n=0,raw=0,clipped=0}
          r.damageKind[label]=z
          z.n=z.n+1;z.raw=z.raw+n
          z.clipped=z.clipped+math.max(0,n+math.min(0,e.hp or 0))
          local k=tostring(x.rosterIndex or x.kind or "other")
          local row=r.damage[k]or{n=0,sum=0,peak=0,first=tick};r.damage[k]=row
          if n>=1e16 then
             r.impact=r.impact or {}
             if #r.impact<22 then r.impact[#r.impact+1]={tick=tick,t=r.elapsed,enemy=enemy[e],owner=k,n=n,hp=e.hp,basic=o and o.basicAttack}end
          end
          row.n=row.n+1;row.sum=row.sum+n;row.peak=math.max(row.peak,n);row.last=tick
       end
       return hit(test,x,e,n,o,...)
    end)
 end
 local function run()
    local was=false
    for i=1,cap do
       tick=i
       local hp=b.baseHP
       s.tick(1/60)
       if b.baseHP<hp then r.breaches[#r.breaches+1]={tick=i,after=b.baseHP,before=hp} end
       r.t=tick;r.elapsed=math.max(r.elapsed or 0,b._waveTimeAcc or 0)
       local stopped=(b.timeStopT or 0)>0
       if stopped then
          r.stop=(r.stop or 0)+1
          if not was then r.stops=(r.stops or 0)+1 end
       end
       was=stopped
       local n=#b.rosterUnits
       if i%60==0 or n~=r.count then link() end
       if n~=r.count then
          r.new[#r.new+1]={tick=i,t=r.elapsed,now=n,kind=b.rosterUnits[n]and b.rosterUnits[n].kind}
          r.count=n
       end
       for j,x in ipairs(b.enemies)do
          local a=r.foes[identify(x)]
          local blind=(x.blindT or 0)>0
          local stun=(x.stunT or 0)>0
          if blind and stun then a.double=a.double+1 end
          if stopped then a.stopped=a.stopped+1 end
          if blind or stun or stopped then
             a.locked=a.locked+1;a.firstAny=a.firstAny or tick
          elseif a.firstAny then
             a.exposed=a.exposed+1;a.lastOpen=tick
          end
          a.endTick=tick;a.low=math.min(a.low or x.hp,x.hp)
          a.highBlind=math.max(a.highBlind,x.blindT or 0)
          a.highStun=math.max(a.highStun,x.stunT or 0)
          if x.blindT and x.blindT>0 then a.firstBlind=a.firstBlind or tick elseif a.firstBlind then a.gap=(a.gap or 0)+1 end
          if x.stunT and x.stunT>0 then a.firstStun=a.firstStun or tick end
       end
       if i==90 or i==240 or i==480 or i%900==0 or i==cap then
          local q={time=r.elapsed,tick=i,allies=#b.allies,enemies=#b.enemies,stop=b.timeStopT,mul=Z.overtime.damageMul(b)}
          for j,v in ipairs(b.enemies)do if v.isBoss or j==1 then q.e=take(v,"kind hp maxhp x y blindT stunT")end end
          q.under=0;q.weak=0;q.blind=0;q.stun=0
          for _,x in ipairs(b.enemies)do
             if (x.blindT or 0)>0 then q.blind=q.blind+1 end
             if (x.stunT or 0)>0 then q.stun=q.stun+1 end
             if (x.x or 0)<350 then q.under=q.under+1 end
             if x.hp<x.maxhp*.7 then q.weak=q.weak+1 end
          end
          r.samples[#r.samples+1]=q
       end
       if r.result or b.mode~="battle"or b.gameOver then break end
    end
 end
 substituted(attach,run)
 for i,u in pairs(allies)do r.friends[tostring(i)].final=take(u,"alive hp maxhp _battleDeaths _battleKills _battleTaken _battleDamageDealt")end
 r.final=b.baseHP;r.mode=b.mode;r.active=#b.allies;r.remain=#b.enemies;r.over=b.gameOver or false
 b.onWaveEnd=finish
 link()
 r.post=late.stats(b)
 r.closed=Journey.snapshot(s)
 for _,v in ipairs(r.foes)do r.actualHP=r.actualHP+v.maxhp end
 return r
end
end
