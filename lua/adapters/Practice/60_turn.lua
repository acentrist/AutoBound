-- Preparation always yields to the normal update and rendering loop.
-- A new turn starts only after the preceding settlement has been observed.
do
local V=Expedition.vanguard
local policy=V or Expedition.policy
local function begin(t)
   local v,team=Run.view()
   t.plan=policy.spin(v,team)
   Run.record("plan",{wave=Run.wave,input=v,choice=t.plan})
   t.stage="spins"
end
local function train(t,deploy)
   local v,team,raw=Run.view()
   local intake
   if not deploy and not t.redeemed and t.attempt==t.plan.bet then
      t.redeemed=true
      local key
      if V then key=V.redeem(team,t.plan)
      else key=t.plan.donor or policy.match(team,t.plan.target)end
      if key then intake=policy.absorb(v,team,key,false)end
   end
   if not intake and (deploy or v.used>v.limit)then intake=policy.absorb(v,team,nil,deploy)end
   if intake then
      Run.intake(intake,raw,v)
      return true
   end
   assert(v.used<=v.limit,"No legal roster within the slot limit")
   return false
end
local function admit(t)
   local b=Run.b
   if not __slotCanStartBattleNow()then return end
   local v,team,raw=Run.view()
   local w=Run.wave
   assert(v.used<=Run.limit and not Run.landed and Run.admitted~=w and b.wave.id+1==w)
   local roles=Run.place(v,team,raw)
   local p={input=v,roles=roles,hp=b.baseHP,shield=not not b._earlyBaseShieldUsed,cores={},items={}}
   for i,c in ipairs(K.exportState())do p.cores[i]=c.id end
   for i,x in ipairs(ui._itemPurchased or {})do p.items[i]=take(x,"id level")end
   t.stage="admission"
   Run.issue("battle",p,function()
      assert(__slotCanStartBattleNow(),"Admission guard changed")
      __slotRequestManualBattleStart(true)
   end,function()
      if b.mode=="battle" and b.wave.id==w then
         Run.admitted=w
         local entry=Run.admitRoster(b,v.units,w)
         return "accepted",{wave=w,hp=b.baseHP,actors=#b.allies,entryIds=entry,shield=not not b._earlyBaseShieldUsed}
      end
   end,900)
end
function Run.drive()
   local b=Run.b
   local t=Run.turn
   if not t then
      t={stage="stones",used={},attempt=1,start=Run.step,first=Run.frame}
      Run.turn=t
      Run.record("open",{wave=Run.wave,state=Run.quick()})
   end
   assert(Run.step-t.start<18000,"Preparation timed out")
   if Run.frame==t.first or phase~="spin"or uiLocked or pauseOverlayState and pauseOverlayState.active then return end
   if scrollIntroAnim and scrollIntroAnim.slideState and scrollIntroAnim.slideState~="done"then return end
   -- The first Endless door uses the same modal slot as an awakening.
   if b.endless.doorDepth and Run.door()then return end
   if b.classSelect or b.awakeningModal then Run.classes();return end
   if Run.spinning()then return end
   if Run.cores()then return end
   if #b.rosterSymbols~=#b.rosterUnits then return end
   if Run.classes()then return end
   if b.imprintModal then error("Unexpected imprint prompt")end
   if t.stage=="shop" and ui._shopMode then Run.shop(t);return end
   if t.stone then Run.stone(t);return end
   if not __slotCanPrepareBattlefieldNow()then return end
   if t.stage=="stones"then
      if Run.stone(t)then return end
      t.stage="contract"
   end
   if t.stage=="contract"then
      t.stage="shop"
      if Run.hire()then return end
   end
   if t.stage=="shop"then
      if Run.shop(t)then return end
      begin(t)
   end
   if t.stage=="spins" then
      if t.assist and Run.assist(t)then return end
      if t.attempt<=6 then
         if train(t,false)then return end
         if spinsLeft>0 and (freeSpinCredits>0 or coins>=Run.price())then
            Run.spin(t)
            return
         end
      end
      t.stage="deploy"
   end
   if t.stage=="deploy" then
      if train(t,true)then return end
      admit(t)
   end
end
end
