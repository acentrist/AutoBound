-- An explicitly experimental W1 start. Changing the speed cannot produce
-- an expedition archive, even if the requested rate is exactly one.
do
local mode,n=Tempo.clock:match("^(%a+):([%d%.]+)$")
local rate=assert(tonumber(n))
local driver=Expedition.Driver
local battle=driver.battle
function driver:battle(s,opts,r)
   local clock=Tempo.timed(s,mode,rate,function()
      battle(self,s,opts,r)
      return {t=r.ticks}
   end)
   clock.battle=nil
   r.timing.probe=clock
end
local run=assert(suites.expedition)
suites={sprint=function()
   local results=run()
   assert(#results==1,"One sprint per capture")
   return {clock=Tempo.clock,experimental=true,result=results[1]}
end}
end
