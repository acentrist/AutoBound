-- The opening solver still chooses and levels the first Phantom. After
-- that, build the back line from actual Prism A drops. Keep the older
-- allocation for formations that have not reached that transition.
do
local F,P,V,T=Expedition.pilot,Expedition.policy,Expedition.vanguard,Expedition.transfer
local roster,absorb=F.roster,V.absorb
local level=P.count
local function ready(u)
   return level(u,"blind")>0 and level(u,"earthquake")>0
end
local function earlier(a,b)
   if a.level~=b.level then return a.level>b.level end
   if T.cost(a)~=T.cost(b)then return T.cost(a)<T.cost(b)end
   return a.id<b.id
end
local function preferLeader(a,b)
   local x,y=level(a,"overlord"),level(b,"overlord")
   if x~=y then return x>y end
   return earlier(a,b)
end
-- Rank three and all three awakenings can arrive before the first
-- Overlord. Use the intake order for the candidates already on this branch.
local book=Expedition.book
local seraphBranch=book.forms[book.owners.A09].parent
local function seraph(u)
   return u.owner=="A09"or u.rank==2 and u.form==seraphBranch
end
function F.isRecruiter(u,units)
   if not seraph(u)then return false end
   if not units then return level(u,"overlord")>0 end
   for _,other in ipairs(units)do
      if other.id~=u.id and seraph(other)and preferLeader(other,u)then return false end
   end
   return true
end
-- Six support slots leave the Phantom and the lead Seraph on an eight-slot
-- field. Keep four trained controllers during the transition from older saves.
local maxSupport,minimumControl=6,4
local recruit={"overlord","majesty","execute","relentless","transfer"}
local quakeHand={"overlord","majesty","execute","earthquake","transfer"}
local support={"blind","earthquake","relentless","volley","transfer"}
local splitOrder={"blind","earthquake","relentless","transfer","soul_split"}
local bashOrder={"blind","earthquake","relentless","transfer","bash"}
local phantom={"majesty","earthquake","lifesteal","relentless","transfer","volley"}
-- Keep the backup aura through the transition. A trained Phantom can
-- trade it for Chain once Seraph supplies the full aura on its own.
local reserveHand={"majesty","earthquake","lifesteal","transfer","volley"}
local crowdHand={"earthquake","lifesteal","transfer","volley","chain"}
local reserveTarget={majesty=5,earthquake=5,lifesteal=5,transfer=5,volley=5}
-- Spread Earthquake first. Raise it to L5 once the back line is in
-- place to shorten the cooldown from seven seconds to six. Stop Transfer
-- at L4 for 40% per neighbour. L5 spreads 30% to three targets instead.
local control={blind=5,earthquake=5,relentless=5,transfer=4}
local wanted=T.copy(control)
wanted.volley=5
local finalLevel=5
local primary=F.recruitLevels
local function crowdReady(hero)
   return level(hero,"earthquake")==wanted.earthquake and level(hero,"transfer")>=4
      and level(hero,"volley")>0 and level(hero,"lifesteal")>0
end
local function preferSupport(a,b)
   if ready(a)~=ready(b)then return ready(a)end
   local x=level(a,"blind")+level(a,"earthquake")
   local y=level(b,"blind")+level(b,"earthquake")
   if x~=y then return x>y end
   if T.cost(a)~=T.cost(b)then return T.cost(a)<T.cost(b)end
   return earlier(a,b)
end
-- Older archers can keep both control marks. A third mark would
-- displace one of them. The two lower-grade Engineers have distinct limits.
local legacy={blind=5,earthquake=1}
local short={D04={blind=5,earthquake=5},A06={blind=5,earthquake=5,relentless=5}}
local function targets(u)
   -- The first copy replaces Volley. Keep the veteran through upgrades
   -- and on resume, even if the other supports have been reordered.
   if u.owner=="A09"and level(u,"volley")==0 and (level(u,"soul_split")>0 or level(u,"bash")>0)then
      for key,n in pairs(control)do if level(u,key)<n then return wanted end end
      return control
   end
   if u.grade=="prism"then return wanted end
   return short[u.owner]or legacy
end
local function needs(u,key)
   local n=targets(u)[key]
   return n and level(u,key)<n
end
function F.trained(u,leader)
   if u.rank~=3 then return false end
   if leader and F.quakeLead(u)then return level(u,"earthquake")==wanted.earthquake end
   for key,n in pairs(leader and primary or targets(u))do
      if level(u,key)<n then return false end
   end
   return true
