-- Retain title settings. Session data may go only to the private run folder.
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
local snapshot
function W.privateCheckpoint()
   W.check()
   local b=assert(W.b)
   assert(W.started and not W.inBattle and not W.pending and not W.done and b.mode=="spin"
          and not b.gameOver and b.wave.id==W.closed and W.closed==W.wave and W.hp>0,
          "Unsafe checkpoint request")
   local previous=__slotRunCheckpoint
   snapshot()
   W.check()
   local data=__slotRunCheckpoint
   assert(type(data)=="table"and data~=previous and data.version==1 and data.stage==1 and data.difficulty==3
          and data.wave==W.closed+1 and data.state.machine=="nudge"
          and data.state.battlefield.baseHP==W.hp and data.state.endless.seed==b.endless.seed,
          "Game did not supply a new Stage 1 checkpoint")
   return data
end
local function prepareContinuation(endless)
   local source=assert(W.privateSlot)
   assert(source.stage==1 and source.difficulty==3 and source.wave==W.resume.after+1
          and source.state.machine=="nudge"and source.state.battlefield.baseHP==W.resume.hp,
          "Unexpected private continuation")
   guard(endless,"slot",function(stage)
      if stage==1 then return source end
   end)
   guard(endless,"slots",function()return {[1]=source}end)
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
   snapshot=__slotTakeRunCheckpoint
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
      prepareContinuation(endless)
   end
end
function W.check()
   assert(W.isolated and fs.getIdentity()==tag,"Session isolation lost")
   for _,entry in ipairs(refs)do
      assert(rawequal(entry[1][entry[2]],entry[3]),"Session guard changed")
   end
end
end
W.onTitle=W.isolate
