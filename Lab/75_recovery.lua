-- Control examples for the golem, then a native heal and two shield layers.
do
local function stats(actors,prep)
 local t={}
 for i,s in ipairs(actors)do
    local x={alive=true,side="ally",hp=s[1],maxhp=s[1],dmg=s[2],stats={hp=s[1],atk=s[2]}}
    if s[3]then x[s[3]]=true end
    if s[3]=="fallen"then x.alive=false end
    if s[3]=="hostile"then x.side="enemy"end
    if s[4]then x.hp=s[4];x.maxhp=s[5];x.dmg=s[6] end
    if s[3]=="plain"then x.stats=nil end
    t[i]=x
 end
 local hp,dmg=Z.guardian_golem.stats(t,prep)
 return {roster=actors,prep=prep,hp=hp,dmg=dmg}
end
suites.golem_stats=function()
 local out={}
 local function add(name,p)
    for _,v in ipairs({false,true})do
       out[name.."/"..tostring(v)]=stats(p,v)
    end
 end
 for k=0,8 do
    local p={}
    for n=1,k do p[n]={n*100,(10-n)*10}end
    add("line"..k,p)
 end
 for _,n in ipairs({1,2,3,9,10,70,100,101,110,211,520,1000,10000})do add("single"..n,{{n,n}})end
 for _,flag in ipairs({"dying","isSummon","isClone","isShadowMinion","isGuardianGolem","isUndyingSoul","isDecoyDummy","isTower","isHusk","fallen","hostile","isFireSpirit","isFlameSpirit"})do
   add(flag,{{100,10},{200,20},{900,100,flag}})
 end
 add("variant",{{100,25,"plain",59,300,70}})
 add("contrast",{{100,25,"standard",59,300,70}})
 add("ties",{{17,3.5},{9,4.5},{21,9}})
 for n=0,48 do
   local p={}
   for j=1,1+n%12 do
      p[j]={1+((n*41+j*17)^2)%1021,1+((n*59+j*23)^2)%307/3}
   end
   add("varied"..n,p)
 end
 add("mixed",{{123,15},{231,11},{800,90},{420,140},{10,30}})
 return out
end
end

do
local z=Z.overflowing_chalice
local broken=Z.broken_shield
local function unit(a)
 if not a then return end
 local r=take(a,"alive hp maxhp _battleHealed _battleTakenShield _chaliceBudget _chaliceHurtUntil isGuardianGolem")
 r.chalice=a._chaliceShield and take(a._chaliceShield,"hp t pool_id origin _breakReported")
 r.broken=a._brokenShield and take(a._brokenShield,"hp t pool_id origin _breakReported")
 return r