end
-- A single rear Seraph supplies a secondary target for the recruiter's
-- Transfer. Commit only after both Engineers and all controllers are ready.
-- Keep the same holder on resume, even if its level or roster order changes.
local function splitReceiver(t)
   if not t.controllers or t.exchange or t.search or t.free~=0 then return end
   local eclipse,partner,first,holder
   for _,u in ipairs(t.controllers)do
      if not F.trained(u)then return end
      if u.owner=="A10"then eclipse=true
      elseif u.owner=="D04"or u.owner=="A06"then partner=true
      elseif u.owner=="A09"then
         if level(u,"soul_split")>0 then
            if not holder or level(u,"soul_split")>level(holder,"soul_split")then holder=u end
         elseif level(u,"volley")>0 and (not first or u.id<first.id)then first=u end
      end
   end
   if eclipse and partner then
      if holder and level(holder,"soul_split")>=finalLevel then return nil,true end
      return holder or first
   end
end
-- Blind alone leaves Grimwolf free to summon. Finish each remaining
-- Seraph's on-hit stun before trading the next Volley. Eclipse keeps it.
local function bashReceiver(line)
   local best,rank
   for _,u in ipairs(line)do
      if u.owner=="A09"and level(u,"soul_split")==0 then
         local n=level(u,"bash")
         if n<finalLevel and (not best or n>rank or n==rank and u.id<best.id)then
            best,rank=u,n
         end
      end
   end
   return best
