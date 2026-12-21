do
local function setgear(id,lv)
 return lv>0 and {{id,lv}} or {}
end
local function lens(lv,d,late,mode)
 local b,a=fixture("A","normal",1,nil,setgear("05",lv))
 combatSetup(b,a,3)
 local e,x,y=b.enemies[1],b.enemies[2],b.enemies[3]
 local t={id="05",lv=lv,d=d,late=late,mode=mode,hits={},states={},events={},shots=0}
 local idx={[b]="battle",[a]="actor",[e]="dead",[x]="near",[y]="far"}
 local tick=0
 local function snap(v)
    local s={}
    for k,w in pairs(v)do
       if type(k)=="string" then s[k]=idx[w]or(type(w)=="string"and w or argLabel(w,idx))end
    end
    return s
 end
 local function install(watch)
    watch(E,"modifyDamageToEnemy",function(game,v,u,n,opts)
       t.hits[#t.hits+1]={tick=tick,who=idx[v],by=idx[u],amount=n}
    end)
 end
 observed(install,function()
    local last
    for i=1,220 do
       tick=i
       a.hp=10000;a.maxhp=10000;a.x=390;a.y=270;a.dmg=40
       e.x=500;e.y=270;x.x=500+d;x.y=mode=="same"and 270 or 315
       y.x=600+math.abs(d);y.y=320
       for index=4,#b.enemies do b.enemies[index].x=920 end
       local first=t.first
       if first and mode~="keep"and i==first+late+1 then
          t.removed=idx[e];e.hp=0
          if mode~="empty"then e.alive=false;e.dying=true end
       end
       b:update(1/60)
       local p=b.projectiles[1]
       if p then
          if p~=last then t.shots=t.shots+1;last=p end
          if not t.first then t.first=tick;t.projectile=take(p,"x y dmg basicAttack");t.lens=snap(p._huntersLens or {})end
          if i<=t.first+late+1 and i>=t.first+late then
             local r=take(p,"x y dmg")
             r.tick=tick;r.target=idx[p.target];r.by=idx[p.owner]
             r.enemy=take(x,"colX colY colW colH")
             r.velocity=take(p,"vx vy")
             r.lens=snap(p._huntersLens or {})
             t.states[#t.states+1]=r
          end
       end
       if #t.hits>0 or first and i>=first+85 then t.stop=tick;break end
    end
 end)

 return t
end
suites.follow=function()
 local out={}
 for lv=0,4 do
    for _,d in ipairs({-40,-13,-12,-11,-10,0,20,31,32,33,34,58,90,140})do
       for _,mode in ipairs(d==20 and{"same","empty","keep","turn"}or{"turn"})do
          for _,lag in ipairs({0,12})do
             local key=table.concat({lv,d,mode,lag},"/")
             out[key]=seeded(811,lens,lv,d,lag,mode)
          end
       end
    end
 end
 return out
end
end

do
local function rig(id,lv)
 local b,ui=field(1)
 if lv>0 then
    local item=copy(I.getById(id));item.level=lv;ui._itemPurchased[1]=item
 end
 b:spawn("W",1,{grade="normal"})
 b.rosterSpawnMeta[1].randomOptions={}
 b.rosterSpawnMeta[1].randomOption=nil
 assert(b:beginBattle(area(),{}))
 for j=1,40 do b:update(1/60)end
 b.enemies={}
 for j=1,3 do assert(b:sandboxSpawnEnemy("Goblin",{}))end
 for j=1,32 do b:update(1/60)end
 local a=b.allies[1]
 a.x=245;a.y=239
 for i,e in ipairs(b.enemies)do
    e.x=390+i*23;e.y=239;e.hp=10000;e.maxhp=10000;e._baseMaxHP=10000
 end
 return b,a,b.enemies[1],b.enemies[2],b.enemies[3]
end
local function poison(lv,gap,fraction,kind)
 local b,a,e,u,v=rig("08",lv)
 local m=Z.cursed_mushroom
 local r={lv=lv,gap=gap,timer=fraction,kind=kind,hits={},delivery={}}
 r.ratio,r.radius=m.ratio(b)
 e.maxhp=1000;e._baseMaxHP=1000;e.hp=0;e.alive=false;e.dying=true
 e.poison={dur=2-fraction,maxHPFrac=.012,stacks=kind=="double"and 2 or 1,timer=fraction,bountySource=a}
 if kind:match("bleed") or kind=="rusty" or kind=="fire"or kind=="none"or kind=="burn" then e.poison=nil end
 if kind:match("bleed") or kind=="both"or kind=="rusty"then
    local t=kind=="bleed2"and 1+fraction or kind=="bleed3"and 4-fraction or fraction
    local h={source=a,dmg=31,t=t,dur=4,tickInterval=1,nextTick=kind=="bleed2"and 2 or 1}
    if kind=="bleed4"then h.nextTick=.4;h.tickInterval=.4 end
    if kind=="rusty"then e._rustyBleed=h else e._bleed=h end
 end
 if kind=="fire"or kind=="both"then e.firebreatherBurn={source=a,tickDamage=33,t=3-fraction,dur=4,tickT=fraction}end
 if kind=="burn"or kind=="both"then
    e._flameEruptionBurn={damage=25,source=a,awakeningDerived=false,t=3-fraction,tickT=fraction,visualT=0}
 end
 if kind=="heavy"then e.maxhp=1687;e._baseMaxHP=1687 end
 if kind=="boss"then e.isBoss=true end
 u.x=e.x+gap;v.x=e.x+2*gap
 if kind=="vertical"then u.x=e.x;u.y=e.y+gap end
 if kind=="repeat"then
   m.onDeath(b,e)
   r.original=#(u._cursedMushroomDots or {})
   u.hp=0;u.alive=false;u.dying=true
   e=u
 end
 if kind=="skip"then u.isHusk=true end
 if kind=="later"then v.x=e.x+gap/2 end
 m.onDeath(b,e)
 local function mark(x)
    local out={}
    for _,t in ipairs(x._cursedMushroomDots or{})do
       local q=take(t,"kind next passedOn expiresAt")
       q.ticks={}
       for _,tick in ipairs(t.ticks or{})do q.ticks[#q.ticks+1]=take(tick,"at damage")end
       out[#out+1]=q
    end
    return out
 end
 r.before=b._cursedMushroomClock
 r.delivery={mark(u),mark(v)}
 local t=0
 local function impact(...)
    local v1={tick=t}
    for j=1,select("#",...)do
       local x=select(j,...)
       v1[j]=x==b and "b"or x==u and "u"or x==v and "v"or type(x)=="number"and x or type(x)
    end
    v1.tick=nil
    r.hits[#r.hits+1]={t,v1}
 end
 for i=1,300 do t=i;m.update(b,.95/60,impact)end
 r.left={mark(u),mark(v)}
 return r
end
local function command(lv)
 local b,a,e,u,v=rig("20",lv)
 local h=Z.command_banner
 local r={lv=lv,seq={}}
 local idx={[e]=1,[u]=2,[v]=3}
 local function point(t,tag)
    b._waveTimeAcc=t
    h.update(b)
    local function admit(w,z)
       return tag~="reject"or z~=v and w~=v
    end
    local choice=h.select(b,a,nil,admit)
    local q=take(b._commandBanner or{},"readyAt interval duration untilTime")
    q.t=t;q.tag=tag;q.choice=idx[choice]or 0
    r.seq[#r.seq+1]=q
 end
 for _,t in ipairs({0,5.99,6,6.01})do point(t,"ordinary")end
 v.x=e.x-50
 point(6.2,"swap");point(6.3,"reject")
 v.hp=0;point(6.4,"dead");v.hp=100
 for _,t in ipairs({7.99,8,8.01,9,10,11.99,12,12.1,17,18,34,36})do point(t,"ordinary")end
 return r
end
suites.dot_relay=function()
 local out={}
 for lv=0,4 do
   for _,gap in ipairs({1,25,50,69,70,71,75,100,120,140,160,180,200,220,240,300})do
    for _,part in ipairs(gap==25 and{0,.2,.5,.8}or{0})do
      for _,kind in ipairs(gap==25 and{"plain","none","boss","skip","double","later","both","bleed","bleed2","bleed3","bleed4","rusty","fire","burn","heavy","repeat"}or{"plain","vertical"})do
         out[table.concat({lv,gap,part,kind},"/")]=seeded(343,poison,lv,gap,part,kind)
      end
    end
   end
 end
 return out
end
suites.banner=function()
 local out={}
 for lv=0,3 do
    out[lv+1]=seeded(343,command,lv)
 end
 return out
end
end
