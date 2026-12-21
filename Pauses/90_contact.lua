-- Isolate delays between the 1/60 input clock and the simulated battle clock.
-- Save events and scalar field changes. The target cannot die in this fixture.
do
local function scalar(field)
   local values={}
   for k,v in pairs(field)do
      if type(k)=="string" and (type(v)=="number"or type(v)=="boolean")then values[k]=v end
   end
   return values
end
local function changes(before,after)
   local delta={}
   for k,v in pairs(before)do
      if v~=after[k] then delta[k]={before=v,after=after[k]} end
   end
   for k,v in pairs(after)do
      if before[k]==nil then delta[k]={after=v}end
   end
   return delta
end
local function actor(c,id,w)
   local sym,grade,slot="H","normal",2
   if id=="paladin"then sym,grade,slot="D","rare",1 end
   if id=="savage"then grade="advanced" end
   local m=module("data.awakening").units[id]
   local rank=3
   if m then
      sym,grade=m.sym,m.grade
   else
      m=assert(G.getPromotionOptions(spawnForm(sym,grade,1),2)[slot])
      rank=2
   end
   -- Some branches use a sprite key distinct from the class name.
   local key=rank==3 and m.key or m.id
   local b=field(1)
   b:spawn(sym,1,{grade=grade,rankOverride=rank,subclass=key,subclassKey=key,subclassName=m.name})
   b.rosterSpawnMeta[1].randomOption=nil;b.rosterSpawnMeta[1].randomOptions={}
   b.wave.id=w-1;b.endless.wave=w;b.sandboxMode=false
   assert(b:beginBattle(area(),{}))
   late.warm(b,w)
   return b,b.allies
end
local function trial(c,id,w,mute)
   local b,list=actor(c,id,w)
   local x,e=list[1],late.single(b)
   assert(x.skill,"No active skill for "..id)
   x.maxhp=1e22;x.hp=x.maxhp;x._baseMaxHP=x.hp
   e.maxhp=1e22;e.hp=e.maxhp;e._baseMaxHP=e.hp
   local r={wave=w,actor=id,skill=idOf(x.primarySkillDef),muted=mute,entry=b._waveTimeAcc,
            ticks=700,starts={},hits={},stalls={},other={},actorHP=x.hp,target=e.kind}
   local step=0
   local function hook(watch)
      watch(A,"skillBegin",function(u)
         if u==x then r.starts[#r.starts+1]=step end
      end)
      watch(A,"afterDamage",function(field,u,t,n,o)
         if field==b and u==x and t==e then
            r.hits[#r.hits+1]={tick=step,n=n,basic=not not(o and o.basicAttack)}
         end
      end)
   end
   observed(hook,function()
      local prior=scalar(b)
      for i=1,r.ticks do
         step=i
         x.x=440;x.y=240;e.x=455;e.y=240
         if mute then
            x.skill.cdT=0;x.skill.ready=false
            if id=="W09"then x.skill.flashCharge=0 end
         elseif i==24 then x.skill.cdT=x.skill.cd;x.skill.ready=true end
         local before=scalar(b)
         b:update(1/60)
         local dt=b._waveTimeAcc-before._waveTimeAcc
         assert(b.mode=="battle"and x.hp>0 and e.hp>0)
         if dt==0 then
            local a=r.stalls
            local prev=a[#a]
            if not prev or prev.last~=i-1 then
               prev={first=i,clock=b._waveTimeAcc,trigger=changes(prior,before),frames={}}
               a[#a+1]=prev
            end
            prev.last=i
            prev.frames[#prev.frames+1]=changes(before,scalar(b))
         elseif math.abs(dt-.95/60)>1e-8 then
            r.other[#r.other+1]={tick=i,dt=dt}
         end
         prior=before
      end
   end)
   r.exit=b._waveTimeAcc
   return r
end
late.register("pauses",function(c)
   local out={}
   for _,w in ipairs({1,1000})do
      for _,id in ipairs({"W09","H01","axe","H02","paladin","D05","M09","savage","H04"})do
         for _,mute in ipairs({false,true})do
            local key=w.."/"..id..(mute and "/muted" or "/active")
            status("pause "..key)
            out[key]=seeded(911,trial,c,id,w,mute)
         end
      end
   end
   return out
end)
end