end
local function goal(t)
   local line=t.controllers or t.archers
   local leader=t.seraph
   -- Early transfers can fill an open slot with Earthquake. A completed
   -- Chain distinguishes the late hand from that incidental mark.
   local chained=level(t.hero,"chain")==5
   t.leadQuake=chained and F.quakeLead(leader)
   local capacity=level(leader,"overlord")
   if capacity<3 then return "D",capacity==0 and "first_recruit"or "recruits"end
   if level(leader,"majesty")<primary.majesty then return "W","aura"end
   if (t.controllers or #line<maxSupport-1)and t.free>0 then return "A","seraph"end
   for _,u in ipairs(line)do
      if level(u,"earthquake")==0 then return "W","earthquake"end
   end
   if capacity<primary.overlord then return "D","power"end
   if level(leader,"execute")<primary.execute then return "D","execute"end
   if level(leader,"transfer")<primary.transfer then return "M","transfer"end
   if not t.leadQuake and level(leader,"relentless")<primary.relentless then return "D","relentless"end
   for _,u in ipairs(line)do
      if needs(u,"blind")then return "A","blind"end
      if needs(u,"relentless")then return "D","relentless"end
   end
   for _,u in ipairs(line)do
      if needs(u,"volley")then return "A","volley"end
      if needs(u,"transfer")then return "M","transfer"end
   end
   if #line>=maxSupport or t.free==0 then
      for _,u in ipairs(line)do
         if needs(u,"earthquake")then return "W","earthquake"end
      end
      if level(t.hero,"earthquake")<wanted.earthquake then return "W","earthquake"end
   end
   if t.search then return t.search.symbol,t.search.task end
   t.split,t.complete=splitReceiver(t)
   if t.split then return "S","soul_split"end
   -- Keep the original recruitment and Phantom transitions. Only then
   -- add an independent ranged stun in case both melee sources fall.
   if t.complete and chained and crowdReady(t.hero)then
      t.leadQuake=true
      -- Advanced W and Legendary W can train different fighters on one spin.
      t.bash=bashReceiver(t.controllers)
   end
   if t.leadQuake and level(leader,"earthquake")<wanted.earthquake then return "W","lead_quake"end
   if t.bash then return "W","bash"end
   return "A","support"
end

local function keep(t,u,role)
   if T.cost(u)>t.free then return false end
   t.keep[u.id]=role
   t.free=t.free-T.cost(u)
   return true
end
local function reserve(t)
   local best
   for _,u in ipairs(t.paid)do
      if not t.keep[u.id]and u.symbol==t.target and u.level==1 and u.rank==1 and #u.imprints==0
         and (u.grade=="normal"or u.grade=="advanced")and T.cost(u)<=t.free then
         if not best or T.cost(u)<T.cost(best)or T.cost(u)==T.cost(best)
            and u.grade=="normal"and best.grade~="normal"then best=u end
      end
   end
   if best then keep(t,best,"seal");t.saved[t.target]=best end
end

function F.roster(v)
   local t=roster(v)
   if not t.late or not t.ready or t.hero.owner~="W09"or not t.seraph then return t end
   local group={}
   for _,u in ipairs(t.paid)do
      if u.symbol=="A"and u.grade=="prism"then group[#group+1]=u end
   end
   if #group<2 then return t end
   -- A marked or leveled archer disables the spawn tie-break.
   local best=1
   for i,u in ipairs(group)do
      if u.id==t.firstArcher then best=i;break end
      if preferLeader(u,group[best])then best=i end
   end
   local leader=table.remove(group,best)
   if T.cost(leader)+T.cost(t.hero)>v.limit then return t end
   local previous=t.archers
   t.prism=true
   t.seraph=leader
   t.saved,t.keep,t.free,t.archers={},{},v.limit,{}
   keep(t,t.hero,"carry")
   keep(t,leader,"seraph")
   table.sort(group,preferSupport)
   t.controllers=F.supportPlan(t,group,minimumControl,maxSupport)
   if t.controllers then
      for _,u in ipairs(t.controllers)do
         assert(keep(t,u,"support"))
         if u.symbol=="A"then t.archers[#t.archers+1]=u end
      end
      t.target,t.task=goal(t)
      return t
   end
   -- Never trade a developed line for six level-one bodies on resume.
   -- A trained controller remains until its replacement has a partner.
   local mature=0
   for _,u in ipairs(previous)do if ready(u)then mature=mature+1 end end
   local trained=0
   for _,u in ipairs(group)do if ready(u)then trained=trained+1 end end
   local stay=math.min(mature,math.max(0,minimumControl-trained))
   local function add(u)
      if #t.archers<maxSupport and not t.keep[u.id]and keep(t,u,"support")then
         t.archers[#t.archers+1]=u
         return true
      end
   end
   for _,u in ipairs(previous)do
      if stay>0 and ready(u)and add(u)then stay=stay-1 end
   end
   for _,u in ipairs(group)do
      if #t.archers>=maxSupport-1 and not ready(u)then break end
      add(u)
   end
   t.target,t.task=goal(t)
   if t.task=="support"then
      for _,u in ipairs(group)do add(u)end
      t.target,t.task=goal(t)
   end
   if v.seal and t.task~="support"then reserve(t)end
   -- During a conversion from an older lineup the remaining slot can
   -- train a second Prism without giving up a reserved Bloodline donor.
   if mature>0 and t.free>0 then
      for _,u in ipairs(group)do add(u)end
   end
   for _,u in ipairs(previous)do
      if ready(u)or u.rank>1 then add(u)end
   end
   return t
end

local function choose(t,tag)
   local line=t.controllers or t.archers
   local leader=t.seraph
   local hand=t.leadQuake and quakeHand or recruit
   if primary[tag]and level(leader,tag)<primary[tag]and not (tag=="relentless"and t.leadQuake)then
      return leader,hand
   end
   if tag=="soul_split"and t.split then return t.split,splitOrder end
   if tag=="bash"and t.bash then return t.bash,bashOrder end
   if wanted[tag]then
      local best
      for _,u in ipairs(line)do
         if needs(u,tag)
            and (not best or level(u,tag)<level(best,tag)or level(u,tag)==level(best,tag)and earlier(u,best))then
            best=u
         end
      end
      if best then return best,support end
   end
   local chain=level(t.hero,"chain")
   if tag=="chain"and chain<5 and t.complete and crowdReady(t.hero)then
      return t.hero,crowdHand
   end
   -- Reconstruct the choice from the actual hand after a resume. Surplus
   -- Prism W donors must not alternate the fifth slot back to Majesty.
   local trainedChain=chain>0 and crowdReady(t.hero)
   if tag=="majesty"and trainedChain then return leader,hand end
   if tag=="majesty"and level(t.hero,tag)==0 or tag=="earthquake"and level(t.hero,tag)<wanted.earthquake then
      return t.hero,phantom
   end
   if leader.level<95 or tag=="overlord"or tag=="timeless"or tag=="chain"then return leader,hand end
   for _,u in ipairs(line)do
      if u.grade=="prism"and u.rank<3 then return u,support end
   end
   if t.complete then
      if tag=="transfer"or reserveTarget[tag]and level(t.hero,tag)<reserveTarget[tag]then
         return t.hero,trainedChain and crowdHand or reserveHand
      end
   elseif tag=="transfer"or tag=="lifesteal"then return t.hero,phantom end
   return leader,hand
end

function V.absorb(v,t,donor,deploy)
   if not t.prism then return absorb(v,t,donor,deploy)end
   if not donor and not deploy and v.used<=v.limit then return end
   local swap=t.exchange
   if swap and donor==swap.victim then return end
   if swap and not donor and not t.keep[swap.victim]then
      return {victim=swap.victim,receiver=swap.receiver,imprints=support,
              reason=deploy and "train"or "capacity",branch=swap.branch}
   end
   local victim
   for _,u in ipairs(t.paid)do
      local role=t.keep[u.id]
      if donor==u.id and (not role or role=="seal")or not donor and not role then
         if not victim or u.level<victim.level or u.level==victim.level and u.id<victim.id then victim=u end
      end
   end
   if not victim then return end
   local receiver,order=choose(t,victim.signature)
   assert(receiver~=victim and t.keep[receiver.id],"Missing retained receiver")
   return {victim=victim.id,receiver=receiver.id,imprints=order,
           reason=donor and "reserve"or deploy and "train"or"capacity"}
end
end
