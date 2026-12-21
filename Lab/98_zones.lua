do
local function test(id,lv,sym)
 local b,ui=field(1)
 local rect=StageField.configure(b,ui)
 local item=copy(I.getById(id));item.level=lv
 ui._itemPurchased[1]=item
 local function enlist(sym,grade)
    local p=G.getPromotionOptions(spawnForm(sym,grade,1),2)[1]
    b:spawn(sym,1,{grade=grade,rankOverride=2,subclass=p.id,subclassKey=p.id,subclassName=p.name})
    local k=#b.rosterSymbols
    b.rosterSpawnMeta[k].randomOptions={}
    b.rosterSpawnMeta[k].randomOption=nil
 end
 enlist(sym,"normal")
 assert(b:beginBattle(rect,{}))
 local a=b.allies[1]
 local r={id=id,level=lv,symbol=sym,geometry=StageField.snapshot(b),unit=take(a,"hp maxhp distance dmg sym skillCooldown role")}
 local zone=({["11"]=Z.healing_spring,["40"]=Z.magic_circle,["24"]=Z.guardian_totem})[id]
 local spot=assert(zone.spot(b))
 r.spot=take(spot,"x y rx ry top bottom footY")
 if id=="24"then
    for j=1,40 do b:update(1/60)end
    b.enemies={};assert(b:sandboxSpawnEnemy("Goblin",{}))
    local e=b.enemies[1]
    for j=1,20 do b:update(1/60)end
    r.body=take(e,"colX colW _bodyColX _bodyColW x y hp")
    r.ranges={};r.touches={}
    for _,width in ipairs({2,21,38})do
       for d=-48,24 do
          e.colX=spot.x+d;e._bodyColX=e.colX;e.colW=width;e._bodyColW=width
          r.ranges[#r.ranges+1]={width,d,zone.touches(e,spot)}
       end
    end
    e.colX=spot.x-4;e._bodyColX=e.colX
    e.x=spot.x;e.y=spot.footY
    e.hp=50000;e.maxhp=50000
    local tick=0
    local function impact(...)
       local list={tick=tick}
       for i=1,select("#",...)do
          local value=select(i,...)
          list["p"..i]=value==b and "b"or value==e and "e"or type(value)=="number" and value or type(value)
       end
       r.touches[#r.touches+1]=list
    end
    for j=1,600 do tick=j;zone.update(b,1/60,impact)end
    r.atk=b._guardianTotemAtk
    return r
 end
 local centerX,centerY
 r.bands={}
 for dx=-50,50 do
    local low,high
    for dy=-100,60 do
       a.x=spot.x+dx;a.y=spot.y+dy
       if Z.healing_spring.contains(b,a,spot)then low=low or dy;high=dy end
    end
    if low then
       r.bands[#r.bands+1]={dx,low,high}
       if dx==0 then centerX=spot.x;centerY=spot.y+(low+high)/2 end
    end
 end
 assert(centerY,"Missing center")
 r.center={centerX,centerY}
 r.cases={}
 for i,off in ipairs({0,spot.rx,spot.rx+1,0})do
    a.x=centerX+off;a.y=centerY
    local q={off=off,inside=Z.healing_spring.contains(b,a,spot)}
    r.cases[i]=q
    if id=="40"then
       a.skill.cdT=.2
       q.cd=a.skill.cd
       q.inZone=zone.inside(b,a,spot)
       q.damage=zone.damageTaken(b,a,100)
       zone.update(b,.1)
       q.timer=a.skill.cdT
       q.active=a._magicCircleOn
    else
       q.results={}
       for _,hp in ipairs({25,48,100,200,267,333,500,1000})do
          a.maxhp=hp;a.hp=1
          zone.tick(b,spot)
          q.results[#q.results+1]={hp,a.hp-1}
       end
    end
 end
 if id=="11"then
    a.maxhp=1000;a.hp=1
    r.pulses={};r.reset=b._healingSpringT
    for j=1,290 do
       local before=a.hp
       zone.update(b,.95/60)
       if before~=a.hp then r.pulses[#r.pulses+1]={j,a.hp-before}end
    end
 end
 return r
end
suites.zones=function()
 local out={}
 for _,id in ipairs({"11","24","40"})do
    for lv=1,(id=="24"and 2 or 3)do
       for _,s in ipairs({"M","A","W","H","S","D"})do
          out[id.."/"..lv.."/"..s]=seeded(937,test,id,lv,s)
       end
    end
 end
 return out
end
end

-- Compare the same trio at two legal starting layouts. Only sample
-- occupancy and callbacks. Actors move freely from the first update.
do
local function track(cfg,w,cache,seed)
 local m={spring=0,inside=0,heals=0,restored=0,circle=0,advanced=0,requests=0,amount=0}
 local dots={}
 local function arrange(b)
    local function apply(id,zone,i)
       if not zone.owned(b)then return end
       local spot=assert(zone.spot(b))
       local x,y=b:clampToRosterArea(spot.x,spot.y-32)
       local u=b.rosterUnits[i]
       if cfg.layout=="zones"then u.x=x;u.y=y end
       dots[id]={before=take(spot,"x y rx ry"),desired={x,y}}
    end
    apply("11",Z.healing_spring,1)
    apply("40",Z.magic_circle,3)
 end
 local function monitor(set)
    local tick=Z.healing_spring.tick
    set(Z.healing_spring,"tick",function(b,where,...)
       m.spring=m.spring+1
       local old={}
       for _,u in ipairs(b.allies)do
          if u.rosterIndex and u.alive and Z.healing_spring.contains(b,u,where)then
             old[u]=u.hp;m.inside=m.inside+1
          end
       end
       local function sample(...)
          for u,h in pairs(old)do
             if u.hp>h then m.heals=m.heals+1;m.restored=m.restored+u.hp-h end
          end
          return ...
       end
       return sample(tick(b,where,...))
    end)
    local circle=Z.magic_circle.update
    set(Z.magic_circle,"update",function(b,dt,...)
       local a
       for _,u in ipairs(b.allies)do
          if u.rosterIndex==3 and u.skill then a=u;break end
       end
       if a and b.endless and b.endless.wave==w then
          for id,spot in pairs(dots)do
             if not spot.actual then
                local z=id=="11"and Z.healing_spring or Z.magic_circle
                local center=assert(z.spot(b))
                spot.actual=take(center,"x y rx ry")
                local actor=id=="11"and b.allies[1]or a
                spot.actor=take(actor,"x y sym")
                spot.inside=Z.healing_spring.contains(b,actor,center)
             end
          end
       end
       local old=a and a.skill.cdT or 0
       local function sample(...)
          if a and a._magicCircleOn then
             m.circle=m.circle+1
             local ds=(a.skill.cdT or 0)-old
             if ds>0 then m.advanced=m.advanced+ds end
          end
          return ...
       end
       return sample(circle(b,dt,...))
    end)
    local totem=Z.guardian_totem.update
    set(Z.guardian_totem,"update",function(b,dt,hit,...)
       local function sample(v,n,...)
          m.requests=m.requests+1;m.amount=m.amount+n
          return hit(v,n,...)
       end
       return totem(b,dt,sample,...)
    end)
 end
 local result=substituted(monitor,function()
    return formationTrial(cfg,w,100,cache,seed,nil,arrange)
 end)
 result.zones=m;result.spots=dots
 return result
end
suites.placements=function()
 return withGates({getEarlyBaseShieldEnabled=false,getComebackGuaranteedSpinEnabled=false,getBaseHPBonus=0,
       getMaxUnitBonus=3,getItemInventoryAdd=2},function()
   local out={cases={},teams={}}
   local cache=imprintSeeds()
   local back={"poison","volley","relentless","lifesteal","block"}
   for _,layout in ipairs({"line","zones"})do
      for _,gear in ipairs({"none","11","40","1140","24","112440"})do
         local key=layout.."-"..gear
         local cfg={owners={"W09","A09","M09"},layout=layout,gear={},
                    sets={{"majesty","poison","chill","block","revival"},back,copy(back)}}
         for k in gear:gmatch("%d%d")do cfg.gear[#cfg.gear+1]=k end
         out.teams[key]=cfg
         for _,w in ipairs({100,150})do
            local label=key.."/"..w.."/100"
            status("placement "..label)
            local rows={}
            out.cases[label]=rows
            for _,seed in ipairs({367,389,431,463,487,521})do
               rows[#rows+1]=seeded(seed,track,cfg,w,cache,seed)
            end
         end
      end
   end
   return out
 end)
end
end

do
local function spotTrial(gear)
 local b,ui=field(1)
 StageField.configure(b,ui)
 local t={gear=gear}
 for id in gear:gmatch("%d%d")do
    local item=copy(I.getById(id));item.level=1;ui._itemPurchased[#ui._itemPurchased+1]=item
 end
 for id in gear:gmatch("%d%d")do
    local m=id=="11"and Z.healing_spring or Z.magic_circle
    local r=assert(m.spot(b),"Missing area")
    t[id]=take(r,"x y rx ry")
    t[id].clamp={b:clampToRosterArea(r.x,r.y-32)}
    local again=m.spot(b)
    t[id].repeatX=again.x;t[id].repeatY=again.y
 end
 return t
end
suites.zone_rolls=function()
 local out={}
 for _,gear in ipairs({"11","40","1140","4011"})do
    local rows={};out[gear]=rows
    for i=1,1024 do
       rows[i]=seeded(i,spotTrial,gear)
    end
 end
 return out
end
end
