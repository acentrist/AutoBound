-- This adapter is present only in Vanguard captures. Historical studies keep
-- their original driver, machine, purchases, prompts and settlement code.
do
local V,T,C=Expedition.vanguard,Expedition.transfer,Expedition.choices
local function context(s)
   return V.context(s.b.wave.id+1,Journey.inventory(s.ui),s.vPressure,s.vClasses)
end
local function owned(id)return K.isOwned(K.getById(id))end
local function view(s,limit)
   local v,_,raw=Expedition.view(s,limit)
   v.hammer=owned("26");v.context=context(s)
   return v,V.roster(v),raw
end
local function intake(s,r,a,raw)
   local d=assert(raw[a.victim])
   local u=assert(raw[a.receiver])
   assert(not d.isShadowMinion and not u.isShadowMinion and d~=u)
   local index=#r.steps+1
   Journey.consume(s,{imprints=a.imprints},u,d,r.steps)
   local x=assert(r.steps[index])
   assert(x.kind=="intake"and x.before.id==a.receiver and x.victim.id==a.victim)
   x.reason=a.reason
   if a.depth then
      x.forecast={depth=a.depth,form=a.form,level=a.level}
      local actual=T.apply(x.before,x.victim,x.request,x.slot)
      assert(actual.level==x.after.level and #actual.imprints==#x.after.imprints,"Transfer mismatch")
   end
   s.vClasses[a.victim]=nil
   s.update(1/60)
end
local function reduce(s,r,limit,deploy)
   for i=1,#s.b.rosterUnits+1 do
      if not deploy and s.b:getOwnedUnitCount()<=limit then return end
      local v,t,raw=view(s,limit)
      local a=V.absorb(v,t,nil,deploy)
      if not a then
         assert(v.used<=limit,"No legal intake at capacity")
         return v,t,raw
      end
      intake(s,r,a,raw)
   end
   error("Intake failed to reduce roster")
end
local function plan(self,s,r,opts)
   local v,t=view(s,s.info.getMaxUnitBonus+5)
   local a=V.spin(v,t)
   r.decision=a;r.target=a.target
   local bet=a.bet or opts.double
   return setmetatable({target=a.target,banOrder=a.ban,consumeAt=bet,banAt=bet,double=bet},{__index=opts})
end
local function prepare(self,s,r,opts,n,limit)
   if n==opts.consumeAt then
      local v,t,raw=view(s,limit)
      local d=V.redeem(t,r.decision)
      local a=d and V.absorb(v,t,d,false)
      if a then intake(s,r,a,raw);r.redeem=d end
   end
   reduce(s,r,limit,false)
end
local function deploy(self,s,r,opts,limit)
   local v,t,raw=reduce(s,r,limit,true)
   local counts={}
   r.roles={};r.reserves={}
   for sym,u in pairs(t.saved)do r.reserves[sym]=u.id end
   for i,u in ipairs(v.units)do
      local role=t.keep[u.id]or(u.follower and "follower"or "spare")
      local group=(role=="follower"or role=="support")and role or "other"
      counts[group]=(counts[group]or 0)+1
      local x,y=V.position(t,u,counts[group])
      local actor=raw[u.id]
      actor.x,actor.y=s.b:clampToRosterArea(x,y)
      r.roles[i]={role=role,id=u.id,x=actor.x,y=actor.y}
   end
end

local configure=Expedition.configure
function Expedition.configure(driver,opts,cfg)
   assert(cfg.policy=="vanguard","Mixed study")
   configure(driver,opts,{policy="seek"})
   opts.machine="nudge"
   opts.targets={"26","15","07","04","12","22","19","27"}
   opts.other={"39","23","20","30","31","18","13","11","16","08","36"}
   opts.items={"51","02","03","06","07","01","11","16","25","31","32","33","34","35","36","38"}
   driver.plan=plan;driver.prepare=prepare;driver.deploy=deploy
   local start=driver.onOpen
   function driver:onOpen(s,r)
      start(self,s,r)
      s.vClasses=s.vClasses or {}
      r.pressure=s.vPressure or false
      s.promoteChoice=function(m)
         local choices={}
         for i,o in ipairs(m.options)do
            choices[i]={class=o.id,trait=(o.randomOption or {}).id,locked=not not o.locked}
         end
         return V.promotion(Journey.describe(s,m.ru),choices,Journey.roster(s),context(s))
      end
      local d=setmetatable({},{__index=C})
      s.decisions=d
      function d.hire(options)
         local offers={}
         for i,o in ipairs(options)do
            offers[i]={sym=o.sym,trait=(o.mercCandidate.randomOption or {}).id}
         end
         return V.hire(offers,Journey.roster(s),context(s))
      end
      function d.shop(config,v)
         return V.shop(config,v,Journey.roster(s),context(s))
      end
      function d.arm(v,decision)
         local k=K.getById("26")
         local hammer=K.isOwned(k)and s.env.isManualCoreUsable(k,K)
         return V.arm(v,decision,hammer,(Journey.seal()or {}).symbol)
      end
   end
   function driver:afterWave(s,r)
      s.vPressure=V.pressure(r)
   end
end
end
