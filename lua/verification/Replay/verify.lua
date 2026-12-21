-- Loaded only in a separate LuaJIT VM. The strategy never receives receipts
-- before the corresponding call has returned its decision.
local P,H,C=Expedition.policy,Expedition.hammer,Expedition.choices
local keys,limits,prices,cfg,successor,compared
local V,policy,classes,pressure,wave,equipment,held
function setSignatures(catalog)
   keys=catalog.keys;limits=catalog.limits;prices=catalog.prices
end
function setOptions(options)
   cfg=options;successor=nil;compared=false
   V=cfg.vanguard and assert(Expedition.vanguard)or nil
   policy=V or P
   classes={};pressure=false
end
local function equal(a,b,key)
   if type(a)=="table"and type(b)=="table"then
      for k,v in pairs(a)do equal(v,b[k],key.."."..k)end
      for k in pairs(b)do assert(a[k]~=nil,key.."."..k.." missing")end
   elseif a~=b then
      error(key.." got "..tostring(a).." expected "..tostring(b))
   end
end
local function contains(tab,id)
   for _,v in ipairs(tab)do if v==id then return true end end
   return false
end
local function locate(units,id)
   for i,u in ipairs(units)do if u.id==id then return i end end
   error("Absent unit "..tostring(id))
end
local function view(units)
   local used=0
   for _,u in ipairs(units)do
      if not u.follower then
         u.signature=assert(keys[u.symbol][u.grade])
         local slots=1
         for _,t in ipairs(u.traits)do
            if t.id=="14"then slots=0;break end
            if t.id=="32"then slots=2 end
         end
         used=used+slots
      end
   end
   local v={units=units,limit=8,used=used,harvest=true,guard=true,bastion=true,knight=true,successor=successor}
   if V then
      v.seal=contains(held,"15");v.hammer=contains(held,"26");v.double=contains(held,"07")
      v.context=V.context(wave,equipment,pressure,classes)
   end
   return v,policy.roster(v)
end
local function hand(v)
   local cost=0
   for i,deal in ipairs(v.tries)do
      local a=C.core(cfg,{cards=deal.cards,held=v.before,order=v.order,attempt=i,
          price=deal.price,spent=cost,essence=v.initial-cost})
      if i<#v.tries then
         equal(a.kind,"reroll","core redraw");cost=cost+deal.price
      else
         equal(a.kind,v.skip and "skip"or"select","core choice")
         equal(a.discard,v.replaced,"core replacement");equal(a.id,v.grant,"core grant")
      end
   end
