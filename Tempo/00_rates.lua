-- Only the isolated timing study imports this file. Native speed and a larger
-- input dt are separate interventions. No operation outside battle is rescaled.
do
Tempo.now=love.timer.getTime
function Tempo.timed(s,mode,rate,trial)
   local t={mode=mode,rate=rate,reads=0,privateReads=0,ticks=0,points={}}
   local tick,now,b=s.tick,Tempo.now,s.b
   local last=now()
   local restore
   local function install(set)
      local up=module("ui.upgrade")
      if Tempo.observeSpeed then restore=Tempo.observeSpeed(set,b,t)end
      local function speed()
         t.reads=t.reads+1
         return mode=="get" and rate or 1
      end
      set(up,"getBattleSpeedMultiplier",speed)
      if s.up~=up and type(s.up.getBattleSpeedMultiplier)=="function"then
         set(s.up,"getBattleSpeedMultiplier",function()
            t.privateReads=t.privateReads+1
            return mode=="get" and rate or 1
         end)
      end
      set(s,"tick",function(dt)
         if b.mode~="battle"then return tick(dt)end
         assert(dt==1/60,"Unexpected base tick")
         t.ticks=t.ticks+1
         tick(mode=="step"and dt*rate or dt)
         local elapsed=b._waveTimeAcc or 0
         if t.ticks<=4 or t.ticks==60 or t.ticks==240 or t.ticks%3000==0 then
            t.points[#t.points+1]={tick=t.ticks,clock=elapsed,draws=drawCountNow(),allies=#b.allies,
               enemies=#b.enemies,active=b.mode=="battle",memoryKB=collectgarbage("count")}
         end
         if t.ticks%240==0 and now()-last>.25 then
            last=now()
            love.event.pump()
            local stop=io.open(base.."stop.txt","r")
            if stop then stop:close();error("Cancelled by operator")end
         end
      end)
   end
   local function run()
      local begin=now()
      t.memoryBefore=collectgarbage("count")
      t.battle=trial()
      t.wall=now()-begin
      t.memoryAfter=collectgarbage("count")
      assert(t.battle.t==t.ticks,"Unexpected clock path")
      return t
   end
   local enabled=jit.status()
   if mode=="jit"then
      assert(rate==1,"JIT trials use the reference time step")
      jit.on()
      t.compiler={before=enabled,during=jit.status()}
   end
   local ok,result=pcall(substituted,install,run)
   if mode=="jit"then
      if not enabled then jit.off()end
      t.compiler.after=jit.status()
      assert(t.compiler.during and enabled==t.compiler.after,"Failed to restore compiler state")
   end
   if restore then restore()end
   if not ok then error(result)end
   return result
end
end
