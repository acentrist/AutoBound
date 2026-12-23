-- The fixture owns every fake game service. Check identity on every frame,
-- including the frames after an automatic stop, before simulating game exit.
initialSpeed=3
local calls={}
local function count(key)
   return function()calls[key]=(calls[key]or 0)+1 end
end
local services={
   ["src.save"]={save=count("save")},
   ["src.game.achievements"]={onWaveEnd=count("wave"),unlock=count("unlock"),update=count("update")},
   ["src.game.run_report"]={publish=count("publish")},
   ["src.game.endless"]={noteDefeat=count("defeat"),setSlot=count("set"),clearSlot=count("clear"),
      markTribesSeen=count("seen"),slot=function(i)if i==1 then return nativeSave end end,
      slots=function()return {nativeSave}end}
}
for name,service in pairs(services)do package.loaded[name]=service end
for _,key in ipairs({"write","append","remove","createDirectory"})do love.filesystem[key]=count(key)end
__slotTakeRunCheckpoint=count("take")
__slotRunCheckpointTick=count("tick")
local refs={}
local function remember(t,k)refs[#refs+1]={t,k,t[k]}end
for name,service in pairs(services)do
   remember(package.loaded,name)
   for key in pairs(service)do remember(service,key)end
end
for key in pairs(love.filesystem)do remember(love.filesystem,key)end
remember(_G,"__slotTakeRunCheckpoint")
remember(_G,"__slotRunCheckpointTick")
local function untouched()
   assert(love.filesystem.getIdentity()=="Slotbound"and not quit)
   for _,r in ipairs(refs)do assert(r[1][r[2]]==r[3],r[2])end
end

local draw,run=love.draw,love.run
local inputs={}
love.handlers.mousemoved=count("hover")
-- The normal input path uses window coordinates. The controller uses game coordinates.
function toVirtual(x,y)return (x-40)/2,y/2 end
function tapKey(key)
   love.handlers.keypressed(key,key,false)
   love.handlers.keyreleased(key,key)
end
function clickWindow(x)
   love.handlers.mousepressed(40+2*x,120,1,false,1)
   love.handlers.mousereleased(40+2*x,120,1,false,1)
end
local nativeClick=Controller.clickAt
local function gameClick(x,y,button)
   assert(button==1)
   local vx,vy=toVirtual(x,y)
   assert(vy==60,"Unexpected window input")
   nativeClicks=nativeClicks or {}
   nativeClicks[vx]=(nativeClicks[vx]or 0)+1
   nativeClick(vx,vy,button)
end
love.handlers.mousepressed=function(...)
   if not clickOnRelease then gameClick(...)end
end
love.handlers.mousereleased=function(...)
   if clickOnRelease then gameClick(...)end
end
for k,fn in pairs(love.handlers)do inputs[k]=fn end
local click=Controller.clickAt
local actions={}
Controller.clickAt=function(x,...)
   actions[x]=(actions[x]or 0)+1
   return click(x,...)
end
local open=io.open
io.open=function(path,mode)
   assert(path:match("^\\\\%.\\pipe\\%x+$")and mode=="wb","Unexpected file access")
   return open(path,mode)
end
local lines={}
print=function(line)lines[#lines+1]=line end
function hasStatus(text)
   for _,s in ipairs(lines)do if s:find(text,1,true)then return true end end
end
function makeNativeSave()
   nativeSave={version=1,stage=1,difficulty=3,wave=2,state={
      machine="nudge",endless={seed=44},slot={grid={{"W","M","M"},{"A","H","A"},{"S","M","D"}}},
      battlefield={baseHP=7,rosterUnits={{x=394,y=209,sym="W",grade="normal",absorbLV=1,rank=1}},
                   rosterSymbols={"W"}},economy={coins=250,jungsu=5,freeSpinCredits=0,spinsLeft=1}}}
end

-- Model a save that appears after the last menu check, as the game
-- processes the new-run button. Only this race can open an overwrite prompt.
function saveAtNewGameClick()
   local click=Controller.clickAt
   Controller.clickAt=function(x,...)
      if x==70 then makeNativeSave()end
      return click(x,...)
   end
end

function injectTestInput(n)
   untouched()
   if love.draw==draw then return end
   love.handlers.mousemoved(33,45,1,1)
   if not manualInput then love.handlers.mousepressed(500,60,1,false,1)end
   if duringPlay then duringPlay(n)end
end
local stopped
function afterTestDraw(n)
   untouched()
   if love.draw~=draw then return end
   assert(love.run==run)
   for k,fn in pairs(inputs)do assert(love.handlers[k]==fn,k)end
   if not stopped then
      stopped=n
      assert(actions[40]==1 or not actions[40],"Repeated Endless entry")
      for k in pairs(calls)do assert(k=="wave"or k=="hover","Unexpected service call "..k)end
      if afterStop then afterStop(calls,actions)end
   end
   if n-stopped==3 then
      -- The game still owns its callbacks on later frames.
      package.loaded["src.save"].save()
      package.loaded["src.game.achievements"].update()
      package.loaded["src.game.run_report"].publish()
      package.loaded["src.game.endless"].noteDefeat()
      __slotRunCheckpointTick()
      assert(calls.save==1 and calls.update==1 and calls.publish==1 and calls.defeat==1 and calls.tick==1)
      return true
   end
end
function checkStop(reason,detail)
   assert(stopped and not quit)
   local line=assert(lines[#lines],"Missing stop message")
   assert(line:find("Stopped ("..reason..")",1,true),line)
   if detail then assert(line:find(detail,1,true),line)end
   local count=0
   for _,s in ipairs(lines)do if s:match("^Stopped")then count=count+1 end end
   assert(count==1)
end
