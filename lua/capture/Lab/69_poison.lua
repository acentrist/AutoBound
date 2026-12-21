-- The two normal Warriors attack in sequence. After the first natural
-- application the second actor has a window for one basic contact. Stop
-- contact for the remaining ticks, keeping the enemy's own status updates.
do
local function poisonRecords()
 local d=donorTypes().poison
 local _,a,path=intakeSequence({"W","prism"},{d,d,d,d,d})
 local entries={}
 for i,step in ipairs(path.steps)do
   local v=step.after.imprints[1]
   assert(v.id=="poison" and v.level==i)
   local entry=copy(a.imprints[1])
   entry.level=i;entry.stats=copy(v.stats)
   entries[i]=entry
 end
 return entries
end
local function dose(w,lv,other,delay,cache)
 local b,ui=lineup({{"W","normal"},{"W","normal"}})
 b.rosterUnits[1].imprints={copy(cache[lv])}
 if other>0 then b.rosterUnits[2].imprints={copy(cache[other])}end
 for _,u in ipairs(b.rosterUnits)do u.x=92;u.y=200 end
 b.wave.id=w-1;b.endless.wave=w;b.sandboxMode=false
 assert(b:beginBattle(area(),{}))
 local a,d=b.allies[1],b.allies[2]
 local p={wave=w,lv=lv,other=other,delay=delay,hits=0,contacts=0,pulses={}}
 for i=1,48 do
    for _,e in ipairs(b.enemies)do e.x=900 end
    b:update(1/60)
 end
 local e=assert(b.enemies[1])
 b.enemies={e}
 if w==1 then e.hp=100000;e.maxhp=100000;e._baseMaxHP=100000 end
 p.cap=e.maxhp;p.enemy=e.kind;p.boss=e.isBoss or false
 p.scale=E.poisonScale(b);p.hosts=copy(e.endlessTribes or {})
 local function record(x)
   if not x then return nil end
   local state=take(x,"dur maxHPFrac stacks timer")
   state.owner=x.bountySource==a and 1 or x.bountySource==d and 2 or 0
   return state
 end
 local tick=0
 local function install(watch)
   watch(E,"modifyDamageToEnemy",function(field,v,u,n,opts)
      if field~=b or v~=e then return end
      if u==a then p.hits=p.hits+1
      elseif u==d then p.contacts=p.contacts+1
      elseif p.at then p.pulses[#p.pulses+1]={tick=tick,amount=n}end
   end)
 end
 observed(install,function()
   for t=1,1350 do
    tick=t
    local first=not p.at
    local second=other>0 and p.at and t>=p.at+delay and not p.later
    a.y=290;d.y=290;e.y=290
    a.x=first and 440 or 55;d.x=second and 440 or 82;e.x=(first or second)and 460 or 930
    local before=e.hp
    a.hp=5e8;a.maxhp=5e8;d.hp=5e8;d.maxhp=5e8
    b:update(1/60)
    if e.poison and not p.at then p.at=t;p.first=record(e.poison)end
    if second and p.contacts>0 then p.later=t;p.second=record(e.poison)end
    local pulse=p.pulses[#p.pulses]
    if pulse and pulse.tick==t then pulse.loss=before-e.hp end
    if p.at and not e.poison then p.stop=t;break end
    if not p.at and t==900 then break end
   end
 end)
 return p
end
suites.poison_pulses=function()
 local cache=poisonRecords()
 local out={}
 local function collect(w,lv,other,delay,n)
   local key=table.concat({w,lv,other,delay},"/")
   assert(not out[key])
   local t={};out[key]=t
   -- Cover the branch, never infer a trigger probability from this design.
   local replaced=other==0
   for i=1,(other==0 and n or 48)do
      local r=seeded(119+31*i,dose,w,lv,other,delay,cache)
      t[i]=r
      if r.second and r.second.owner==2 then replaced=true end
      if i>=n and replaced then break end
   end
 end
 for _,w in ipairs({1,100,150,200,250,300,500})do
   status("poison "..w)
   for a=1,5 do
     collect(w,a,0,0,5)
     if w==1 or w==100 then
        for b=1,5 do collect(w,a,b,13,6)end
     end
   end
   if w==100 or w==200 then
      for _,a in ipairs({1,5})do
         for _,b in ipairs({1,5})do collect(w,a,b,37,6)end
      end
   end
 end
 return out
end
end
