-- Slotbound | table export via LÖVE's normal startup sequence.
-- Reads selected public module tables. Never calls a gameplay action.
local base = require("lovely").mod_dir .. "/"
local function note(line)
  local f=assert(io.open(base.."status.txt","a")); f:write(line,"\n"); f:close()
end
local allow={
 "src.data.awakening","src.data.constants","src.data.faction","src.data.randomoption","src.data.skill",
 "src.game.awakening","src.game.battlefield","src.game.bossSkill","src.game.cores","src.game.endless",
 "src.game.enemy_skills","src.game.item","src.game.promotion","src.game.promotion_stats","src.game.quest",
 "src.game.slot","src.game.stone","src.game.unit_abilities","src.game.machines","src.game.combat","src.game.power","src.game.luck"
}
local function clean(s)
 return not s:lower():find("token",1,true) and not s:lower():find("password",1,true)
    and not s:lower():find("steam",1,true) and not s:lower():find("secret",1,true)
    and not s:lower():find("account",1,true) and not s:lower():find("profile",1,true)
    and not s:lower():find("savegame",1,true) and not s:lower():find("userdata",1,true)
    and not s:lower():find("leaderboard",1,true) and not s:lower():find("session",1,true)
    and not s:lower():find("analytics",1,true) and not s:lower():find("credential",1,true)
    and not s:lower():find("runid",1,true) and not s:lower():find("playername",1,true)
end
local function safe(s)
 return (s:gsub("%%","%%25"):gsub("[%z\1-\31\127]",function(x)return ("%%%02X"):format(x:byte()) end))
