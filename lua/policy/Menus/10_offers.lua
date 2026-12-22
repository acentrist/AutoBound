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

function F.shop(v,units,c)
   local n=0
   for id,rank in pairs(c.gear)do
      n=n+1
      assert(integer(rank)and rank>=1 and rank<=assert(M.items[id],"Unknown item").max,"Unexpected gear level")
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
local function late(wave,units)
   if wave<150 then return false end
   local n,dual,leader=0,0,0
   for _,u in ipairs(units)do
      if u.follower then n=n+1
      elseif u.owner=="A09"then leader=P.count(u,"overlord")
      elseif u.symbol=="A"and (u.grade=="advanced"or u.grade=="rare")
         and P.count(u,"blind")>0 and P.count(u,"earthquake")>0 then dual=dual+1 end
   end
   return n>=4 and dual>=4 and leader>=3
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
            execute="rare",transfer="normal",relentless="normal",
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
   local seraph,capped,open=false,0,0
   for _,u in ipairs(units)do
      if u.owner=="A09"then seraph=true
      elseif u.symbol=="A"and (u.grade=="advanced"or u.grade=="rare")then
         if P.count(u,"blind")==5 then capped=capped+1
         else open=open+1 end
      end
   end
   local ready=seraph and capped>=5 and open==0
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
