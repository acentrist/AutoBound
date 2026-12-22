-- Project a run of conversions using the ordinary individual policy. The
-- game can reorder one family by distance, then proceed to the next grade.
do
local V,T,F=Expedition.vanguard,Expedition.transfer,Expedition.pilot
local H={}
Expedition.hold=H

local grades={normal=1,advanced=2,rare=3}
local function plain(u)
   -- Keep the same paid capacity at every step. Charge each Lunchbox,
   -- Golden Egg and Growth Acceleration to the body that actually leaves.
   return u and not u.follower and u.rank==1 and u.level==1 and #u.imprints==0
      and grades[u.grade]and T.cost(u)==1 and T.trait(u,"12")<=5
end

function H.plan(view,team,first,deploy)
   if not first or first.reason~=(deploy and "train"or "capacity")then return nil,"special choice"end
   if not team.late or not team.ready then return nil,"building team"end
   local rows={}
   for _,u in ipairs(view.units)do rows[u.id]=u end
   local host,seed=rows[first.receiver],rows[first.victim]
   if not plain(seed)then return nil,"special donor"end
   if not host or (host.owner~="A09"and host.owner~="W09")
      or host.rank~=3 or host.awakened~=3 or host.grade~="prism"or #host.imprints~=5 then
      return nil,"recipient"
   end
   -- Never redirect a Bloodline reserve, a new mark, a matching upgrade,
   -- a rank or an awakening to make a batch.
   local v=T.copy(view)
   v.context=team.context
   local data={receiver=host.id,level=host.level,marks=host.imprints,first=first.victim,
               signature=T.signature(seed),grade=seed.grade,victims={},protect={},followers={},rewards={}}
   local a,seen,previous=first,{},seed
   while a and a.receiver==host.id and a.reason==first.reason do
      local u=rows[a.victim]
      if not plain(u)or seen[u.id]or team.keep[u.id]or grades[u.grade]<grades[previous.grade]
         or u.grade==previous.grade and u.symbol~=previous.symbol then break end
      local request,index=F.imprint(host,u,a.imprints,team.context)
      local after,effect=T.apply(host,u,request,index)
      if effect.kind~="convert"then break end
      -- Different Lunchbox values may cross a policy threshold on different
      -- steps. Rebuild on the other side with a single ordinary transfer.
      if host.owner=="W09"and (host.level<235 and after.level>=235
         or host.level<=680 and after.level>680)then break end
      previous=u
      data.gain=data.gain or effect.net
      data.victims[#data.victims+1]=u.id
      data.rewards[#data.rewards+1]={id=u.id,gain=effect.net,gold=effect.gold,essence=effect.essence}
      seen[u.id]=true
      local remaining={}
      for _,x in ipairs(v.units)do
         if x.id~=u.id then remaining[#remaining+1]=x.id==host.id and after or x end
      end
      host=after
      v.units=remaining
      v.used=v.used-T.cost(u)
      if not deploy and v.used<=v.limit then break end
      team=F.roster(v)
      if not team.late or not team.ready then break end
      a=V.absorb(v,team,nil,deploy)
   end
   if #data.victims<4 then return nil,"fewer than 4 compatible"end
   for _,u in ipairs(v.units)do
      if u.follower then data.followers[#data.followers+1]=u.id
      elseif u.id~=host.id then data.protect[#data.protect+1]=u.id end
   end
   return data
end

-- Only an exact match authorizes the hold. The selected donor is a
-- tie-breaker within its grade and rank, never a protection mechanism.
function H.sameVictims(plan,ids)
   if not ids or #ids~=#plan.victims then return false end
   local left={}
   for _,id in ipairs(plan.victims)do left[id]=true end
   for _,id in ipairs(ids)do
      if not left[id]then return false end
      left[id]=nil
   end
   return next(left)==nil
end

function H.sameOrder(plan,ids,rows)
   if not H.sameVictims(plan,ids)then return false end
   for i,id in ipairs(ids)do
      local actual,wanted=rows[id],rows[plan.victims[i]]
      if not actual or not wanted or actual.grade~=wanted.grade or actual.symbol~=wanted.symbol then return false end
   end
   return true
end

function H.seconds(n)
   local total,step=.45,.5
   for i=2,n do total=total+step;step=math.max(.28,step*.92)end
   return total
end

-- Charge both the lock and its future release up front, even for a
-- permanent team member. A change of recipient must pay for its own costs.
function H.savesTime(plan,newLocks,lockSeconds)
   local n=#plan.victims
   local manual=1.09*n
   local batch=1.1+H.seconds(n)+2*newLocks*lockSeconds
   return manual-batch>=.5
end

-- Resolve protection from a fresh observation after each toggle. A lock
-- set by anyone else is never a candidate for automatic release.
function H.protection(plan,locked,owned,lockSeconds)
   local changes={}
   for _,id in ipairs(plan.protect)do
      if not locked[id]then changes[#changes+1]={id=id,enabled=true}end
   end
   if not H.savesTime(plan,#changes,lockSeconds)then return nil,"lock cost"end
   for _,id in ipairs(plan.victims)do
      if locked[id]then
         if not owned[id]then return nil,"external lock"end
         changes[#changes+1]={id=id,enabled=false}
      end
   end
   return changes
end
end
