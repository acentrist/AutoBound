-- The player owns only its input filters and the live console connection.
do
local filters={}
function W.protectInput()
   W.filterInput(function(t,key,fn)
      filters[#filters+1]={target=t,key=key,previous=t[key],filter=fn}
      t[key]=fn
   end)
end
function W.check()
   for _,v in ipairs(filters)do
      assert(v.target[v.key]==v.filter,"Input handler changed")
   end
end

-- Detailed events are consumed only by the offline replay fixture.
function W.record()end
local pipe
function W.output(line)
   if not W.pipe then return print(line)end
   if not pipe then pipe=assert(io.open([[\\.\pipe\]]..W.pipe,"wb"),"Launcher unavailable")end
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
