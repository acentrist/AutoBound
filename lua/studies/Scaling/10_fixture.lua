-- Detached contact experiments. No timing, supply or damage override is
-- included in either the visible player or a continuous expedition.
local Scaling={}
do
local q=Scaling
local function definition(key)
   return assert(module("data.awakening").units[key],key)
end

-- Request each target through a real offer. Changing a permissible draw
-- changes the hand, never the selected list or a choice's level.
local function choose(unit,id)
   local function attempt(a,b)
      local temp=copy(unit)
      local position=0
      local hand=A.offer(temp,function(n)
         position=position+1
         local pick=position==1 and a or position==3 and b or 1
         return math.min(n,pick)
      end)
      for _,key in ipairs(assert(hand,"Missing offer "..id))do
         if key==id then
            assert(A.choose(temp,key),"Choice refused "..id)
            return temp
         end
      end
   end
   for i=1,#A.pool(unit)do
      local picked=attempt(i,1)or attempt(1,i)
      if picked then return picked end
   end
   error("No accepted hand for "..id)
end

function q.picks(owner,keys)
   local u=awakenedUnit(definition(owner))
   for _,id in ipairs(keys)do u=choose(u,id)end
   for _,id in ipairs(keys)do assert(A.level(u,id)==#keys,id)end
   return copy(u.awakening)
end

function q.roster(owners)
   local recipe={}
   for i,key in ipairs(owners)do
      local d=type(key)=="table"and key or definition(key)
      recipe[i]={d.sym=="J"and"Joker"or d.sym,d.grade,d.rank,d.key}
   end
   local b,ui=lineup(recipe)
   for i,u in ipairs(b.rosterUnits)do
      local target=recipe[i][3]
      -- Joker spawns at rank one even with the requested promotion.
      if u.sym=="Joker"then
         u.rank=target
         b.rosterSpawnMeta[i].rankOverride=target
         u.needsClassSelect=false
         u.pendingRank=nil
         u.classSelectTargetRank=nil
         u.classSelectBaseStats=nil
      end
      u.x=116+i*20;u.y=240
      u.imprints={}
      u.randomOption=nil;u.randomOptions={}
      u.absorbLV=target==3 and 29 or target==2 and C.evolution.rankThresholds[u.grade][2]or 1
      if target==3 then assert(A.identity(u)==owners[i],"Wrong branch "..owners[i])end
   end
   return b,ui
end

function q.start(b,w)
   -- The game rejects a pending awakening at admission. Supply the level
   -- corresponding to the actual offer sequence, including partners at 0.
   local levels={ [0]=29,30,60,100 }
   for _,u in ipairs(b.rosterUnits)do
      if u.rank==3 and not u.isShadowMinion then
         u.absorbLV=assert(levels[A.stage(u)or 0])
         assert(not A.eligible(u),"Unresolved awakening")
      end
   end
   b.wave.id=w-1;b.endless.wave=w;b.sandboxMode=false
   assert(b:beginBattle(area(),{}),"No admission W"..w)
   local actors={}
   for _,x in ipairs(b.allies)do
      if x.rosterIndex then actors[x.rosterIndex]=x end
   end
   late.warm(b,w)
   return actors,late.single(b)
end

function q.active(u,owner,keys)
   assert(A.identity(u)==owner and u.rank==3,"Wrong deployment "..owner)
   assert((A.stage(u)or 0)==#keys,"Wrong stage "..owner)
   for _,key in ipairs(keys)do assert(A.level(u,key)==#keys,"Missing "..key)end
end

function q.ready(x)
   if x.skill then x.skill.cdT=x.skill.cd;x.skill.ready=true end
end

-- Record the three damage boundaries separately. Multiple hits can share
-- a tick. An afterDamage number alone is not a representable HP loss.
function q.trace(b,e,owner,mate,r,ticks,step,inspect)
   local i=0
   local function actor(x)
      if x==owner then return "owner" end
      if x==mate and mate then return "partner" end
      return "other"
   end
   r.inputs={};r.defended={};r.hits={};r.losses={};r.hurts={};r.incoming={}
   r.casts={};r.basics={};r.params={};r.checked={};r.peakEnemies=#b.enemies;r.peakAllies=#b.allies
   r.start=e.hp;r.maximum=e.maxhp
   r.multiplier=Z.overtime.damageMul(b)
   local function record(stream,x,n,o)
      local a={tick=i,n=n,actor=actor(x),mult=Z.overtime.damageMul(b)}
      for k,v in pairs(type(o)=="table"and o or{})do
         if type(k)=="string"and v==true then a[k]=true end
      end
      stream[#stream+1]=a
      return a
   end
   local function hooks(watch)
      watch(E,"modifyDamageToEnemy",function(field,y,x,n,o)
         if field==b and y==e then record(r.inputs,x,n,o)
         elseif field==b and r.sideInputs then
            record(r.sideInputs,x,n,o).soul=not not(y and y.isSoulSplit)
         end
      end)
      watch(X,"notifyEnemyDamaged",function(y,x,n)
         if y==e then record(r.defended,x,n)end
      end)
      watch(A,"afterDamage",function(field,x,y,n,o)
         if field==b and y==e then record(r.hits,x,n,o)
         elseif field==b and r.sideHits then
            record(r.sideHits,x,n,o).soul=not not(y and y.isSoulSplit)
         end
      end)
      watch(E,"modifyDamageToAlly",function(x,y,n,o)
         if y==e and (x==owner or x==mate)then record(r.incoming,x,n,o)end
      end)
      watch(A,"onHurt",function(field,x,y,n,o)
         if field==b and y==e then
            record(r.hurts,x,n,o)
            r.hurts[#r.hurts].projectile=not not(o and o.projectile)
         end
      end)
      if r.soulContacts then
         local names={[b]="battle",[e]="body",[owner]="owner"}
         if mate then names[mate]="partner"end
         watch(Z.soul_split,"struck",function(...)
            r.soulContacts[#r.soulContacts+1]={tick=i,args=parameters(names,...)}
         end)
      end
      watch(A,"skillBegin",function(x)
         r.casts[#r.casts+1]={tick=i,actor=actor(x)}
      end)
      watch(A,"basicRelease",function(field,x)
         if field==b then addCount(r.basics,actor(x))end
      end)
      local function read(x,id)
         if x==owner and type(id)=="string"then r.params[id]=true end
      end
      watch(A,"has",function(x,id)
         if x==owner and type(id)=="string"then r.checked[id]=true end
      end)
      watch(A,"param",read)
      watch(A,"value",read)
   end
   observed(hooks,function()
      for j=1,ticks do
         i=j
         step(j)
         local hp=e.hp
         b:update(1/60)
         if e.hp~=hp then
            r.losses[#r.losses+1]={tick=j,after=e.hp,loss=hp-e.hp}
         end
         r.peakEnemies=math.max(r.peakEnemies,#b.enemies)
         r.peakAllies=math.max(r.peakAllies,#b.allies)
         if inspect then inspect(j)end
         if b.mode~="battle"or e.hp<=0 then break end
      end
   end)
   r.ticks=i;r.final=e.hp;r.elapsed=b._waveTimeAcc
   r.finalMax=e.maxhp
   return r
end
end
