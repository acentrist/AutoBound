-- Real levelled donor records in two independently owned imprints. Keep
-- melee actors out of range. The enemy receives its normal update ticks.
do
local function auraLevels()
  local data={};local donors=donorTypes()
  for _,id in ipairs({"majesty","ruin","undying_soul","revival"}) do
    local t={}
    local donor=assert(donors[id])
    local b=lineup({{"W","prism"},donor,donor,donor,donor,donor})
    local a=b.rosterUnits[1]
    for i=1,5 do
      for n=3,#b.rosterUnits do b.rosterUnits[n].x=800;b.rosterUnits[n].y=355 end
      a.x=155;a.y=265
      resolveVictim(b,a,b.rosterUnits[2])
      local v=a.imprints[1]
      assert(v.id==id and v.level==i)
      t[i]=copy(v)
    end
    data[id]=t
  end
  return data
end
local function auraTeam(cache,members,w)
 local spec={}
 for i,t in ipairs(members)do
   local v=assert(module("data.awakening").units[t[1]])
   spec[i]={v.sym,v.grade,3,v.key}
 end
 local b,ui=lineup(spec)
 for i,t in ipairs(members)do
   local u=b.rosterUnits[i]
   u.x=60+10*i;u.y=220+20*i
   u.imprints={}
   for j=2,#t do
     local id,lv=t[j][1],t[j][2]or 5
     u.imprints[#u.imprints+1]=copy(cache[id][lv])
   end
 end
 if w then b.wave.id=w-1;b.endless.wave=w end
 assert(b:beginBattle(area(),{}))
 local actors={}
 for _,u in ipairs(b.allies)do
   if u.rosterIndex then actors[u.rosterIndex]=u end
 end
 return b,actors,ui
end

local function auraPosition(b,actors,expose)
  local target
  for i,a in ipairs(actors)do
    local front=i==1 and expose
    a.x=front and 435 or 60+5*i
    a.y=front and 280 or 80+5*i
  end
  for _,e in ipairs(b.enemies)do
    e.x=expose and 450 or 920;e.y=280
    if e.isBoss or not target then target=e end
  end
  return target
end
local function enemyLine(e)
 return {hp=e.hp,cap=e.maxhp,attack=e.dmg}
end
suites.aura_pairs=function()
 local cache=auraLevels()
 local out={}
 for _,w in ipairs({1,100})do
  for _,id in ipairs({"majesty","ruin"})do
   for _,owners in ipairs({{"W09","W10"},{"W10","W09"}})do
    for a=0,5 do
     for d=0,5 do
       local pair={{owners[1]},{owners[2]},{"S09"}}
       if a>0 then pair[1][2]={id,a}end
       if d>0 then pair[2][2]={id,d}end
       local b,actors=auraTeam(cache,pair,w)
       local row={wave=w,id=id,owners=owners,levels={a,d}}
       table.insert(out,row)
       for n=1,68 do
         local e=auraPosition(b,actors,false)
         b:update(1/60)
         if n==35 then
           row.kind=e.kind;row.before=enemyLine(e)
           row.base={cap=e._baseMaxHP,attack=e._baseDmg}
           row.attack={actors[1].dmg,actors[2].dmg}
         elseif n==68 then
           row.after=enemyLine(e)
           row.damage={actors[1]._battleDamageDealt,actors[2]._battleDamageDealt}
         end
       end
     end
    end
   end
  end
 end
 return out
end

local function auraFallCase(cache,owners,major,backup,revive,soul,swap)
 local team={{owners[1]},{owners[2]},{"S09"}}
 local function add(actor,id,level)
   if level>0 then table.insert(team[actor],{id,level})end
 end
 add(1,"majesty",major);add(1,"ruin",5)
 if swap then add(1,"undying_soul",soul)end
 add(1,"revival",revive)
 if not swap then add(1,"undying_soul",soul)end
 add(2,"majesty",backup);add(2,"ruin",backup)
 local b,actors=auraTeam(cache,team,100)
 local u,v=actors[1],actors[2]
 local r={owner=owners[1],other=owners[2],major=major,backup=backup,revival=revive,soul=soul,swap=swap,
          team=team,damage={}}
 local function state(t,e)
   return {tick=t,hp=u.hp,cap=u.maxhp,atk=u.dmg,first=u._battleDamageDealt,second=v._battleDamageDealt,
     deaths=u._battleDeaths,revived=u.revivedAlready or false,undying=u.isUndyingSoul or false,
     enemy=enemyLine(e)}
 end
 local first,second=0,0
 for t=1,500 do
   local e=auraPosition(b,actors,t>=131 and not r.death)
   if t==105 then e.hp=.77*e.maxhp end
   if t==131 then u.hp=1 end
   b:update(1/60)
   if e then
     if t==70 then
       r.base={cap=e._baseMaxHP,attack=e._baseDmg}
       r.before=state(t,e)
     end
     if t>=131 and not r.death and (u._battleDeaths or 0)>0 then r.death=state(t,e) end
     if r.death and t==r.death.tick+1 then r.away=state(t,e) end
     if r.death and not r.returned and u.hp>0 then r.returned=state(t,e) end
     if r.returned and t==r.returned.tick+1 then r.reapplied=state(t,e) end
     local x,y=u._battleDamageDealt or 0,v._battleDamageDealt or 0
     if x~=first or y~=second then
       r.damage[#r.damage+1]={t,x-first,y-second}
       first=x;second=y
     end
     if t==500 then r.final=state(t,e)end
   end
 end
 return r
end
suites.aura_falls=function()
 local cache=auraLevels()
 local out={}
 for _,owners in ipairs({{"W09","W10"},{"W10","W09"}})do
   for a=0,5 do
    for b=0,5 do
     table.insert(out,auraFallCase(cache,owners,a,b,0,0,false))
     if a>0 or b>0 then
       table.insert(out,auraFallCase(cache,owners,5,0,a,b,false))
       table.insert(out,auraFallCase(cache,owners,5,2,a,b,false))
     end
     if a>0 and b>0 then
       table.insert(out,auraFallCase(cache,owners,5,0,a,b,true))
       table.insert(out,auraFallCase(cache,owners,5,2,a,b,true))
     end
    end
   end
 end
 return out
end

-- Use the same victim repeatedly, or expose separate victims in order.
local function revivalChain(cache,unit,extras,revive,soul)
 local team={{unit},{"S10"}}
 if revive then table.insert(team[1],{"revival",revive})end
 if soul then table.insert(team[1],{"undying_soul",soul})end
 for i=1,extras do table.insert(team,{"A09"})end
 local b,actors=auraTeam(cache,team,100)
 local u=actors[1]
 local r={owner=unit,revive=revive,soul=soul,extra=extras,trace={}}
 local function state(t)
   local v=take(u,"hp maxhp dmg _battleDeaths _battleTaken _battleDamageDealt revivedAlready isUndyingSoul _reviveBuffT _reviveHpFrac alive deathT")
   v.tick=t;v.n=#b.allies
   return v
 end
 local latest,after
 local exposure=true
 local nextHit=90
 for t=1,1500 do
   local test=t>=nextHit and exposure
   local e=auraPosition(b,actors,test)
   if test and t==nextHit then u.hp=1 end
   b:update(1/60)
   if not latest or (u.hp>0)~=(latest.hp>0) or (u._battleDeaths or 0)~=(latest._battleDeaths or 0) then
     latest=state(t);r.trace[#r.trace+1]=latest
   end
   if test and u.hp<=0 then after=t;exposure=false
   elseif after then
     if u.hp>0 and not u.isUndyingSoul then exposure=true;nextHit=t+60;after=nil
     elseif t-after>285 then break end
   end
 end
 r.final=state(0);r.final.tick=nil
 return r
end
suites.revival_chains=function()
 local cache=auraLevels()
 local out={}
 for _,unit in ipairs({"W09","W10","A09","A10","S09","S10","M09","M10","H09","H10","D09","D10"})do
  for _,count in ipairs({0,1,2})do
   for i=0,3 do
    local r=revivalChain(cache,unit,count,i%2==1 and 5 or nil,i>=2 and 5 or nil)
    out[#out+1]=r
   end
  end
 end
 return out
end

local function differentFalls(cache,extra,id)
 local team={{"W09"},{"W10"},{"S10"},{"D10"}}
 if id then table.insert(team[1],{id,5})end
 for i=1,extra do team[#team+1]={"A09"}end
 local b,actors=auraTeam(cache,team,100)
 local row={extra=extra,id=id,events={}}
 local pos,started,nextT=1,nil,100
 local exposed=true
 local last={}
 for t=1,1900 do
   local enable=exposed and t>=nextT
   local u=actors[pos]
   for i,ally in ipairs(actors)do
     local front=enable and i==pos
     ally.x=front and 435 or 60+3*i;ally.y=front and 280 or 80+4*i
   end
   for _,e in ipairs(b.enemies)do e.x=enable and 450 or 920;e.y=280 end
   if enable and t==nextT then u.hp=1 end
   b:update(1/60)
   for i=1,3 do
     local x=actors[i]
     if not last[i] or (last[i]>0)~=(x.hp>0) then
       row.events[#row.events+1]={actor=i,t=t,hp=x.hp,cap=x.maxhp,deaths=x._battleDeaths,revived=x.revivedAlready,soul=x.isUndyingSoul}
       last[i]=x.hp
     end
   end
   if enable and u.hp<=0 then started=t;exposed=false
   elseif started and t-started>=220 then
     exposed=true;started=nil;pos=pos+1;nextT=t+45
     if pos==4 then break end
   end
 end
 return row
end
suites.seraph_teams=function()
 local c=auraLevels()
 local out={}
 for n=0,3 do
   for _,id in ipairs({false,"revival","undying_soul"})do out[#out+1]=differentFalls(c,n,id)end
 end
 return out
end
end
