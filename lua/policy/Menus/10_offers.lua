-- Finite offers for the Nudge profile. Do not change the historical expedition policy.
do
local M,V,T,C,P=assert(Expedition.menus),Expedition.vanguard,Expedition.transfer,Expedition.choices,Expedition.policy
local Core=M.coreIds
local manual={}
for _,id in ipairs(M.manual)do manual[id]=true end
local F={}
Expedition.pilot=F

local function integer(n)
   return type(n)=="number"and n>=0 and n<math.huge and math.floor(n)==n
end
local function known(id)
   local k=assert(M.cores[id],"Unknown core "..tostring(id))
   assert(k~="other machine","Blast offer on Nudge")
end

-- Apply only observed reductions, in the order established by spin_discounts.
-- Gold Tooth can waive the ordinary charge without spending a free credit.
function F.price(v)
   assert(integer(v.base)and integer(v.left)and integer(v.credits)and integer(v.last),
          "Invalid spin budget")
   if v.credits>0 or v.waived then return 0 end
   local cost=v.leaf and math.floor(v.base/2)or v.base
   if v.rewind then cost=cost-25 end
   if v.nudge then cost=cost-50 end
   if v.left==1 then cost=cost-v.last end
   return math.max(0,cost)
end

-- Compile the ordered controls for a single ordinary spin. Cooldowns and
-- availability are observed by the adapter. A second click can disarm X2.
function F.manual(v,plan,ready,pending)
   assert(integer(v.price)and integer(v.left)and integer(v.gold)and integer(v.n)and v.n>0
          and type(v.credit)=="boolean"and (not v.credit or v.price==0),"Invalid ordinary spin")
   assert(M.weights[plan.target]and integer(plan.bet)and plan.bet>0 and type(v.grid)=="string"
          and #v.grid==9 and not v.grid:find("[^AWSDMHJ]"),"Invalid manual target")
   for id,enabled in pairs(ready)do
      assert(manual[id]and type(enabled)=="boolean","Unknown manual control")
   end
   local intent=V.arm(v,plan,ready[Core.HammerOfFate],pending)
   local targets={[Core.OldCrown]=intent.crown and plan.target,[Core.BanStamp]=intent.ban and intent.ban[1],
                  [Core.X2]=intent.double,[Core.HammerOfFate]=intent.hammer}
   local result={}
   for _,id in ipairs(M.manual)do
      if ready[id]and targets[id]then result[#result+1]={id=id,target=targets[id]}end
   end
   return result
end

function F.core(v)
   assert(#v.held<=M.coreSlots and #v.cards==3 and integer(v.price)and integer(v.essence)
          and integer(v.spent)and integer(v.free)and integer(v.order)and v.order>0
          and integer(v.attempt)and v.attempt>0,"Incomplete core offer")
   local copy,seen=T.copy(v),{}
   local complete=0
   copy.held={}
   for i,k in ipairs(v.held)do
      known(k);assert(not seen[k],"Duplicate equipped core")
      copy.held[i],seen[k]=k,true
      if M.cores[k]=="target"then complete=complete+1 end
   end
   -- Break ties between expendable cores by ID. Never reorder the visible hand.
   table.sort(copy.held)
   for _,k in ipairs(v.cards)do
      known(k);assert(not seen[k],"Duplicate or already equipped offer")
      seen[k]=true
   end
   if complete==#M.offers.targets then return {kind="skip"}end
   local a=C.core(M.offers,copy)
   if a.kind=="reroll"then assert(v.price>0 or v.free>0,"Missing free reroll")end
   return a
end

-- Keep room for the team's permanent equipment. Burning Heart is the
-- last high-risk purchase, once followers and control are established.
local kit={}
for id,item in pairs(M.items)do if item.action=="reserve slot"then kit[id]=true end end
local scope,rapid,heart="15","38","48"
function F.shop(v,units,c)
   local n,upgrade=0,false
   for id,rank in pairs(c.gear)do
      n=n+1
      local item=assert(M.items[id],"Unknown item")
      assert(integer(rank)and rank>=1 and rank<=item.max,"Unexpected gear level")
      if item.action~="skip"and rank<item.max then upgrade=true end
   end
   assert(n<=M.itemSlots and integer(v.essence)and integer(v.step)and v.step>=1 and integer(v.price)
          and integer(v.order)and #v.cards>0,"Incomplete shop offer")
   local copy=T.copy(v)
   copy.cards={}
   for i,x in ipairs(v.cards)do
      local catalog=assert(M.items[x.id],"Unknown shop item")
      local level=c.gear[x.id]or 0
      assert(type(x.available)=="boolean"and (not x.available or integer(x.cost))
             and (x.level==nil or x.level==level),"Stale shop card")
      local item=T.copy(x)
      item.available=x.available and level<catalog.max and (level>0 or n<M.itemSlots)and catalog.action~="skip"
      copy.cards[i]=item
   end
   if v.step>10 then return {kind="leave"}end
   local missing=0
   for id in pairs(kit)do
      if not c.gear[id]and not (id==scope and c.gear[rapid])then missing=missing+1 end
   end
   local line=F.line(units)
   local stable=c.wave>100 and not c.pressure and line.followers==4 and line.dual>=4 and line.overlord>=3
   -- Avoid paid redraws for a full kit, or for a reserved Burning Heart
   -- slot before the formation is ready. This also covers legacy gear.
   if not upgrade and (n==M.itemSlots or n==M.itemSlots-1 and missing==1 and not c.gear[heart]and not stable)then
      return {kind="leave"}
   end
   local pick
   for i,card in ipairs(copy.cards)do
      if card.available then
         local id=card.id
         if not c.gear[id]and not kit[id]and M.itemSlots-n<=missing then card.available=false end
         -- Do not buy a second targeting item on a pre-existing save.
         -- Scatter Scope spreads Blind without a shared reload interval.
         if id==scope and c.gear[rapid]then card.available=false end
         if card.available and v.essence>=card.cost then
            if id==heart and stable then return {kind="buy",pos=i,id=id}end
            if id==scope and c.wave>30 and not c.pressure and not pick then pick=i end
         end
      end
   end
   if pick then return {kind="buy",pos=pick,id=scope}end
   local field={}
   for i,u in ipairs(units)do field[i]=T.copy(u)end
   return V.shop(M.offers,copy,field,c)
end

local reward={core=1,gold=2,essence=3,fate=4}
local supplied={gold=1,essence=2,core=3,fate=4}
local function rewards(held)
   local seen,n={},0
   for _,k in ipairs(held or {})do
      known(k)
      assert(not seen[k],"Duplicate core at door")
      seen[k]=true
      if M.cores[k]=="target"then n=n+1 end
   end
   assert(not held or #held<=M.coreSlots,"Unexpected core capacity")
   return n==#M.offers.targets and supplied or reward
end
-- Several Seraphs can share the field. Count the recruiter once, and
-- include every other trained archer when evaluating control coverage.
function F.line(units)
   local r={followers=0,dual=0,overlord=0,capped=0,open=0}
   for _,u in ipairs(units)do
      if u.follower then r.followers=r.followers+1
      elseif u.owner=="A09"then
         local n=u.imprints and P.count(u,"overlord")or 0
         if not r.leader or n>r.overlord or n==r.overlord and (u.level or 0)>(r.leader.level or 0)then
            r.leader,r.overlord=u,n
         end
      end
   end
   for _,u in ipairs(units)do
      if u~=r.leader and u.symbol=="A"and (u.grade=="advanced"or u.grade=="rare"or u.grade=="prism")then
         local blind=P.count(u,"blind")
         if blind>0 and P.count(u,"earthquake")>0 then r.dual=r.dual+1 end
         if blind==5 then r.capped=r.capped+1 else r.open=r.open+1 end
      end
   end
   return r
end
local function late(wave,units)
   if wave<150 then return false end
   local r=F.line(units)
   return r.followers>=4 and r.dual>=4 and r.overlord>=3
end
local function better(a,b,low,ready)
   if ready then
      local x,y=a.hp*(low+b.atk),b.hp*(low+a.atk)
      if x~=y then return x<y end
   end
   if a.reward~=b.reward then return a.reward<b.reward end
   if a.key~=b.key then return a.key<b.key end
   return a.pos<b.pos
end
function F.door(cards,wave,units,held)
   local options,low={},math.huge
   local order=rewards(held)
   for i,x in ipairs(cards)do
      local rank=assert(order[x.reward],"Unknown door reward")
      local a,b=assert(M.hosts[x.body],"Unknown host"),assert(M.hosts[x.gear],"Unknown host")
      if not x.locked and x.reward~="fate"then
         local hp,atk=a.hp,a.atk
         if x.body~=x.gear then hp=hp+b.hp-100;atk=atk+b.atk-100 end
         low=math.min(low,atk)
         options[#options+1]={pos=i,hp=hp,atk=atk,reward=rank,key=x.body.."/"..x.gear}
      end
   end
   local best,ready=nil,late(wave,units)
   for _,x in ipairs(options)do
      if not best or better(x,best,low,ready)then best=x end
   end
   return assert(best,"No unlocked non-Fate door").pos,order==supplied,ready
end

-- When more than one quest has completed, prioritize the grade needed now.
-- Multiple summons and Omen alternatives count as opportunities, not guarantees.
local need={archers="advanced",blind="advanced",earthquake="legendary",aura="legendary",
            execute="rare",transfer="normal",relentless="normal",volley="normal",
            recruits="prism",first_recruit="prism",seraph="prism",foundation="prism",power="prism",support="prism"}
function F.stone(cards,task)
   local best,score,id
   for i,x in ipairs(cards)do
      local stone=assert(M.stones[x.id],"Unknown Stone")
      assert(type(x.ready)=="boolean","Missing eligibility")
      if x.ready then
         local r=stone.rates
         local n=stone.draws*r[assert(need[task],"Unknown objective")]
         local quality=stone.draws*(5*r.prism+3*r.legendary+2*r.rare+r.advanced)
         local value=n*1000000+quality*10+stone.rank
         if not best or value>score or value==score and x.id<id then best,score,id=i,value,x.id end
      end
   end
   return best
end

-- Preserve the supply of archers until the Seraph and Blind line is built.
-- Then remove the largest ordinary weight available, retaining the original
-- tie order. C.arm still excludes the target and symbols absent from the grid.
function F.stamp(order,units)
   local r=F.line(units)
   local ready=r.leader~=nil and r.capped>=5 and r.open==0
   local copy,positions={},{}
   for i,key in ipairs(order)do
      assert(M.weights[key] and not positions[key],"Unexpected Ban Stamp list")
      copy[i],positions[key]=key,i
   end
   assert(#copy==6,"Missing Ban Stamp candidate")
   if ready then
      table.sort(copy,function(a,b)
         local x,y=M.weights[a],M.weights[b]
         return x>y or x==y and positions[a]<positions[b]
      end)
   end
   return copy,ready
end
end
