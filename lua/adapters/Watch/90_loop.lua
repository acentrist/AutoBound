-- Keep the native event loop and render every frame. Only batch updates during automation.
do
local function drive()
   W.frame=W.frame+1
   local now=W.time()
   W.frameTime=not W.simTime and W.previous and now-W.previous or 1/60
   W.previous=now
   if W.manualFrame then
      if W.manualFrame()then return end
   elseif W.stopKey or love.keyboard.isDown("f8")then W.finish("operator");return end
   if W.recent and now-W.recent>=5 then W.status(W.task)end
   if not W.readyAt then
      if phase~="menu"then return W.wait("fresh title",30)end
      if W.onTitle then W.onTitle()end
      W.readyAt=W.clock()+6.5
   end
   W.check()
   if W.clock()<W.readyAt then return end
   if W.inspect then
      W.present("title")
      if W.clock()>W.readyAt+.5 then W.finish("inspected")end
      return
   end
   if W.started then W.observe()
   elseif W.waitForChoice()then return end
   if W.done then return end
   if W.poll()and (not W.fast or W.pending)then return end
   if not W.started then W.title()
   else W.drive()end
   -- Re-read a selected save on the next frame before opening it.
   if W.fast and W.pending and W.pending.name~="menu_resume"then W.poll()end
end
local original=assert(love.run)
love.run=function(...)
   local loop=original(...)
   if W.attachLeaderboard then pcall(W.attachLeaderboard) end
   local draw=assert(love.draw)
   local wrapped,restore
   function W.detach()
      if restore then restore()end
      if love.draw==wrapped then love.draw=draw end
      love.run=original
   end
   local ok,err=pcall(W.protectInput)
   if not ok then W.failed(err);return loop end
   if W.bootError then W.failed(W.bootError);return loop end
   local ready,why=pcall(W.status,"loading the native title",true)
   if not ready then W.failed(why);return loop end
   wrapped=function(...)
      if W.pointer then W.drawWithPointer(draw,...)else draw(...)end
      if not W.done then
         local ok,err=pcall(drive)
         if not ok then
            W.failed(err)
         end
      end
   end
   restore=W.batchUpdates()
   love.draw=wrapped
   return loop
end
end
