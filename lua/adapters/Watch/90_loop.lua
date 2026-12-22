-- Keep the native loop, timers and update frequency. Observe one completed draw per frame.
do
local function stopRequested()
   if W.stopKey or love.keyboard.isDown("f8")then return true end
   if W.nextCheck and W.time()<W.nextCheck then return false end
   W.nextCheck=W.time()+.2
   local f=io.open(W.root.."stop.txt","rb")
   if f then f:close();return true end
   return false
end
local function drive()
   W.frame=W.frame+1
   local now=W.time()
   W.frameTime=W.previous and now-W.previous or 1/60
   W.previous=now
   if stopRequested()then W.finish("operator");return end
   if W.recent and now-W.recent>=5 then W.status(W.task)end
   if not W.isolated then
      if phase~="menu"then return W.wait("fresh title",30)end
      W.isolate()
      W.readyAt=W.time()+6.5
   end
   W.check()
   if W.time()<W.readyAt then return end
   if W.inspect then
      W.present("title")
      if W.time()>W.readyAt+.5 then W.finish("inspected")end
      return
   end
   if W.started then W.observe()end
   if W.done or W.poll()then return end
   if not W.started then W.title()
   else W.drive()end
end
local original=assert(love.run)
love.run=function(...)
   local loop=original(...)
   W.protectInput()
   local draw=assert(love.draw)
   -- Quit through the initialized event loop if recording was unavailable
   -- before the first draw. No title control may be sent in this case.
   if W.bootError then W.failed(W.bootError);return loop end
   local ready,why=pcall(W.status,"loading the native title",true)
   if not ready then W.failed(why);return loop end
   love.draw=function(...)
      if W.pointer then W.drawWithPointer(draw,...)else draw(...)end
      if not W.done then
         local ok,err=pcall(drive)
         if not ok then
            pcall(W.inspectLayout,"blocked",true)
            W.failed(err)
         end
      end
   end
   return loop
end
end
