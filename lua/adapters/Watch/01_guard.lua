-- Restrict this dedicated process to the loaded title settings. No persistent run.
do
local function mute(name,value)
   return function()
      W.muted[name]=(W.muted[name]or 0)+1
      return value
   end
end
-- The achievement sink remains disabled. Read only a complete result packet
-- when the game delivers one here, without dispatching any battle callback.
local function waveNotice(...)
   W.muted.achievement=(W.muted.achievement or 0)+1
   if not W.inBattle then return end
   for i=1,select("#",...)do
      local x=select(i,...)
      if type(x)=="table"and type(rawget(x,"waveId"))=="number"and type(rawget(x,"victory"))=="boolean"then
         if W.notice then W.repeated=true end
         W.notice={wave=x.waveId,victory=x.victory,duration=rawget(x,"duration"),deaths=rawget(x,"allyDeaths")}
         return
      end
   end
end
local fs=assert(love.filesystem)
local function quiet()
   for _,key in ipairs({"write","append","remove","createDirectory"})do fs[key]=mute("filesystem",true)end
   local save=package.loaded["src.save"]
   if type(save)=="table"then save.save=mute("save",true)end
end
quiet()
local tag="AutoBoundWatch"
local refs={}
local function guard(t,k,fn)
   t[k]=fn
   refs[#refs+1]={t,k,fn}
end
function W.protectInput()
   W.filterInput(guard)
end
function W.isolate()
   assert(not W.isolated and phase=="menu","Start from a fresh title")
   local save=assert(package.loaded["src.save"])
   local endless=assert(package.loaded["src.game.endless"])
   local achievements=assert(package.loaded["src.game.achievements"])
   assert(type(save.save)=="function"and type(endless.noteDefeat)=="function","Missing save guard")
   assert(type(__slotTakeRunCheckpoint)=="function"and type(__slotRunCheckpointTick)=="function","Missing checkpoint guard")
   fs.setIdentity(tag)
   assert(fs.getIdentity()==tag,"Separate filesystem unavailable")
   guard(fs,"setIdentity",function(k)
      if k==tag then return true end
      W.muted.identity=(W.muted.identity or 0)+1
      return false
   end)
   for _,key in ipairs({"write","append","remove","createDirectory"})do guard(fs,key,mute("filesystem",true))end
   guard(save,"save",mute("save",true))
   guard(_G,"__slotTakeRunCheckpoint",mute("checkpoint",false))
   guard(_G,"__slotRunCheckpointTick",mute("checkpointTick",false))
   for _,key in ipairs({"noteDefeat","setSlot","clearSlot","markTribesSeen"})do
      guard(endless,key,mute("record",nil))
   end
   for key,fn in pairs(achievements)do
      if type(fn)=="function"and type(key)=="string"and
         (key:match("^on%u")or key=="unlock"or key=="update")then
         guard(achievements,key,key=="onWaveEnd"and waveNotice or mute("achievement",nil))
      end
   end
   local report=package.loaded["src.game.run_report"]
   local drop=mute("report",nil)
   if type(report)=="table"then
      for key,fn in pairs(report)do if type(fn)=="function"then guard(report,key,drop)end end
   end
   guard(package.loaded,"src.game.run_report",setmetatable({},{__index=function()return drop end}))
   W.isolated=true
   W.record("guard",{identity=tag})
   if W.resume then
      W.check()
      assert(W.prepareContinuation,"No private slot adapter")()
   end
end
function W.check()
   assert(W.isolated and fs.getIdentity()==tag,"Session isolation lost")
   for _,entry in ipairs(refs)do
      assert(rawequal(entry[1][entry[2]],entry[3]),"Session guard changed")
   end
end
end
