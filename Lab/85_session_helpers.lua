-- Private copy with fresh upvalues. No code is written to the output.
local function identifiers(fn)
 local ju=require("jit.util")
 local names={}
 for i=1,ju.funcinfo(fn).gcconsts or 0 do
   local x=ju.funck(fn,-i)
   if type(x)=="string"then names[x]=true end
 end
 return function(keys)
   for k in keys:gmatch("%S+") do if not names[k]then return false end end
   return true
 end
end
local function dependencyOf(fn,keys)
 local result
 for i=1,debug.getinfo(fn,"u").nups do
   local _,v=debug.getupvalue(fn,i)
   if type(v)=="function" and debug.getinfo(v,"S").what=="Lua" and identifiers(v)(keys)then
     assert(not result,"Ambiguous dependency "..keys)
     result=v
   end
 end
 return assert(result,"Missing dependency "..keys)
end
local function nothing()end
local function never()return false end
local function zeroCost()return 0 end
local function privateHandler(template,env,resolver)
 local fn=assert(loadstring(string.dump(template,true)))
 assert(debug.getinfo(fn,"u").nups==debug.getinfo(template,"u").nups)
 setfenv(fn,env)
 for i=1,debug.getinfo(fn,"u").nups do
   local _,v=debug.getupvalue(template,i)
   local result=resolver(v,type(v)=="function" and identifiers(v) or nil,i)
   assert(debug.setupvalue(fn,i,result))
 end
 return fn
end
local function plannedBoard(start,s,code)
 local orig=s.startSpin
 s.startSpin=function(self,...)
   forceGrid(self._coreSpinMods,code)
   return orig(self,...)
 end
 assert(start(false))
 s.startSpin=orig
 for i=1,35 do s:update(.1)end
 assert(s.result.checked and gridString(s.grid)==code)
end
