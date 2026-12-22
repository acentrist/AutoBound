-- Treat lock state as an observation. A changed unit never inherits a
-- previous object's permission to unlock, even if its row looks identical.
do
local H=Expedition.hold
local owned=setmetatable({},{__mode="k"})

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
   if not W.bulk then return end
   local donor=assert(raw[a.victim])
   local p
   if (not v.seal or t.absorbed)and not t.individual then p=H.plan(v,team,a,deploy)end
   if p then
      local locked,ours={},{}
      for id,u in pairs(raw)do
         if u.absorbLocked==true then locked[id]=true;ours[id]=owned[u]end
      end
      local changes=H.protection(p,locked,ours,lockSeconds)
      if changes then
         if #changes==0 then return {plan=p,roster=v.units}end
         return nil,changes[1]
      end
   end
   if donor.absorbLocked==true then
      assert(owned[donor],"Selected donor has an external lock")
      return nil,{id=a.victim,enabled=false}
   end
end
end
