-- The player owns only its input filters and the live console connection.
do
local filters={}
function W.protectInput()
   W.filterInput(function(t,key,fn)
      local previous=t[key]
      local function dispatch(...)
         if W.manual then
            if key=="keypressed"or key=="keyreleased"then
               local k,_,repeated=...
               if k=="f8"or k=="f9"then
                  if key=="keypressed"and k=="f9"and not repeated then W.resumeKey=true end
                  return
               end
            end
            return previous(...)
         end
         return fn(...)
      end
      filters[#filters+1]={target=t,key=key,previous=previous,filter=dispatch}
      t[key]=dispatch
   end)
end
local pipe,nextPulse
function W.check(sending)
   for _,v in ipairs(filters)do
      assert(v.target[v.key]==v.filter,"Input handler changed")
   end
   -- A closed terminal must release the controls before another game action.
   if pipe and (sending or not nextPulse or W.time()>=nextPulse)then
      W.output("")
      nextPulse=W.time()+.25
   end
end

-- Detailed events are consumed only by the offline replay fixture.
function W.record()end
function W.output(line)
   if not W.pipe then return print(line)end
   if not pipe then pipe=assert(io.open([[\\.\pipe\]]..W.pipe,"wb"),"Launcher unavailable")end
   -- While minimized, the game may stop drawing and sending progress.
   if (W.prompt or W.manual)and not W.done and line~=""then line="[choice] "..line end
   assert(pipe:write(line,"\n"))
   assert(pipe:flush())
end
function W.finish(reason,message)
   if W.done then return end
   W.done=true
   local ok,err=pcall(W.release)
   for _,v in ipairs(filters)do
      if v.target[v.key]==v.filter then v.target[v.key]=v.previous end
   end
   W.detach()
   if not ok then reason,message="blocked",W.explain(err)end
   local detail=message and " - "..message or ""
   pcall(W.output,("Stopped (%s) at W%d%s"):format(reason,W.wave,detail))
   if pipe then pcall(pipe.close,pipe);pipe=nil end
end
function W.failed(err)
   W.finish("blocked",W.explain(err))
end
end
