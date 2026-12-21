-- The fast-forward UI and the upgrade getter are different paths. Exercise
-- the battle-speed level on the private field without calling the preference
-- setter, cycle, the mouse handler or any save code.
do
local function keys(api)
   local allowed={}
   local ju=require("jit.util")
   for _,fn in ipairs({api.level,api.cycle,api.restore})do
      for i=1,ju.funcinfo(fn).gcconsts or 0 do
         local key=ju.funck(fn,-i)
         if type(key)=="string"and key:match("^[_%a][_%w]*$")then
            local name=key:lower()
            if name:find("speed",1,true)or name:find("fastforward",1,true)then allowed[key]=true end
         end
      end
   end
   return sortedKeys(allowed)
end
local function selectLevel(b,api,rate,fields)
   local before=api.level(b)
   if before==rate then return "existing"end
   local flag,selector
   for _,key in ipairs(fields)do
      if key=="battleFastForward"then flag=key end
      if key=="battleFastForwardLevel"then selector=key end
   end
   -- This private object can require both the Boolean and the numeric
   -- level. Save the raw values, including nil, until the end of combat.
   if flag and selector then
      local oldFlag,oldLevel=rawget(b,flag),rawget(b,selector)
      rawset(b,flag,rate>1);rawset(b,selector,rate)
      local function release()
         rawset(b,flag,oldFlag);rawset(b,selector,oldLevel)
      end
      local ok,level=pcall(api.level,b)
      if ok and level==rate then return "both",release end
      release()
   end
   for _,key in ipairs(fields)do
      if b[key]==nil or type(b[key])=="number"then
         local old=rawget(b,key)
         rawset(b,key,rate)
         local ok,read=pcall(api.level,b)
         if ok and read==rate then return key,old end
         rawset(b,key,old)
      end
   end
   return "unavailable"
end
function Tempo.observeSpeed(set,b,t)
   local api=assert(Z.battle_speed)
   local v={levelReads=0,steps=0,multiplier=0,outer=0,inner=0,sub=0}
   local update,level,steps,mul=b.update,api.level,api.steps,api.multiplier
   local ownUpdate,prior=rawget(b,"update")
   t.speed=v
   v.fields=keys(api)
   local function numbers(...)
      local out={}
      for j=1,select("#",...)do
         local x=select(j,...)
         out[j]=type(x)=="number"and x or type(x)
      end
      return out
   end
   local function collectSteps(...)
      v.firstSteps=numbers(...)
      return ...
   end
   local function collectMultiplier(...)
      v.firstMultiplier=numbers(...)
      return ...
   end
   set(api,"steps",function(obj,...)
      if obj==b then
         v.steps=v.steps+1
         if not v.firstSteps then return collectSteps(steps(obj,...))end
      end
      return steps(obj,...)
   end)
   set(api,"multiplier",function(obj,...)
      if obj==b then
         v.multiplier=v.multiplier+1
         if not v.firstMultiplier then return collectMultiplier(mul(obj,...))end
      end
      return mul(obj,...)
   end)
   set(api,"level",function(obj,...)
      if obj==b then v.levelReads=v.levelReads+1 end
      return level(obj,...)
   end)
   set(b,"update",function(obj,dt,...)
      if obj==b and b.mode=="battle"then
         if not v.selection then
            v.previous=level(b)
            if t.mode=="native"then
               v.selection,prior=selectLevel(b,api,t.rate,v.fields)
            else v.selection="unchanged"end
            v.selected=level(b)
         end
         if b._speedSubStep then
            v.inner=v.inner+1
            v.sub=v.sub+dt
         else
            v.outer=v.outer+1
         end
      end
      return update(obj,dt,...)
   end)
   return function()
      rawset(b,"update",ownUpdate)
      if v.selection=="both"then prior()end
      for _,key in ipairs(v.fields)do
         if v.selection==key then rawset(b,key,prior)end
      end
   end
end
end
