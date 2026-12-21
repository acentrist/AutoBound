-- Force a kill order on one six-enemy Judgement cohort. The ramp arm
-- keeps actual enemy HP and supplies the late clock and close formation.
do
local function minions(b)
 local r={n=0,paid=b:getOwnedUnitCount(),bodies=b:getActualUnitCount(),units={}}
 for j,u in ipairs(b.rosterUnits)do
    if u.isShadowMinion then
       local q={kind=u.kind,i=j,hp=u.stats.hp,atk=u.stats.atk,h0=u.shadowBaseStats.hp,a0=u.shadowBaseStats.atk}
       r.n=r.n+1;r.units[r.n]=q
    end
 end
 return r
end
local function batch(c,mode)
 local two=mode=="pair"or mode=="alternating"
 local names={{"W","prism",3,module("data.awakening").units["W09"].key}}
 if two then names[2]=copy(names[1])end
 local b,ui=lineup(names)
 for j,u in ipairs(b.rosterUnits)do
    u.x=90;u.y=190+j*16
    u.imprints={copy(c.overlord),copy(c.execute)}
    if mode=="transfer"or mode=="ramp"then u.imprints[3]=copy(c.transfer)end

    if mode=="low"then u.imprints[1]=copy(UIImp.getImprintFromUnit({sym="D",grade="prism"}))end
 end
 local w=1005
 b.wave.id=w-1;b.endless.wave=w;b.sandboxMode=false
 assert(b:beginBattle(area(),{}))
 local owners={}
 for j,u in ipairs(b.allies)do owners[u.rosterIndex or j]=u end
 for i=1,390 do
    for _,v in ipairs(b.enemies)do v.x=900 end
    b:update(1/60)
 end
 local group,idx={},{}
 local r={pre=minions(b),mode=mode,w=w,targets={},events={},gains={},calls={},deaths=0}
 for j=1,#b.enemies do
    local e=b.enemies[mode=="reverse"and #b.enemies+1-j or j]
    group[j]=e;idx[e]=j
    local q=take(e,"kind maxhp dmg _baseMaxHP _baseDmg")
    r.targets[j]=q
    if mode~="ramp"then e.hp=1 end
 end
 if mode=="ramp"then b._waveTimeAcc=416 end
 local current=0
 local tick=0
 local function attach(watch)
    watch(A,"afterDamage",function(test,who,e,n,o)
       if #r.calls<18 then r.calls[#r.calls+1]={t=tick,owner=who and who.rosterIndex,target=idx[e],n=n,basic=o and o.basicAttack}end
    end)
    watch(E,"onEnemyDeath",function(test,e)
       if idx[e] then r.deaths=r.deaths+1 end
    end)
    for _,key in ipairs({"weakest","dropRosterAt","recruitable"})do
       watch(Z.shadow_follower,key,function(...)
          if #r.events<28 then
             r.events[#r.events+1]={t=tick,call=key,args=parameters(idx,...)}
          end
       end)
    end
 end
 local selected=0
 local count=0
 local old=0
 local function play()
    for i=1,740 do
       tick=i
       local n=0
       for j,e in ipairs(group)do
          if e.hp>0 and e.alive~=false then
             if n==0 then n=j end
             e.x=910;e.y=240;e.stunT=3;e.blindT=3
             if mode=="transfer"or mode=="ramp"then e.x=460+8*j end
          else
             if not r.targets[j].dead then r.targets[j].dead=i end
          end
       end
       if n>0 then group[n].x=455 end
       if n~=selected then
          selected=n
          if mode=="alternating"then current=n%2+1
          elseif mode=="pair"then current=n<=4 and 1 or 2
          else current=1 end
       end
       for j,u in ipairs(owners)do u.x=j==current and 439 or 65;u.y=240 end
       b:update(1/60)
       local value=0
       for j,x in ipairs(b.rosterUnits)do if x.isShadowMinion then value=value+x.stats.atk end end
       if #b.rosterUnits~=count or value~=old then
          r.gains[#r.gains+1]={t=i,owner=current,after=minions(b)}
          count=#b.rosterUnits;old=value
       end
       if b.mode~="battle"then break end
    end
 end
 observed(attach,play)
 r.t=tick;r.post=minions(b);r.kills={};r.finish=b.mode
 for j,u in ipairs(owners)do r.kills[j]=u._battleKills end
 return r
end
late.register("limits",function(cache)
 local out={}
 for _,m in ipairs({"one","low","pair","alternating","transfer","ramp","reverse"})do
    out[m]=seeded(217,batch,cache,m)
 end
 return out
end)
end
