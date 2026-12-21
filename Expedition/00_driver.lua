-- This driver observes one private Journey. It never constructs a unit or a
-- reward. Capture LÖVE's monotonic clock before Journey installs its game clock.
do
local now=love.timer.getTime
Expedition.now=now
local Driver={}
Driver.__index=Driver
function Expedition.new(file,index,config)
   return setmetatable({file=file,index=index,config=config,started=now(),last=0,written=0},Driver)
end
function Driver:emit(kind,value)
   local row={run=self.index,kind=kind,at=now()-self.started,value=value}
   assert(self.file:write(json(row),"\n"))
   assert(self.file:flush())
end
function Driver:begin(s,data)
   self.s=s
   assert(not data.opts.from and not data.opts.control and s.b.wave.id==0 and
          #s.b.rosterUnits==0 and not s.b.sandboxMode,"Invalid initial state")
   s.identities=setmetatable({},{__mode="k"});s.serial=0
   self:emit("begin",{config=self.config,initial=data.initial,cores=data.cores,
      choices=data.choices,geometry=data.geometry,limit=data.limit,options=data.opts,
      map=data.map,difficulty=data.difficulty,machine=data.machine,mode=data.mode})
   self.hp=s.b.baseHP
   local tick,finish=s.tick,s.b.onWaveEnd
   s.b.onWaveEnd=function(event)
      self:health("settlement")
      finish(event)
      self:health("reward")
   end
   s.tick=function(dt)
      tick(dt)
      self:health(self.fighting and "battle" or "preparation")
      if self.fighting then self:update()end
   end
end
function Driver:health(where)
   local hp=self.s.b.baseHP
   if hp~=self.hp then
      local drop={wave=self.wave.wave,phase=where,tick=self.tick,before=self.hp,after=hp}
      if hp<self.hp and not self.firstHit then self.firstHit=drop;self:emit("first_hit",drop)end
      local changes=self.wave.hpChanges
      changes[#changes+1]=drop;self.hp=hp
   end
end
function Driver:open(s,r)
   assert(r.wave==self.written+1,"Skipped or repeated wave")
   self.wave=r;self.tick=0;self.startTime=now()
   r.hpChanges={};r.timing={spin=0}
   r.openRoster=Journey.roster(s)
   self:health("open")
   if self.onOpen then self:onOpen(s,r)end
end
function Driver:plan(s,r,opts)
   return opts
end
function Driver:pump()
   local t=now()
   if t-self.last>0.25 then
      love.event.pump()
      self.last=t
      local stop=io.open(base.."stop.txt","r")
      if stop then stop:close();error("Cancelled by operator")end
   end
end
function Driver:update()
   self.tick=self.tick+1
   if self.tick%240==0 then self:pump()end
   if self.tick%9000==0 then
      status(("progress %s W%d tick %d"):format(self.index,self.wave.wave,self.tick))
   end
   if self.monitor then self:monitor()end
end
function Driver:battle(s,opts,r)
   local t=now()
   r.timing.prepare=t-self.startTime-r.timing.spin
   assert(s.b:getOwnedUnitCount()<=s.info.getMaxUnitBonus+5,"Over capacity")
   self.fighting=true
   local function run()Journey.battle(s,opts,r)end
   if self.track then self:track(run)else run()end
   self.fighting=false
   self.battleEnd=now()
   r.timing.combat=self.battleEnd-t
   self:health("end")
end
function Driver:finish(s,r,data)
   self:health("close")
   r.final=Journey.snapshot(s)
   r.finalRoster=Journey.roster(s)
   r.timing.settle=now()-self.battleEnd
   r.timing.memoryKB=collectgarbage("count")
   local t=now()
   self:emit("wave",r)
   self.writeTime=(self.writeTime or 0)+(now()-t)
   self.written=r.wave
   self.victory=r.event and r.event.victory or false
   self.lastHP=s.b.baseHP
   self.terminal=s.b.gameOver==true
   data.rows[r.wave]=nil
   if self.afterWave then self:afterWave(s,r)end
   if r.wave%5==0 or r.wave==1 or self.terminal then
      status(("run %d %s/%d W%d %s HP=%g t=%.2f gold=%g essence=%g elapsed=%.2f"):format(
         self.index,self.config.policy,self.config.label,r.wave,self.victory and "won"or"lost",
         self.lastHP,(r.event or {}).duration or 0,r.final.coins,r.final.jungsu,now()-self.started))
   end
   self:pump()
   self.wave=nil
end
function Driver:result()
   return {config=self.config,waves=self.written,terminal=self.terminal,hp=self.lastHP,
           victory=self.victory,firstHit=self.firstHit,elapsed=now()-self.started,
           writeTime=self.writeTime,randomCalls=self.calls}
end
local spin=Journey.spin
Journey.spin=function(s,opts,r)
   if not r.timing then return spin(s,opts,r)end
   local start=now()
   local accepted=spin(s,opts,r)
   r.timing.spin=r.timing.spin+(now()-start)
   return accepted
end
Expedition.Driver=Driver
end