end
local function collect()
 local out=assert(io.open(base.."tables.tsv.tmp","wb"))
 local function row(...) out:write(table.concat({...},"\t"),"\n") end
 row("slotbound_catalog","1", tostring(love._version or ""), tostring(jit and jit.version or ""))
 local seen,queue,depth={},{},{}
 local function ref(v,d)
  if seen[v] then return seen[v] end
  local id=#queue+1
  if id>60000 or d>28 then error("table limit") end
  seen[v]=id;queue[id]=v;depth[id]=d;return id
 end
 local blocked={[_G]=true,[package]=true,[package.loaded]=true,[love]=true}
 for k,v in next,package.loaded do
  if type(k)=="string" and k:match("^src%.[%w_%.]+$") and clean(k) then row("module",k,type(v)) end
 end
 for _,k in ipairs(allow) do
  local v=rawget(package.loaded,k)
  if type(v)=="table" and not blocked[v] then row("root",k,ref(v,0)) else row("absent",k,type(v)) end
 end

 local function public(name)
  local m=rawget(package.loaded,name)
  if type(m)=="table" then return m end
  return {}
 end
 local function query(module,name,...)
  local fn=rawget(public(module),name)
  if type(fn)~="function" then return nil end
  local ok,v=pcall(fn,...)
  if ok then return v end
  row("unavailable",module,name)
 end
 local function save(name,t)
  if type(t)=="table" then row("root",name,ref(t,0))
  else row("absent",name,type(t)) end
 end
 save("catalog.unlocks",public("src.ui.upgrade")._unlockNodeFor)
 local items=query("src.game.item","getAll")
 save("catalog.shop",items)
 local weights={}
 for w=1,1000 do
  local v=query("src.game.item","weightsForWave",w)
  if type(v)~="table" then break end
  weights[w]=v
 end
 save("catalog.shopWeights",weights)
 local ids=query("src.game.cores","getIds")
 save("catalog.coreIds",ids)
 local cores={}
 for k,v in next,ids or {} do
  local id=type(v)=="string" and v or k
  local def=query("src.game.cores","getById",id)
  if type(def)=="table" then cores[id]=def end
 end
 save("catalog.cores",cores)
 local fac={}
 for _,k in next,public("src.data.faction").ids or {} do
  fac[k]=query("src.data.faction","getSynergyDef",k)
 end
 save("catalog.factions",fac)
 for _,mn in ipairs({"src.data.language","src.ui.collection","src.game.machines","src.game.combat","src.game.power","src.game.luck","src.ui.upgrade"}) do
  local fields={}
  for k,v in next,public(mn) do
   if type(k)=="string" and clean(k) then fields[k]=type(v) end
  end
  save("interface."..mn,fields)
 end


 local lang=public("src.data.language")
 local labelKeys={"unitNameMap","unitNameAliasKeys","unitNameDisplayMap","classTypeMap","itemNameMap","coreNameMap","stoneNameMap","questNameMap","imprintNameMap","randomOptionNameMap","gradeLabelMap","enemyNameMap"}
 for _,k in ipairs(labelKeys) do
   if type(lang[k])=="table" then save("label."..k,lang[k]) end
 end
 local text,groups={},{}
 for k,v in next,lang.en or {} do
   if type(k)=="string" and clean(k) then
    local prefix=k:match("^[%w_]+") or "other"
    if k:find(".",1,true) then groups[prefix]=(groups[prefix] or 0)+1 end
    if type(v)=="string" and (k:match("^unit%.") or k:match("^skill%.") or k:match("^imprint%.")
     or k:match("^core%.") or k:match("^item%.") or k:match("^quest%.") or k:match("^stone%.")
     or k:match("^awakening%.") or k:match("^synergy%.") or k:match("^randomOption%.") or k:match("^faction%.")
     or k:match("^enemy%.name%.") or k:match("^grade%.") or k:match("^upgrade%.name%.")
     or k:match("^random_option%.") or k:match("^upgrade_.*_name$") or k:match("^upgrade_.*_desc$") or k:match("^upgrade_.*_stat$")
     or k:match("^endless_tribe_") or k:match("^endless_elite_") or k:match("^endless_gatekeeper_")) then text[k]=v end
   end
 end
 save("label.en",text)
 save("label.groups",groups)
 local stage={}
 for _,v in next,items or {} do
  if type(v)=="table" and v.id then
   local fits=query("src.game.item","isAvailableForStage",v,1)
   if type(fits)=="boolean" then stage[v.id]=fits end
  end
 end
 save("catalog.stage1Check",stage)
 local sample={}
 for _,key in ipairs({"isDoorWave","isGatekeeperWave","bossStepAt","eliteCount","depthOf"}) do
   local values={}
   for w=1,1000 do
    local x=query("src.game.endless",key,w)
    if type(x)~="number" and type(x)~="boolean" then break end
    values[w]=x
   end
   if #values>0 then sample[key]=values end
 end
 save("catalog.waveQueries",sample)

 local sig={}
 local function signature(sym,grade)
  local id=query("src.game.battlefield","signatureImprint",sym,grade)
  if type(id)=="table" then id=id.id end
  if type(id)=="string" then return id end
  local r=query("src.game.battlefield","signatureImprint",{sym=sym,symbol=sym,grade=grade})
  if type(r)=="table" then r=r.id end
  if type(r)=="string" then return r end
 end
 local symbols=public("src.data.constants").slot or {}
 for sym in next,symbols.symbolWeights or {} do
  local byGrade={}
  for grade in next,(public("src.data.constants").imprint or {}).slots or {} do
   if grade~="special" then
    local id=signature(sym,grade)
    if type(id)=="string" then byGrade[grade]=id end
   end
  end
  sig[sym]=byGrade
 end
 local j=signature("Joker","special")
 if type(j)=="string" then sig.Joker={special=j} end
 save("catalog.signatures",sig)
 local i,count=1,0
 while i<=#queue do
  local t=queue[i]
  for k,v in next,t do
   local kt,vt=type(k),type(v)
   if (kt=="number" or (kt=="string" and #k<256 and clean(k))) and k~="_G" and k~="__index" and k~="__newindex" then
    local value=""
    if vt=="string" then
      if #v>2048 or v:find("%z") or v:find("^[A-Za-z]:[/\\]") then vt="omitted"
      else value=safe(v) end
    elseif vt=="table" then
      if blocked[v] then vt="omitted" else value=ref(v,depth[i]+1) end
    elseif vt=="boolean" then value=tostring(v)
    elseif vt=="number" then value=("%.17g"):format(v)
    end
    row("field",i,kt,safe(tostring(k)),vt,value)
    count=count+1
    if count>500000 then error("field limit") end
   else row("skip",i,kt) end
  end
  i=i+1
 end
 row("end",#queue,count)
 assert(out:close())
 assert(os.rename(base.."tables.tsv.tmp",base.."tables.tsv"))
 note("complete")
end
note("boot")
local timer=assert(love.timer)
local original=timer.step
local calls=0
local function step(...)
 local dt=original(...)
 calls=calls+1
 if calls==60 then
  timer.step=original
  local ok,err=pcall(collect)
  if not ok then pcall(note,"failed: "..tostring(err):sub(1,200)) end
 end
 return dt
end
timer.step=step
return true
