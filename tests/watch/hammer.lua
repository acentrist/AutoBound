-- Advance the fixture by independent frame durations. A press enters on the
-- next frame before motion, matching the ordering of the native event pump.
local W=TestWatch
local elapsed,queue=0,{}
love.timer.getTime=function()return elapsed end
love.event.push=function(...)queue[#queue+1]={...}end
W.isolate()
-- Keep the bulk timing fixture in memory. Transport tests audit the on-disk queue.
W.file=function()end
W.wave=1
ui={virtual={W=640,H=360},_nudgeEnabled=true,_equippedCoreRects={},_hammerStopRects={}}
for i=1,3 do ui._hammerStopRects[i]={x=50*i-5,y=200,w=10,h=10}end
coins=0;freeSpinCredits=0;spinsInWave=1;spinsLeft=1;paidSpinsInWave=1;spinCount=1
function testHammer(x)
   slot={spin={active=true},result={},reels={},grid={{"A","A","W"},{"A","A","A"},{"S","S","H"}}}
   local t={active={start=W.time(),armed={["26"]=true},number=1,total=0,left=2,paid=1},
            spins=0,plan={target=x.target}}
   local s=t.active
   for i,strip in ipairs(x.strips)do
      local reel={pos=0,vmax=8,stripLen=64,strip={}}
      for j=1,64 do
         local ch=strip:sub(j,j)
         reel.strip[j]=ch=="J"and "Joker"or ch
      end
      slot.reels[i]=reel
   end
   local age,held,actual,last=0,nil,{},nil
   local begin=W.accepted
   for j=1,4000 do
      for _,e in ipairs(queue)do
         local col=e[2]/100
         local r=assert(slot.reels[col])
         if e[1]=="mousepressed"then
            assert(not held and not r.stopped and e[4]==1,"Repeated or overlapping stop")
            local stop=64-math.floor(r.pos)
            assert(stop>=6 and stop<=64,"Fixture reached an unstable window")
            actual[col]=stop
            r.stopped=true;r.stopIndex=stop
            held=col
         elseif e[1]=="mousereleased"then
            assert(held==col,"Wrong release")
            held=nil
         else assert(e[1]=="mousemoved")end
      end
      queue={}
      local dt=x.dt
      if x.jitter and j%11==0 then dt=dt*2.3 end
      age=age+dt;elapsed=elapsed+dt
      W.frameTime=dt;W.frame=W.frame+1
      for _,r in ipairs(slot.reels)do
         if not r.stopped then r.pos=r.pos+8*(1-math.max(0,1-age/.12)^2)*dt end
      end
      if actual[1]and actual[2]and actual[3]then
         slot.spin.active=false;slot.result.checked=true
         if not last then last=age end
      end
      if not W.poll()then W.finishSpin(t)end
      if not t.active then
         assert(not held and #queue==0 and not W.pending and W.accepted==begin+3)
         for i,k in ipairs(actual)do assert(s.hammer.fixed[i]==k,"Stop not reconciled")end
         return W.json({seconds=last,stops=actual})
      end
   end
   error("Fixture never completed")
end
