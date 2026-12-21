-- Instrument only new combined starts. The driver still calls the original
-- fixed-step Journey update exactly once. Never assign to a battlefield clock.
do
local driver=Expedition.Driver
local battle=driver.battle
local function record(c,i,start,finish,before,after)
   local a=c.exceptions
   local dt=finish-start
   local block=a[#a]
   if block and block.last==i-1 and math.abs(block.dt-dt)<1e-9 then
      block.last=i
   else
      block={first=i,last=i,clock=start,dt=dt}
      if dt==0 then block.frames={}end
      a[#a+1]=block
   end
   if dt==0 then block.frames[#block.frames+1]={before=before,after=after}end
end
function driver:battle(s,opts,r)
   local b,step=s.b,s.tick
   local c={ticks=0,ordinary=0,exceptions={},input=1/60,maxError=0}
   r.timing.ledger=c
   local function wrap(set)
      set(s,"tick",function(dt)
         assert(dt==c.input and b.mode=="battle","Unexpected battle input")
         local start=b._waveTimeAcc or 0
         local before=b.hitStopT or 0
         c.entry=c.entry or start
         if c.exit then assert(start==c.exit,"Battle clock changed outside update")end
         step(dt)
         local finish=r.event and r.event.duration or b._waveTimeAcc
         local error=math.abs(finish-start-.95/60)
         c.ticks=c.ticks+1
         if error<1e-9 then
            c.ordinary=c.ordinary+1
            c.maxError=math.max(error,c.maxError)
         else record(c,c.ticks,start,finish,before,b.hitStopT or 0)end
         c.exit=finish
      end)
   end
   substituted(wrap,function()battle(self,s,opts,r)end)
   assert(c.ticks==r.ticks and c.exit==r.event.duration,"Missing timed update")
end
end
