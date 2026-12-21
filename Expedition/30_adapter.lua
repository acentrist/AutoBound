-- Translate between the game and the policy. Always re-read before spending.
do
local P=Expedition.policy
local function view(s,limit)
   local v={limit=limit,used=s.b:getOwnedUnitCount(),units=Journey.roster(s),
            gold=s.env.coins,price=s.price(),grid=gridString(s.slot.grid),successor=s.successor,
            harvest=s.harvest,guard=s.guard,bastion=s.bastion,knight=s.knight,spore=K.isOwned(K.getById("45")),
            seal=K.isOwned(K.getById("15")),double=K.isOwned(K.getById("07"))}
   local raw={}
   for i,u in ipairs(v.units)do
      local x=s.b.rosterUnits[i]
      raw[u.id]=x
      if not u.follower then u.signature=UIImp.getImprintFromUnit(x).id end
   end
   return v,P.roster(v),raw
end
local function intake(s,r,decision,raw)
   local a=assert(raw[decision.receiver])
   local d=assert(raw[decision.victim])
   assert(a~=d and not a.isShadowMinion and not d.isShadowMinion)
   local start=#r.steps
   Journey.consume(s,{imprints=decision.imprints},a,d,r.steps)
   local step=r.steps[start+1]
   assert(step.kind=="intake"and step.before.id==decision.receiver and step.victim.id==decision.victim)
   step.reason=decision.reason
   s.update(1/60)
end
local function shrink(s,r,limit,deploy)
   for n=1,#s.b.rosterUnits+1 do
      if not deploy and s.b:getOwnedUnitCount()<=limit then return end
      local v,t,raw=view(s,limit)
      local a=P.absorb(v,t,nil,deploy)
      if not a then
         assert(s.b:getOwnedUnitCount()<=limit,"No legal space for roster")
         return v,t,raw
      end
      intake(s,r,a,raw)
   end
   error("Non-decreasing paid roster")
end
local function plan(self,s,r,opts)
   local v,t=view(s,s.info.getMaxUnitBonus+5)
   local a=P.spin(v,t)
   r.decision=a;r.target=a.target
   local cfg=setmetatable({target=a.target,banOrder=a.ban},{__index=opts})
   if a.bet then cfg.consumeAt=a.bet;cfg.double=a.bet;cfg.banAt=a.bet end
   return cfg
end
local function prepare(self,s,r,opts,n,limit)
   if n==opts.consumeAt and (r.decision.donor or s.harvest)then
      local v,t,raw=view(s,limit)
      local d=r.decision.donor
      if s.harvest and not d then d=P.match(t,opts.target)end
      local a=d and P.absorb(v,t,d,false)
      if a then
         intake(s,r,a,raw)
         r.redeem=a.victim
      end
   end
   shrink(s,r,limit,false)
end
local function deploy(self,s,r,opts,limit)
   local v,t,raw=shrink(s,r,limit,true)
   if self.arm and not self.compared then
      local a=P.handoff(t)
      if a then
         self.compared=true
         r.transition={arm=self.arm,before=Journey.snapshot(s),roster=Journey.roster(s),
                       equipment=Journey.inventory(s.ui),held=Journey.owned(),grid=v.grid,seal=Journey.seal(),
                       step=#r.steps,calls=drawCountNow(),receiver=a.receiver,victim=a.victim}
         if self.arm=="absorb"then
            local m=math.max(P.count(t.hero,"majesty"),P.count(t.seraph,"majesty"))
            intake(s,r,a,raw)
            s.successor=a.receiver
            v,t,raw=view(s,limit)
            assert(t.hero==t.seraph and t.hero.id==s.successor and P.count(t.hero,"majesty")>=m,
                   "Succession failed")
         end
      end
   end
   local followers,archers,others=0,0,0
   r.roles={};r.reserves={}
   for sym,d in pairs(t.saved)do r.reserves[sym]=d.id end
   for i,u in ipairs(v.units)do
      local role=t.keep[u.id]or(u.follower and "follower"or"spare")
      local index
      if u.follower then followers=followers+1;index=followers
      elseif role=="support"then archers=archers+1;index=archers
      else others=others+1;index=others end
      local x,y=P.position(t,u,index)
      local unit=raw[u.id]
      unit.x,unit.y=s.b:clampToRosterArea(x,y)
      r.roles[i]={id=u.id,role=role,x=unit.x,y=unit.y}
   end
end
function Expedition.configure(driver,opts,cfg)
   driver.arm=({keep="keep",absorb="absorb",seekkeep="keep",seekabsorb="absorb"})[cfg.policy]
   local seek=cfg.policy:sub(1,4)=="seek"
   local hammer=cfg.policy=="hammer"or cfg.policy=="seek"or driver.arm~=nil
   local knight=cfg.policy=="knight"or hammer
   local bastion=cfg.policy=="bastion"or knight
   local guard=cfg.policy=="guard"or cfg.policy=="relay"or bastion
   assert(cfg.policy=="bridge"or cfg.policy=="harvest"or guard,"Unknown policy "..cfg.policy)
   driver.plan=plan;driver.prepare=prepare;driver.deploy=deploy
   opts.targets={"15","27","07","04","19","12","22","39"}
   opts.other={"13","30","20","23","18","31","11","16","08","29","06","24"}
   opts.redraw=4
   opts.items={"51","02","11","01","06","07","38","32","44","03","53","25","10","28","48"}
   opts.trim=nil
   if cfg.policy=="harvest"or cfg.policy=="guard"or bastion then
      driver.onOpen=function(self,s,r)s.harvest=true end
      opts.machine="blast"
      opts.targets={"15","27","07","45","04","12","41","22"}
      opts.boost={"15","45"}
      opts.items={"51","07","38","32","01","44","53","48"}
   end
   if guard then
      driver.onOpen=function(self,s,r)s.harvest=true;s.guard=true end
      opts.boost={"15","27"}
      opts.items={"51","02","03","06","07","32","38","01"}
   end
   if bastion then
      driver.onOpen=function(self,s,r)
         s.harvest=true;s.guard=true;s.bastion=true;s.knight=knight
         s.awakenChoice=function(unit,hand)return P.awaken(hand)end
      end
   end
   if knight then opts.items={"51","25","11","02","03","07","32","38"}end
   if hammer then
      local onOpen=driver.onOpen
      driver.onOpen=function(self,s,r)
         onOpen(self,s,r)
         s.decisions=Expedition.choices
         s.promoteChoice=function(m)
            local options={}
            for i,o in ipairs(m.options)do
               options[i]={trait=(o.randomOption or {}).id,locked=not not o.locked}
            end
            return s.decisions.promotion(m.targetRank,options)
         end
         s.stopHammer=Expedition.hammer.play
         s.armHammer=function(s,q,w,plan)
            local def=K.getById("26")
            if q.before.spinsInWave+1==plan.double and K.isOwned(def)and s.env.isManualCoreUsable(def,K)
               and (s.env.freeSpinCredits>0 or s.env.coins>=q.price)then
               q.armedHammer=K.hammer_fate.setArmed(true,w)
            end
         end
      end
      opts.boost={"26","15"}
      if seek then opts.seek=true end
      opts.targets={"26","07","15","45","04","12","22","27"}
      opts.other={"41","23","20","30","31","18","13","11","16","08"}
      opts.redraw=12
   end
end
Expedition.view=view
end
