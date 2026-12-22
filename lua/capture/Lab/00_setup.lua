-- Non-interactive game mechanics tests for Slotbound. English labels are presentation only.
-- All test inputs are declared in this folder. No input events, save files or score APIs.
local base=require("lovely").mod_dir.."/"
local function status(msg)
  local file=assert(io.open(base.."status.txt","a"))
  file:write(msg,"\n"); file:close()
end
local function quote(s)
  return '"'..s:gsub('[%z\1-\31\\"]',function(x)
    if x=='"' then return '\\"' elseif x=='\\' then return '\\\\' end
    return ("\\u%04x"):format(x:byte())
  end)..'"'
end
local function json(v,stack)
  local typ=type(v)
  if typ=="number" then
    if v==-math.huge or v==math.huge or v~=v then return '{"$nonfinite":'..quote(tostring(v))..'}' end
    return ("%.17g"):format(v)
  end
  if typ=="boolean" then return tostring(v) end
  if typ=="nil" then return "null" end
  if typ=="string" then return quote(v) end
  if typ~="table" then error("unsupported type: "..typ) end
  stack=stack or {}
  if stack[v] then error("Cyclic result") end
  stack[v]=true
  local count,upper,keys=0,0,{}
  local arr=true
  for k in next,v do
    keys[#keys+1]=k; count=count+1
    if type(k)~="number" or k<=0 or k~=math.floor(k) then arr=false else upper=math.max(upper,k) end
  end
  local out={}
  if arr and count>0 and count==upper then
    for i=1,upper do out[i]=json(v[i],stack) end
    stack[v]=nil
    return "["..table.concat(out,",").."]"
  end
  table.sort(keys,function(a,b)return tostring(a)<tostring(b)end)
  for i,k in ipairs(keys) do
    assert(i==1 or tostring(keys[i-1])~=tostring(k),"Ambiguous JSON key")
    out[i]=quote(tostring(k))..":"..json(v[k],stack)
  end
  stack[v]=nil
  return "{"..table.concat(out,",").."}"
end

local function module(name)
  local m=rawget(package.loaded,"src."..name)
  assert(type(m)=="table","Missing module "..name)
  return m
end
-- All module lookups are deferred until LÖVE has initialized the game.
local E=module("game.endless")
local C=module("data.constants")
local A=module("game.awakening")
local P=module("game.power")
local F=module("data.faction")
local B=module("game.battlefield")
local M=module("game.machines")
local S=module("game.slot")
local K=module("game.cores")
local I=module("game.item")
local Q=module("game.quest")
local T=module("game.stone")
local R=module("data.randomoption")
local G=module("game.promotion")
local H=module("game.promotion_stats")
local D=module("data.skill")
local function copy(v,seen)
  if type(v)~="table" then return v end
  seen=seen or {}; if seen[v] then return seen[v] end
  local clone={};seen[v]=clone
  for k,w in next,v do clone[k]=copy(w,seen) end
  return clone
end
local function take(t,keys)
  local o={}
  for key in keys:gmatch("[^ ]+") do o[key]=t[key] end
  return o
end

local L=module("game.luck")
local Z=module("game.combat")
local U=module("game.unit_abilities")
local X=module("game.bossSkill")
local Y=module("game.enemy_skills")
local suites={}
local function map(values,fn)
  local obj={}
  for _,v in ipairs(values) do obj[tostring(v)]=fn(v) end
  return obj
end
local function seq(a,b,fn)
  local obj={}
  for i=a,b do obj[#obj+1]=assert(fn(i)) end
  return obj
end
local function sortedKeys(t)
  local a={}
  for key in pairs(t) do a[#a+1]=key end
  table.sort(a)
  return a
end
local function area()
  return {x=0,y=0,w=1000,h=400,width=1000,height=400,left=0,top=0,right=1000,bottom=400,cx=500,cy=200}
end
-- Each scenario starts from a fresh battlefield. The stub only supplies layout,
-- loaded assets and an empty inventory. Never use the live menu's battlefield.
local function field(w)
  local ui={scale=1,stage=1,stageIndex=1,w=1280,h=720,assets=module("data.assets"),
            jungsuBalance=0,_itemPurchased={}}
  local b=B.new(ui)
  b.assets=ui.assets
  b.sandboxMode=true
  b.stage=1
  b.difficulty=3
  b.wave.id=w-1
  b.endless={active=true,stage=1,wave=w,seed=42}
  return b,ui
end
local function battle(w)
  local b=field(w)
  b.wave.id=w
  return b
end
local function board(s)
  local grid={}
  for i=1,3 do
    grid[i]={}
    for j=1,3 do
      local k=3*(i-1)+j
      grid[i][j]=s:sub(k,k)
    end
  end
  return grid
end
local symbols={"W","A","S","M","H","D","Joker"}
local grades={"normal","advanced","rare","legendary","prism","special"}
local function options(b,sym,rank,obj)
  local grade=sym=="Joker" and "special" or C.unitGrades.order[obj.g]
  assert(grade and obj.id and obj.name,"Incomplete class option")
  return {grade=grade,rankOverride=rank,subclass=obj.id,subclassKey=obj.id,subclassName=obj.name}
end
local function addUnit(b,sym,rank,obj)
  local opts=options(b,sym,rank,obj)
  b:spawn(sym,1,opts)
  -- Spawn may grant a random option even with an empty input list.
  -- Clear it on this private fixture before the battle constructs the unit.
  local meta=assert(b.rosterSpawnMeta[#b.rosterSymbols])
  meta.randomOption=nil
  meta.randomOptions={}
  return meta
end
local function details(options)
  local t={}
  for i,d in ipairs(options or {}) do t[i]=take(d,"id name asset g maxG faction") end
  return t
end
local function skillIds(u)
  local ids={}
  for i,s in ipairs(D.getSkillsForUnit(u)) do ids[i]=assert(s.id) end
  return ids
end
local function addCount(map,key,n)
  map[key]=(map[key] or 0)+(n or 1)
end
local function idOf(v)
  if type(v)=="table" then return v.id end
  return v
end
