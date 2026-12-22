-- Treat lock state as an observation. A changed unit never inherits a
-- previous object's permission to unlock, even if its row looks identical.
do
local H=Expedition.hold
local owned=setmetatable({},{__mode="k"})
function W.ownedLocks()
   local ids={}
   for _,u in ipairs(W.b.rosterUnits)do
      if owned[u]then
         assert(u.absorbLocked==true and not u.isShadowMinion,"Lost owned lock")
         ids[#ids+1]=W.id(u)
      end
   end
   return ids
end
function W.bindLocks(ids,raw)
   assert(W.resumed and not W.started and not next(owned),"Locks already restored")
   for _,id in ipairs(ids)do
      local u=raw[id]
      assert(u and not u.isShadowMinion and u.absorbLocked==true and not owned[u],"Missing saved lock")
      owned[u]=true
   end
end

function W.lockProof(u,enabled)
   local id=W.id(u)
   local b=W.b
   local prior={}
   local n=#b.rosterUnits
   local function read(member)return member.absorbLocked==true end
   assert(type(enabled)=="boolean"and read(u)~=enabled and (enabled or owned[u]),"Unexpected lock ownership")
   for _,member in ipairs(b.rosterUnits)do prior[member]=read(member)end
   assert(prior[u]~=nil and not u.isShadowMinion,"Invalid lock target")
   local function unchanged()
      if #b.rosterUnits~=n then return false end
      local seen={}
      for _,member in ipairs(b.rosterUnits)do
         if prior[member]==nil or seen[member]or member~=u and prior[member]~=read(member)then return false end
         seen[member]=true
      end
      return seen[u]and W.knownId(u)==id and not u.isShadowMinion
   end
   local function guard()
      return unchanged()and read(u)~=enabled and not b.imprintModal and not b.classSelect
         and not b.awakeningModal and b.mode=="spin"
   end
   local function ack()
      assert(unchanged(),"Changed roster or wrong lock")
      if read(u)~=enabled then return end
      owned[u]=enabled or nil
      return {id=id,locked=read(u),count=n}
   end
   return {info={id=id,enabled=enabled,before=read(u),count=n},guard=guard,ack=ack}
end

-- Ask for one toggle at a time. The next frame rebuilds both the strategy
-- and the lock list. The first absorption with Bloodline stays individual.
function W.protectGroup(t,v,team,raw,a,deploy,lockSeconds)
   local donor=assert(raw[a.victim])
   local p,why,estimate
   if not W.bulk then why="disabled"
   elseif t.individual then why="individual fallback"
   elseif v.seal and not t.absorbed then why="first Bloodline"
   else p,why=H.plan(v,team,a,deploy)end
   if p then
      local locked,ours={},{}
      for id,u in pairs(raw)do
         if u.absorbLocked==true then locked[id]=true;ours[id]=owned[u]end
      end
      local changes
      -- Estimate reuse only for a long remaining horizon. Always perform
      -- and charge each actual toggle in the journal, including releases.
      local uses=(W.waves==0 or W.waves-W.wave>=10)and 3 or 1
      changes,why,estimate=H.protection(p,locked,ours,lockSeconds,team.keep,uses)
      if changes then
         if #changes==0 then return {plan=p,roster=v.units}end
         return nil,changes[1]
      end
   end
   if donor.absorbLocked==true then
      assert(owned[donor],"Selected donor has an external lock")
      return nil,{id=a.victim,enabled=false}
   end
   return nil,nil,why,estimate
end

-- The lock is on the selected unit's panel. Wait for that panel to slide
-- into place. If it never appears, dismiss the preview without clicking.
function W.requestLock(t,u,proof)
   local api=W.bulkInput
   local row=W.find(u)
   if not row or row.group~="unit"or not api.available()then return false end
   local info=proof.info
   W.present(info.enabled and "protect unit"or "unlock donor")
   local function ready()
      local p=W.pending
      if not p.preview then return true end
      assert(p.preview==u,"Changed protection preview")
      local target=api.button(u)
      if not target then
         p.focus=nil
         if W.time()-p.issued<1.5 then return false end
         p.dismiss=true
      elseif not p.focus then
         p.focus=true;p.delay=.06
         if W.pointer then W.pointAt(p,target,"focus")end
         return false
      end
      return true
   end
   local function ack()
      if W.pending.dismiss then
         assert(proof.guard(),"Dismissed lock changed the roster")
         t.individual=true;t.unavailable=u
         return {id=info.id,count=info.count,locked=info.before,skipped=true}
      end
      return proof.ack()
   end
   return W.issue("absorb_lock","panel_lock",info,ack,proof.guard,5,ready)
end

-- The previous transaction must finish before reconsidering the roster.
-- A missing control before delivery can only fall back to the same pair.
function W.prepareGroup(t,v,team,raw,a,deploy)
   local bridge=W.bulkInput
   if not bridge then return false,nil,W.bulk and "unavailable"or "disabled"end
   local group,change,why,estimate=W.protectGroup(t,v,team,raw,a,deploy,bridge.lockSeconds)
   if change then
      local u=raw[change.id]
      local proof=W.lockProof(u,change.enabled)
      if t.individual and not change.enabled and change.id==a.victim and t.unavailable==u then
         error("Cannot release selected donor")
      end
      if W.requestLock(t,u,proof)then return true end
      t.individual=true
      assert(change.enabled or change.id~=a.victim,"Cannot release selected donor")
      return true
   end
   return false,group,why,estimate
end

function W.tryGroup(t,q,targets)
   local button
   for _,c in ipairs(targets)do
      if type(c.id)=="string"and c.id:match("^imprint_absorbAll_[1-7]$")and W.find(c.id,targets)then
         assert(not button,"Ambiguous hold control")
         button=c.id
      end
   end
   q.holdControl=button
   if not q.group then return false end
   local proof=button and W.bulkInput.canHold()and W.holdEvidence(q)
   if not proof then
      -- A new modal can be visible one frame before it lists its buttons.
      q.opened=q.opened or W.time()
      if not button and W.time()-q.opened<.45 then return W.wait("hold control")end
      q.singleReason=button and "eligibility"or "button"
      W.record("state",{holdSkipped=q.singleReason,victim=q.info.victim})
      q.group=nil;t.individual=true
      return false
   end
   local n=#q.group.plan.victims
   W.present("hold absorb "..n)
   return W.issue("bulk_intake",button,proof.info,function()
      local done=W.bulkInput.finished()
      local receipt=proof.observe(W.pending.id,done)
      if not receipt then return end
      W.pending.holding=nil
      t.intake=nil;t.absorbed=true
      return receipt
   end,proof.guard,12+H.seconds(n))
end
end
