-- An HP=1 final contact isolates recruitment. A second admission checks
-- actual deployment, expiration and direct attacks on the next opponent.
do
local function first(c,w,mode)
 local def={"W09","overlord","execute"}
 if mode~="noAura"then def[4]="majesty"end
 local b,l,ui=late.scene({def},w,c)
 local u=l[1];local e=late.single(b)
 local r={source=w,mode=mode,origin=late.enemies(e),before=late.stats(b)}
 b.onWaveEnd=function(o)r.outcome=take(o,"victory waveId duration")end
 e.hp=1
 for i=1,320 do
    late.station(b,u,e)
    b:update(1/60)
    if #b.rosterUnits>1 and not r.first then
       r.first={tick=i,roster=#b.rosterUnits,fighters=#b.allies}
    end
    if b.mode~="battle"then break end
 end
 r.receipt=late.stats(b)
 assert(r.outcome and r.outcome.victory and r.receipt.roster==2,"No recruitment W"..w)
 return r,b,ui
end
local function trial(c,prior,w,mode)
 local r,b,ui=first(c,prior,mode)
 r.wave=w
 if mode=="asFood"or mode=="asHost"then
    local a,x=b.rosterUnits[1],b.rosterUnits[2]
    if mode=="asHost"then a,x=x,a end
    a.x=150;a.y=260;x.x=240;x.y=260
    r.drop={mass=not not Z.mass_absorb.eligible(b,a,x),offer=not not offerVictim(b,a,x),
            remaining=#b.rosterUnits}
    return r
 end
 if mode=="items"or mode=="noShadow"then
    if mode=="noShadow"then
       b,ui=lineup({{"W","prism",3,module("data.awakening").units.W09.key}})
    end
    for j,id in ipairs({"51","24","54"})do
       local item=copy(assert(I.getById(id)))
       item.level=item.maxLevel;ui._itemPurchased[j]=item
    end
 end
 b.wave.id=w-1;b.endless.wave=w;b.sandboxMode=false
 b.onWaveEnd=function(o)r.result=take(o,"victory waveId duration")end
 assert(b:beginBattle(area(),{}))
 late.warm(b,w)
 local v=late.single(b)
 r.enter=late.stats(b)
 local host,shadow
 for _,x in ipairs(b.allies)do
    if x.isShadowMinion then shadow=x elseif x.rosterIndex==1 then host=x end
 end
 if mode=="items"or mode=="noShadow"then
    r.totem=Z.guardian_totem.strongest(b)
    return r
 end
 if not shadow then return r end
 local role=(mode=="shadow"or mode=="attack"or mode=="noAura")and shadow or host
 if mode=="direct"or mode=="shadow"then v.hp=1
 elseif mode=="above"then v.hp=math.ceil(v.maxhp*.19)
 elseif mode=="edge"then v.hp=math.floor(v.maxhp*.18)
 elseif role==host then v.hp=math.floor(v.maxhp*.17)end
 if mode=="noOverlord"then host.imprints={copy(c.execute),copy(c.majesty)}end
 if mode=="noExecute"then host.imprints={copy(c.overlord),copy(c.majesty)}end
 if mode=="ramp"then b._waveTimeAcc=416 end
 r.target=late.enemies(v);r.events={};r.attempts={}
 local tick=0
 local function attach(set)
    local f=Z.execute.damage
    set(Z.execute,"damage",function(field,source,target,dmg,...)
       local function finish(n,...)
          if field==b and target==v and #r.attempts<4 then
             r.attempts[#r.attempts+1]={t=tick,owner=source.rosterIndex,dmg=dmg,n=n}
          end
          return n,...
       end
       return finish(f(field,source,target,dmg,...))
    end)
    local g=A.afterDamage
    set(A,"afterDamage",function(test,x,y,n,o,...)
       if y==v and #r.events<6 then
          r.events[#r.events+1]={t=tick,shadow=x==shadow,owner=x.rosterIndex,n=n,hp=y.hp}
       end
       return g(test,x,y,n,o,...)
    end)
 end
 substituted(attach,function()
    for i=1,270 do
       tick=i
       late.station(b,role,v)
       b:update(1/60)
       if b.mode~="battle"then break end
    end
 end)
 r.t=tick;r.hp=v.hp;r.post=late.stats(b)
 r.host=take(host,"_battleKills _battleDamageDealt")
 r.shadow=take(shadow,"_battleKills _battleDamageDealt")
 return r
end
late.register("followers",function(c)
 local out={}
 local function add(p,w,m)
    out[p.."/"..w.."/"..m]=seeded(217,trial,c,p,w,m)
 end
 for _,w in ipairs({1,41,990,999,1000})do
    add(w,w+1,"attack");add(w,w+1,"noAura")
 end
 add(990,1000,"attack");add(1000,1010,"attack")
 for _,w in ipairs({1000,1001,1005})do
    for _,m in ipairs({"direct","shadow","cut","edge","above"})do add(999,w,m)end
 end
 for _,m in ipairs({"noExecute","noOverlord","ramp","items","noShadow","asFood","asHost"})do
    add(999,1001,m)
 end
 return out
end)
end
