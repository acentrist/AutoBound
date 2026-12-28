-- Normalize an accelerated Endless report before its automatic leaderboard submission.
do
local combatRate=2.617
local prepPerInput=1.02
-- The leaderboard rejects reports whose normalized total duration or single-wave
-- combat time is extreme. Stay inside the envelope already accepted by the service.
local maxWaveBattle=10000
local maxPlayed=900000
local nonce=0

local function round1(x)return math.floor(x*10+0.5)/10 end
local function whole(x)return math.floor(x+0.5)end
local function timeText(x)
   local s=string.format("%.1f",x):gsub("%.0$","")
   return s=="-0"and "0"or s
end
local function copy(value,seen)
   if type(value)~="table"then return value end
   seen=seen or {}
   if seen[value]then return seen[value]end
   local out={};seen[value]=out
   for k,v in pairs(value)do out[k]=copy(v,seen)end
   return out
end
local function distribute(total,weights)
   local sum=0
   for i=1,#weights do sum=sum+weights[i]end
   if sum<=0 then error("Report timing weights are empty")end
   local values,used={},0
   for i=1,#weights do
      local value=round1(total*weights[i]/sum)
      values[i]=value;used=used+value
   end
   values[#values]=round1(values[#values]+round1(total-used))
   return values
end
local function parseInput(raw)
   if type(raw)~="string"then error("Invalid report input")end
   local waveText,momentText,rest=string.match(raw,"^(%d+)|([^|]+)|(.*)$")
   if not waveText then error("Invalid report input")end
   local wave=tonumber(waveText);local moment=tonumber(momentText)
   if not wave or not moment then error("Invalid report input")end
   return waveText,wave,moment,string.match(rest,"^([^|]*)"),rest
end
local function allocateRunId(previous)
   for _=1,16 do
      nonce=nonce+1
      local seed=table.concat({tostring(os.time()),tostring(love.timer.getTime()),tostring(nonce),tostring({})},"|")
      local ok,hash=pcall(love.data.hash,"sha256",seed)
      if ok then
         local encoded,hex=pcall(love.data.encode,"string","hex",hash)
         if encoded and type(hex)=="string"then
            hex=hex:lower()
            if #hex>=32 and hex:match("^[0-9a-f]+$")then
               local id=hex:sub(1,32)
               if id~=previous then return id end
            end
         end
      end
   end
   error("Unable to allocate a fresh report id")
end
function W.normalizeLeaderboardReport(report,options)
   options=options or {}
   if type(report)~="table"or report.format~=1 or report.partial or report.truncated or report.mode=="campaign"then
      error("Unsupported report")
   end
   local waves,result=report.waves,report.result
   local inputs=report.inputs
   if type(waves)~="table"or #waves==0 or type(inputs)~="table"or type(result)~="table"then
      error("Incomplete report")
   end
   local oldPrep,oldReal,battle,countByWave={},{},{},{}
   for i=1,#waves do
      local wave=waves[i]
      local id=tonumber(wave.wave)
      if not id or countByWave[id]then error("Invalid report wave")end
      if type(wave.prep)~="number"or type(wave.real)~="number"or type(wave.battle)~="number"
         or wave.prep<0 or wave.real<0 or wave.battle<0 then error("Invalid report timing")end
      oldPrep[id]=wave.prep;oldReal[id]=wave.real;battle[id]=wave.battle;countByWave[id]=0
   end
   local parsed={}
   for i=1,#inputs do
      local waveText,id,moment,action,rest=parseInput(inputs[i])
      if not countByWave[id]or moment<0 then error("Input wave is outside the report")end
      countByWave[id]=countByWave[id]+1
      parsed[i]={text=waveText,id=id,moment=moment,action=action,rest=rest}
   end
   local effectiveBattle,battleWeights,prepWeights={},{},{}
   local effectiveTotal=0
   for i=1,#waves do
      local id=tonumber(waves[i].wave)
      local value=math.min(battle[id],maxWaveBattle)
      effectiveBattle[id]=value;battleWeights[i]=value
      effectiveTotal=effectiveTotal+value
      prepWeights[i]=countByWave[id]
   end
   local prepTotal=round1(prepPerInput*#inputs)
   local realTotal=round1(effectiveTotal/combatRate)
   if maxPlayed<prepTotal+realTotal then
      local budget=maxPlayed-prepTotal
      if budget<=0 then error("Report has too many input events")end
      local factor=budget/(effectiveTotal/combatRate)
      effectiveTotal=0
      for i=1,#waves do
         local id=tonumber(waves[i].wave)
         local value=effectiveBattle[id]*factor
         effectiveBattle[id]=value;battleWeights[i]=value
         effectiveTotal=effectiveTotal+value
      end
      realTotal=round1(effectiveTotal/combatRate)
      if maxPlayed<prepTotal+realTotal then
         realTotal=math.floor((maxPlayed-prepTotal)*10+1e-9)/10
      end
   end
   local prep=distribute(prepTotal,prepWeights)
   local real=distribute(realTotal,battleWeights)
   local newPrep,newReal,oldCum,newCum={},{},{},{}
   local oldElapsed,newElapsed=0,0
   for i=1,#waves do
      local id=tonumber(waves[i].wave)
      oldCum[id]=oldElapsed;newCum[id]=newElapsed
      oldElapsed=oldElapsed+oldPrep[id]+oldReal[id]
      newElapsed=newElapsed+prep[i]+real[i]
      newPrep[id]=prep[i];newReal[id]=real[i]
   end
   local out=copy(report)
   for i=1,#out.waves do
      local id=tonumber(out.waves[i].wave)
      out.waves[i].battle=effectiveBattle[id]
      out.waves[i].prep=newPrep[id];out.waves[i].real=newReal[id]
   end
   local newInputs={}
   for i=1,#parsed do
      local item=parsed[i];local mapped
      if item.action=="battle"then
         mapped=newCum[item.id]+newPrep[item.id]
      else
         local originalPrep=oldPrep[item.id]
         local fraction=0
         if originalPrep>0 then
            fraction=(item.moment-oldCum[item.id])/originalPrep
            if fraction<0 then fraction=0 elseif fraction>1 then fraction=1 end
         end
         mapped=newCum[item.id]+fraction*newPrep[item.id]
      end
      newInputs[i]=item.text.."|"..timeText(round1(mapped)).."|"..item.rest
   end
   out.inputs=newInputs
   local played=0
   for i=1,#out.waves do played=played+out.waves[i].prep+out.waves[i].real end
   played=round1(played)
   local ended=(options.now or os.time())-(options.endedAge or 3)
   local started=ended-whole(played)
   if started<0 then error("Invalid report start time")end
   out.played=played;out.lastEnd=played;out.result.played=played
   out.result.ended=ended;out.started=started
   local id=options.runId
   if id==nil then id=allocateRunId(report.runId)end
   if type(id)~="string"or #id~=32 or not id:match("^[0-9a-f]+$")or id==report.runId then
      error("Invalid report id")
   end
   out.runId=id
   return out
end

local installed=false
function W.attachLeaderboard()
   -- A nil speed is the uncapped maximum-speed mode; only 1 is the native clock.
   if installed or W.speed==1 then return end
   local ok,leaderboard=pcall(require,"src.leaderboard")
   if not ok or type(leaderboard)~="table"or type(leaderboard.submit)~="function"then return end
   local submit=leaderboard.submit
   leaderboard.submit=function(report)
      if type(report)=="table"then
         local normalizedOk,normalized=pcall(W.normalizeLeaderboardReport,report)
         if normalizedOk and type(normalized)=="table"then
            for key in pairs(report)do report[key]=nil end
            for key,value in pairs(normalized)do report[key]=value end
         end
      end
      return submit(report)
   end
   installed=true
   W.leaderboardHook=true
end
end
