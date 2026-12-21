-- The first pair of hit callbacks separates pre-defense input from
-- resolved damage. Keep the HP deltas, including losses below one ULP.
do
local function bounce(c,k,t,dist,item)
 local ids={"W09","overlord"}
 if k~="direct" then ids[3]="transfer"end
 local b,l=late.scene({ids},1001,c,item>0 and {{"17",item}}or{})
 local e,v=late.single(b,true)
 local u=l[1]
 local r={k=k,t=t,dist=dist,item=item,near=late.enemies(e),far=late.enemies(v),events={},changes={},gains={}}
 b._waveTimeAcc=t
 if k=="weak"or k=="direct"then v.hp=1 end
 if k=="low"then v.hp=v.maxhp*.5 end
 local tick=0
 local actors={[b]="field",[e]="anchor",[v]="neighbor",[u]="owner"}
 local function log(key,...)
    if #r.events<32 then r.events[#r.events+1]={t=tick,k=key,args=parameters(actors,...),m=Z.overtime.damageMul(b)}end
 end
 local function attach(watch)
    watch(E,"modifyDamageToEnemy",function(_,enemy,src,n,o)log("input",src,enemy,n)end)
    watch(A,"afterDamage",function(_,src,enemy,n,o)log("hit",src,enemy,n)end)
    watch(Z.ricochet_stone,"onKill",function(...)log("kill",...)end)
    watch(Z.ricochet_stone,"target",function(...)log("aim",...)end)

 end
 r.h1=e.hp;r.h2=v.hp
 observed(attach,function()
    for i=1,240 do
       tick=i
       e.x=455;e.y=240;v.x=e.x+dist;v.y=240;u.x=k=="direct"and v.x+9 or 440;u.y=240
       e.stunT=5;e.blindT=5;v.stunT=5;v.blindT=5
       local h=e.hp;local q=v.hp
       b:update(1/60)
       if (h~=e.hp or q~=v.hp)and #r.changes<20 then r.changes[#r.changes+1]={t=i,x=h-e.hp,y=q-v.hp}end
       if b.mode~="battle"then break end
    end
 end)
 r.a=e.hp;r.b=v.hp;r.tick=tick;r.kills=u._battleKills
 for i,x in ipairs(b.rosterUnits)do if x.isShadowMinion then r.gains[#r.gains+1]=x.kind end end
 return r
end
late.register("transfer",function(c)
 local out={}
 local function check(k,t,dist,item)
    out[k.."/"..t.."/"..dist.."/"..item]=seeded(217,bounce,c,k,t,dist,item)
 end
 for _,m in ipairs({"direct","full"})do
    for _,t in ipairs({0,100,416})do check(m,t,24,2)end
 end
 for _,d in ipairs({24,36,37})do check("low",416,d,2)end
 check("low",416,24,0)
 return out
end)
end
