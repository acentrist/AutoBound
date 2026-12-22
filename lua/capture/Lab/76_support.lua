-- Capture projected versus delivered support. Actor 1 is the source. Actors 2
-- through 4 occupy fixed positions and start with controlled HP and cooldowns.
do
local ferret=U.ferret_courier
local function trial(sym,rank,mode)
 local b=field(1)
 local function attach(s,branch,r)
    local g=s=="Joker"and"special"or"normal"
    local c=G.getPromotionOptions(spawnForm(s,g,1),2)[branch]
    if r==3 then c=G.getPromotionOptions(spawnForm(s,g,2,c),3)[1]end
    b:spawn(s,1,{grade=g,rankOverride=r,subclass=c.id,subclassKey=c.id,subclassName=c.name})
    local m=b.rosterSpawnMeta[#b.rosterSymbols]
    m.randomOption=nil;m.randomOptions={};m.rankOverride=r
 end
 attach(sym,2,rank)
 attach("A",1,2);attach("W",1,2);attach("S",1,2)
 assert(b:beginBattle(area(),{}))
 local actors={}
 for _,a in ipairs(b.allies)do actors[a.rosterIndex]=a end
 for i=1,8 do b:update(1/60)end
 local u=actors[1]
 local tick=0
 local r={mode=mode,rank=rank,skill=idOf(u.primarySkillDef),launch={},delivery={},heals={},allies={},path={},chosen={}}
 local function place(i,a)
    a.x=340+12*i;a.y=255
    if i==1 then return end
    if mode=="edge"then a.x=352+120+(i-3)end
    if mode=="wide"then a.x=a.x+(i-2)*145 end
    if mode=="far"then a.x=500+(4-i)*30 end
    if mode=="lateral"then a.y=a.y+(i-2)*60 end
    if mode=="tie"then a.x=352+(5-i)*14 end
 end
 for i,a in ipairs(actors)do
    place(i,a)
    a.maxhp=1000;a.hp=160*i
    local sk=a.skill
    if i==1 then
       sk.cdT=sk.cd-.02;sk.ready=false;sk.active=false
    else
       if mode=="reverse"then a.hp=900-(i-1)*160 end
       if mode=="unequal"then a.maxhp=({1000,400,700,2000})[i]end
       if mode=="full"then a.hp=1000 end
       if mode=="dead"and i==2 then a.hp=0;a.alive=false;a.dying=true end
       if mode=="disabled"then a.skill=nil;sk=nil
       else
          sk.cdT=(i-2)*1.3
          if mode=="reverse"then sk.cdT=(4-i)*1.3 end
          if mode=="ready"then sk.cdT=sk.cd end
          if mode=="tie"then sk.cdT=.2 end
          sk.ready=mode=="ready";sk.active=false
       end
    end
    local v=take(a,"x y alive hp maxhp")
    if sk then v.skill=take(sk,"cd cdT ready active")end
    if i>1 and sym=="Joker"then
       v.remaining=ferret.remainingCooldown(u,a)
       v.valid=not not ferret.isValidTarget(u,a)
       v.lane=not not ferret.sameLane(u,a)
    end
    r.allies[i]=v
 end
 if sym=="Joker"then
    for i,v in ipairs(ferret.findTargets(u,b.allies,2))do r.chosen[i]=v.rosterIndex end
 end
 local first
 local function install(set)
    local heal=A.nativeHeal
    set(A,"nativeHeal",function(bf,a,v,n,...)
       local before=v.hp
       local function finish(...)
          if bf==b and a==u then
             r.heals[#r.heals+1]={tick=tick,target=v.rosterIndex,wanted=n,actual=v.hp-before}
          end
          return ...
       end
       return finish(heal(bf,a,v,n,...))
    end)
    local send=A.courier
    set(A,"courier",function(bf,pet,...)
       if bf==b then
          local t={tick=tick,limit=pet.ferretMaxDeliveries,shift=pet.ferretCooldownReduction,who={}}
          first=first or pet
          for j,v in ipairs(pet.ferretCourierTargets or{})do t.who[j]=v.rosterIndex end
          r.launch[#r.launch+1]=t
       end
       return send(bf,pet,...)
    end)
    local apply=ferret.apply
    set(ferret,"apply",function(target,n,...)
       local s=target.skill
       local x={tick=tick,who=target.rosterIndex,requested=n,cd=s.cd,before=s.cdT}
       r.delivery[#r.delivery+1]=x
       local function finish(...)
          x.after=s.cdT;x.ready=s.ready
          return ...
       end
       return finish(apply(target,n,...))
    end)
 end
 local last
 substituted(install,function()
   for j=1,(sym=="M"and 260 or 875)do
      tick=j
      for _,enemy in ipairs(b.enemies)do
         enemy.hp=20000;enemy.maxhp=20000;enemy.dmg=1;enemy.x=830;enemy.y=240;enemy.stunT=10
      end
      for i,a in ipairs(actors)do
         place(i,a)
         if j==50 and mode=="changed"and i==4 then a.hp=40 end
         if j>=50 and mode=="step_out"and i==2 then a.x=510 end
         -- Hold skill clocks only in these explicit arms. The swap disables
         -- the first recipient before the courier reaches it.
         if i>1 and (mode=="hold"or mode=="swap"or mode=="cap")then
            local s=a.skill
            s.ready=false;s.active=false;s.cdT=(i-2)*1.0
            if mode=="swap"and j>300 and i==2 then s.ready=true;s.cdT=s.cd end
            if mode=="cap"then s.cdT=2.7 end
         end
      end
      b:update(1/60)
      if first and first.ferretCourierState~=last then
         last=first.ferretCourierState
         r.path[#r.path+1]={tick=j,state=last,target=(first.ferretCourierTarget or{}).rosterIndex}
      end
      if b.mode~="battle"or b.gameOver then break end
   end
 end)
 r.ticks=tick;r.healed=u._battleHealed
 return r
end
suites.support=function()
 local out={}
 for _,s in ipairs({"Joker","M"})do
    for rank=2,3 do
       local contexts=s=="Joker"and{"hold","swap","cap","tie","ready","disabled","lateral"}
                   or{"unequal","full","edge","wide","far","lateral","changed","step_out"}
       for _,v in ipairs({"base","reverse","dead"})do contexts[#contexts+1]=v end
       for _,k in ipairs(contexts)do
          local row=seeded(997,trial,s,rank,k)
          out[row.skill.."/"..k]=row
       end
    end
 end
 return out
end
end

-- After the initial release, mark a known subset of the three summons
-- dead. This checks refill selection, with no assumption about kill credit.
do
local function trial(rank,mask,power)
 local c=G.getPromotionOptions(spawnForm("M","prism",1),2)[2]
 if rank==3 then c=G.getPromotionOptions(spawnForm("M","prism",2,c),3)[1]end
 local b,a=fixture("M","prism",rank,c)
 if power>0 then
    a.maxhp=power==1001 and 17 or power
    a.hp=power==1003 and 25 or a.maxhp
    a._baseMaxHP=a.maxhp;a.dmg=power==1002 and 12 or power
 end
 local r={rank=rank,skill=idOf(a.primarySkillDef),actor=take(a,"hp maxhp dmg"),power=power,
          events={},team={},mask=mask,removed={}}
 for i=1,4 do assert(b:sandboxSpawnEnemy("Orc Veteran",{}))end
 local tick=0
 local seen={}
 local function attach(watch)
    for _,k in ipairs({"begin","finish","release","spawn"})do
       watch(U.call_of_the_dead,k,function(x,y,z)
          r.events[#r.events+1]={name=k,t=tick}
       end)
    end
 end
 observed(attach,function()
   for j=1,(power>0 and 120 or 1220)do
     tick=j
     a.x=295;a.y=230
     for _,e in ipairs(b.enemies)do
        e.x=650;e.y=230;e.dmg=0;e.hp=1e5;e.maxhp=e.hp;e._baseMaxHP=e.hp;e.stunT=1
     end
     if j==200 then
        for _,u in ipairs(b.allies)do
           local id=seen[u]
           if id and math.floor(mask/2^(id-1))%2==1 then
              u.alive=false;u.hp=0
              r.removed[#r.removed+1]=id
           end
        end
     end
     b:update(1/60)
     for _,u in ipairs(b.allies)do
        if u~=a and not seen[u]then
           local id=#r.team+1;seen[u]=id
           local m=take(u,"sym maxhp dmg hp distance atkPeriod isSummon")
           m.at=tick;m.id=id;m.source=take(a,"hp maxhp dmg")
           r.team[id]=m
        end
     end
     if b.mode~="battle"then break end
   end
 end)
 r.ticks=tick
 return r
end
suites.legion=function()
 local out={}
 for rank=2,3 do
    local function add(mask,n)
       local v=seeded(997,trial,rank,mask,n)
       out[v.skill.."/"..mask.."/"..n]=v
    end
    for mask=0,7 do add(mask,0)end
    for _,n in ipairs({10,55,100,127,211,350,500,1000,1001,1002,1003,2000,5000})do add(0,n)end
 end
 return out
end
end