end
local function trial(level,mode,amount)
 local b,ui=field(1)
 local l=mode=="gear"and 2 or 1
 local gear={{"04",level},{"23",l},{"54",l}}
 if mode=="absent"then gear={{"04",level}}end
 if mode=="reverse"then gear={{"54",1},{"23",1},{"04",level}}end
 for i,p in ipairs(gear)do
    local v=copy(I.getById(p[1]))
    v.level=p[2];ui._itemPurchased[i]=v
 end
 for i,s in ipairs({"W","A","S","M"})do
    b:spawn(s,1,{grade="normal"})
    local m=b.rosterSpawnMeta[i];m.randomOption=nil;m.randomOptions={}
 end
 assert(b:beginBattle(area(),{}))
 local allies={}
 for _,a in ipairs(b.allies)do if a.rosterIndex then allies[a.rosterIndex]=a end end
 local a,x,y,h=unpack(allies)
 local go=b._guardianGolem
 local r={level=level,kind=mode,amount=amount,trace={},events={},initial=unit(go)}
 a.maxhp=200;a.hp=180
 x.maxhp=100;x.hp=40
 y.maxhp=400;y.hp=84
 h.maxhp=500;h.hp=500
 if go then go.hp=go.maxhp-40 end
 if mode=="ties"then x.hp=21 end
 if mode=="dead"then y.hp=0;y.dying=true;y.alive=false end
 if mode=="full"then a.hp=200 end
 if mode=="fragile"then a.maxhp=173;a.hp=153;y.maxhp=391 end
 if mode=="all_full"then y.hp=400;x.hp=100 end
 if mode=="go_low"then go.hp=1 end
 if mode=="hurt"then z.markHurt(b,a,5,{})end
 if mode=="cost"then z.markHurt(b,a,5,{hpCost=true})end
 local mob={alive=true,side="enemy",x=100,y=230,hp=100}
 local function snap(key,n)
   r.trace[#r.trace+1]={key=key,h=argLabel(n,{}),a=unit(a),x=unit(x),y=unit(y),go=unit(go),
          lock=z.held(b,a),cool=b._brokenShieldCooldown,waveTime=b._waveTimeAcc}
 end
 local function install(watch)
   watch(broken,"onBreak",function(b,t)
      r.events[#r.events+1]={kind="break",actor=t.unit and t.unit.rosterIndex,origin=t.origin,amount=t.absorbed}
   end)
   watch(I,"levelValue",function(d,k)
      if d.id=="04"or d.id=="23"or d.id=="54"then r.events[#r.events+1]={kind=d.id,key=k,level=I.levelOf(d)}end
   end)
 end
 observed(install,function()
   snap("before")
   snap("heal",A.nativeHeal(b,h,a,amount,{skill={maxTargets=3}}))
   snap("overflow",A.nativeHeal(b,h,a,100,{skill={maxTargets=3}}))
   z.update(b,.5);snap("regen")
   snap("second",A.nativeHeal(b,h,a,100,{skill={maxTargets=3}}))
   z.update(b,1);snap("third",A.nativeHeal(b,h,a,100,{skill={maxTargets=3}}))
   if mode=="fade"then
      z.update(b,5.01);snap("fade");return
   end
   if mode=="timing"then
       z.markHurt(b,a,1,{})
       for i=1,150 do
         b:update(1/60)
         if i==1 or i%20==0 or i>124 and i<130 then snap(tostring(i))end
       end
       return
   end

   local flags={}
   if mode=="poison"then flags.poison=true end
   if mode=="dot"then flags.isDamageOverTime=true end
   if mode=="self"then flags.selfDamage=true end
   if mode=="indirect"then flags.indirect=true end
   local actor=mode~="no_attacker"and mob or nil
   snap("firstHit",z.absorb(a,6,flags,b,actor))
   snap("hit",z.absorb(a,50,flags,b,actor))
   snap("tried",A.nativeHeal(b,h,a,100,{skill={maxTargets=3}}))
   if mode=="double"or mode=="double2"or mode=="faction"or mode=="secondary"then
       if mode=="double2"then broken.update(b,2.999)elseif mode~="double"then broken.update(b,3)end
       snap("window")
       snap("follow",A.nativeHeal(b,h,h,100,{skill={maxTargets=3}}))
       if mode=="faction"then
          broken.onBreak(b,{unit=h,origin="Faction",absorbed=20});snap("faction")
       else
          snap("again",z.absorb(h,100,{},b,mob))
       end
       return
   end
   broken.update(b,2.99);snap("cooling")
   broken.update(b,.01);snap("cooled")
   local recv=broken.hasShield(y)and y or x
   snap("spend",broken.absorb(recv,100,b,mob,{}))
   broken.update(b,1.1);snap("late")
 end)
 return r
end
suites.shield_chain=function()
 local out={}
 for _,name in ipairs({"base","gear","fragile","all_full","double","double2","faction","secondary","timing","go_low",
       "absent","reverse","ties","dead","full","hurt","cost","fade","poison","dot","self","indirect","no_attacker"})do
    for i=1,4 do
       for _,amount in ipairs((name=="base"or name=="gear")and{0,8,20,21,22,23,24,39,41,43,200}or{60})do
          out[table.concat({name,i,amount},"/")]=seeded(454,trial,i,name,amount)
       end
    end
 end
 return out
end
end
