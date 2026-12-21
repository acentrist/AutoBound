-- Supply Counter Stance readiness to observe a real return. Also check
-- whether a Soul Split target is usable as a secondary damage source.
do
local function trial(cache,w,t,id)
 local knight=id=="counter"
 local spec={knight and"W01"or"W09"}
 if id=="split"or id=="combined"then spec[2]="soul_split"end
 if id=="combined"or id=="spread"then spec[#spec+1]="transfer"end
 local b,l=late.scene({spec},w,cache)
 local e=late.single(b)
 local x=l[1]
 local r={wave=w,id=id,t=t,enemy=late.enemies(e),peak=1,initial=x.hp,events={},losses={}}
 x.maxhp=1e21;x.hp=x.maxhp;x._baseMaxHP=x.hp
 if knight then x.skill.ready=true;x.skill.cdT=x.skill.cd;x.skill.active=false end
 b._waveTimeAcc=t
 local tick=0
 local function attach(watch)
    local function log(key,target,n)
       if #r.events<16 then
          r.events[#r.events+1]={tick=tick,k=key,main=target==e,n=n,active=not not x.skill.active,m=Z.overtime.damageMul(b)}
       end
    end
    watch(E,"modifyDamageToEnemy",function(field,y,a,n)log("input",y,n)end)
    watch(X,"notifyEnemyDamaged",function(y,a,n)log("defended",y,n)end)
    watch(A,"afterDamage",function(field,a,y,n)log("hit",y,n)end)
 end
 observed(attach,function()
    for i=1,knight and 85 or 310 do
       tick=i;x.x=knight and 440 or 432;x.y=240
       e.x=knight and 451 or 455;e.y=240
       if not knight then e.stunT=4;e.blindT=4 end
       local h=e.hp
       b:update(1/60)
       if e.hp~=h then r.losses[#r.losses+1]={tick=i,n=h-e.hp}end
       r.peak=math.max(r.peak,#b.enemies)
       for j,v in ipairs(b.enemies)do
          if v.isSoulSplit and not r.soul then r.soul={tick=i,hp=v.hp}end
       end
       if b.mode~="battle"or e.hp<=0 then break end
    end
 end)
 r.fighter=x.hp;r.final=e.hp
 return r
end
late.register("single",function(c)
 local out={}
 for _,w in ipairs({1,1000})do
    for _,t in ipairs({0,100,416})do
       out[w.."/"..t.."/counter"]=seeded(217,trial,c,w,t,"counter")
    end
 end
 for _,id in ipairs({"plain","spread","split","combined"})do
    out["1000/416/"..id]=seeded(217,trial,c,1000,416,id)
 end
 return out
end)
end