end
local function shopping(log)
   local s=log.shop
   if not s then return end
   local deal,owned,cash=1,s.previous,s.initial
   for i=1,math.min(10,#s.actions+1)do
      local page=s.deals[deal]
      local cards={}
      for j,k in ipairs(page.cards)do
         local level=0
         for _,x in ipairs(owned)do if x.id==k then level=x.level end end
         local p=prices[k][level+1]
         cards[j]={id=k,available=p~=nil and (level>0 or #owned<8) and not contains(page.sold,j),
                   cost=p and math.max(1,p-(page.used and 0 or 1))}
      end
      local v={cards=cards,step=i,essence=cash,free=page.pending,price=page.price,
               hammer=contains(log.held,"26"),order=log.order}
      local a=V and V.shop(cfg,v,log.units,V.context(wave,owned,pressure,classes))or C.shop(cfg,v)
      local action=s.actions[i]
      if not action then equal(a.kind,"leave","shop end");break end
      equal(a.kind,action.id and "buy"or"reroll","shop action")
      equal(a.pos,action.pos,"shop position");equal(a.id,action.id,"shop purchase")
      if action.id then page.sold[#page.sold+1]=action.pos;page.used=true
      else deal=deal+1 end
      owned=action.shop;cash=action.left
   end
end
function verifyWave(log)
   wave=log.wave;held=log.held;equipment=log.shop and log.shop.previous or log.gear
   if V then equal(pressure,log.pressure,"last battle pressure")end
   for _,stone in ipairs(log.omens)do equal(C.omen(stone.cards),stone.choice,"stone choice")end
   if not V and log.contract.member then
      equal(C.hire(log.contract.after.candidates,cfg.target),log.contract.choice,"contract")
   end
   for _,h in ipairs(log.hands)do hand(h)end
   if log.door then
      equal(C.door(log.door.cards,wave,log.finalRoster),log.door.pos,"door")
      for _,h in ipairs(log.door.hands)do hand(h)end
   end
   local units=log.units
   local step=1
   local function choices()
      while log.steps[step]and log.steps[step].kind~="intake"do
         local e=log.steps[step]
         if V then
            local present=false
            for _,u in ipairs(units)do if u.id==e.receiver then present=true end end
            if not present then return end
         end
         if e.kind=="awakening"then equal(P.awaken(e.choices,e.before),e.choice,"awakening")end
         if e.kind=="promotion"then
            local i
            if V then
               i=V.promotion(e.before,e.choices,units,V.context(wave,equipment,pressure,classes))
            else i=C.promotion(e.rank,e.choices)end
            equal(i,e.choice,"promotion")
         end
         units[locate(units,e.receiver)]=e.after
         step=step+1
      end
   end
   choices()
   if V then
      for _,batch in ipairs(log.stones)do
         for _,u in ipairs(batch)do units[#units+1]=u end
         choices()
      end
      if log.member then
         local ctx=V.context(wave,equipment,pressure,classes)
         equal(V.hire(log.contract.after.candidates,units,ctx),log.contract.choice,"contract")
         units[#units+1]=log.member
      end
   end
   shopping(log)
   equipment=log.gear
   local v,t=view(units)
   v.gold=log.gold;v.price=log.draws[1].price;v.grid=log.draws[1].grid
   v.spore=contains(log.held,"45")
   local plan=policy.spin(v,t)
   equal(plan,log.decision,"spin")
   local function accept(action,phase)
      local e=assert(log.steps[step],"unexpected "..phase.." intake")
      equal(e.phase,phase,"stage")
      for _,k in ipairs({"victim","receiver","reason"})do equal(action[k],e[k],phase.."."..k)end
      local i=locate(units,action.receiver)
      local j=locate(units,action.victim)
      local op,pos=C.imprint(units[i],units[j].signature,action.imprints,limits[units[i].grade])
      equal(op,e.request,"imprint request");equal(pos,e.slot,"replace")
      if V and action.depth then
         equal({form=action.form,level=action.level,depth=action.depth},e.forecast,"projection")
      end
      units[i]=e.after
      table.remove(units,j)
      step=step+1
      choices()
   end
   local function shrink(phase,deploy)
      while true do
         local v,t=view(units)
         if not deploy and v.used<=v.limit then return end
         local a=policy.absorb(v,t,nil,deploy)
         if not a then return end
         accept(a,phase)
      end
   end
   for i,x in ipairs(log.draws)do
      local phase="draw"..i
      if V then held=x.held;equal(contains(held,"15"),x.bloodline,"seal ownership")end
      if i==plan.bet then
         local v,t=view(units)
         local d
         if V then d=V.redeem(t,plan)else d=plan.donor or P.match(t,plan.target)end
         local a=d and policy.absorb(v,t,d,false)
         if a then accept(a,phase)end
      end
      shrink(phase,false)
      local b=x.before
      local state={n=i,price=x.price,left=b.spinsLeft,credit=b.freeSpinCredits>0,gold=b.coins,grid=x.grid}
      local allowed=V and V.arm(state,plan,contains(held,"26"),x.pending)or C.arm(state,plan)
      if V and x.double then assert(x.armed or x.pending==plan.target,"Unbacked X2")end
      if x.crown then equal(allowed.crown,true,"crown")end
      if x.double then equal(allowed.double,true,"double")end
      if x.ban then equal(contains(allowed.ban,x.ban),true,"ban")end
      if x.hammer then
         equal(allowed.hammer,true,"hammer")
         local h=H.plan(x.hammer.strips,plan.target)
         for _,k in ipairs({"stops","intent","symbol","lines"})do equal(h[k],x.hammer[k],"hammer."..k)end
      end
      for _,u in ipairs(x.joined)do units[#units+1]=u end
      choices()
   end
   if V then
      local last=log.draws[#log.draws].before
      if last.wait==1 then
         for _,h in ipairs(log.hands)do if h.order==last.coreSelectionsMade+1 then held=h.after end end
      end
   end
   shrink("field",true)
   if cfg.arm and not compared then
      local _,t=view(units)
      local a=P.handoff(t)
      if a then
         local d=assert(log.transition,"Missed comparison")
         equal(d.arm,cfg.arm,"arm")
         equal(a.receiver,d.receiver,"successor");equal(a.victim,d.victim,"retiring hero")
         equal(step-1,d.step,"decision point")
         compared=true
         if d.arm=="absorb"then accept(a,"field");successor=a.receiver end
      else equal(log.transition,nil,"premature transition")end
   else equal(log.transition,nil,"repeated transition")end
   equal(step,#log.steps+1,"remaining steps")
   local v,t=view(units)
   local saved,counts,roles={},{},{}
   for sym,d in pairs(t.saved)do saved[sym]=d.id end
   equal(saved,log.reserves,"reserves")
   for i,u in ipairs(units)do
      local role=t.keep[u.id]or(u.follower and "follower"or"spare")
      local group=(role=="support"or role=="follower")and role or "other"
      counts[group]=(counts[group]or 0)+1
      local x,y=policy.position(t,u,counts[group])
      roles[i]={id=u.id,role=role,x=math.min(394,math.max(x,234)),y=math.min(244,math.max(y,174))}
   end
   equal(roles,log.roles,"formation")
   if V then pressure=V.pressure(log.settlement)end
end
