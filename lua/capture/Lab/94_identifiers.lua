-- Only keep exact identifiers already present in the Stage 1 dictionaries.
-- A literal used by a function is a lead for testing, never proof of activation.
do
local ju=require("jit.util")
local function catalogNames()
 local keep={}
 local function register(key,category,id)
   if type(key)~="string" or #key<3 then return end
   keep[key]=keep[key]or {}
   keep[key][category..":"..id]=true
 end
 for k,def in pairs(D.definitions)do
   register(k,"skill",k)
   if def.runtime then register(def.runtime.kind,"skill",k)end
 end
 for k in pairs(C.imprint.definitions)do register(k,"imprint",k)end
 for k in pairs(module("data.awakening").candidates)do register(k,"awakening",k)end
 for _,k in ipairs(K.getIds())do register(K.getById(k).key,"core",k)end
 for _,k in ipairs(stageItems())do register(I.getById(k).key,"item",k)end
 for _,d in ipairs(T.getAll())do register(d.key,"stone",d.id)end
 for _,k in ipairs(F.ids)do register(k,"faction",k)end
 return keep
end
suites.callback_links=function()
 local keep=catalogNames()
 local members={}
 local function inspect(f,key)
   if type(f)~="function" or debug.getinfo(f,"S").what~="Lua"then return end
   local info=ju.funcinfo(f)
   local links={}
   for i=1,info.gcconsts or 0 do
      local k=ju.funck(f,-i)
      if type(k)=="string" and keep[k]then links[k]=sortedKeys(keep[k])end
   end
   members[key]={arguments=info.params,vararg=info.isvararg or false,references=links}
 end
 local function methods(obj,prefix,n)
   if type(obj)~="table"then return end
   for k,v in next,obj do
     if type(k)=="string" and k:match("^[%a_][%w_]*$")then
       if type(v)=="function"then inspect(v,prefix.."."..k)
       elseif n>0 and type(v)=="table"then methods(v,prefix.."."..k,n-1)end
     end
   end
 end
 local s,b,ui=labSlot()
 for name,m in pairs({awakening=A,combat=Z,core=K,luck=L,abilities=U,boss=X,enemy=Y})do methods(m,name,1)end
 for name,m in pairs({item=I,slot=S,stone=T,quest=Q,battlefield=B,endless=E,skill=D,machines=M,power=P,
                       faction=F,trait=R,promotion=G,stats=H})do methods(m,name,0)end
 for name,m in pairs({field=b,reels=s})do
    methods(m,name,0)
    local mt=getmetatable(m)
    if mt then methods(mt.__index,name,0)end
 end
 for _,name in ipairs({"onWin","onSpinEnd","onWitchTorchComplete","onBlastComplete","onNudgeComplete",
                         "onPostEvaluate","onPreRevealOutcome","onDoubleLedgerCascadeComplete","onTricksterCubeComplete"})do inspect(_G.slot[name],"installed.slot."..name)end
 for _,name in ipairs({"onAbsorb","onCoinEvent","onSymbolsChange","onWaveEnd"})do inspect(_G.battlefield[name],"installed.field."..name)end
 return members
end
end
