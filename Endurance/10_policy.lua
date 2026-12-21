-- Pure choices shared by the long simulator, practice and the input driver.
-- The original Vanguard and Pivot rules remain available for earlier studies.
do
local V,P,C,T=Expedition.vanguard,Expedition.policy,Expedition.choices,Expedition.transfer
local roster,shop,door=V.roster,V.shop,C.door
local function line(units)
   local n,dual,level=0,0,0
   for _,u in ipairs(units)do
      if u.follower then n=n+1
      elseif u.owner=="A09"then level=P.count(u,"overlord")
      elseif u.symbol=="A" and (u.grade=="advanced"or u.grade=="rare")
         and P.count(u,"blind")>0 and P.count(u,"earthquake")>0 then
         dual=dual+1
      end
   end
   return n,dual,level
end

-- A pair of Prism D may only unlock three followers. Once the control
-- line has begun, lift the capacity before awaiting a fourth Legendary W.
function V.roster(v)
   local t=roster(v)
   if t.late and t.task=="earthquake" and t.seraph then
      local _,dual,level=line(t.paid)
      if level>0 and level<3 and (dual>=2 or t.context.wave>=90)then
         local old=t.saved.W
         if old then
            assert(t.keep[old.id]=="seal")
            t.saved.W=nil;t.keep[old.id]=nil;t.free=t.free+T.cost(old)
         end
         t.target,t.task="D","recruits"
         local key=P.match(t,"D")
         for _,d in ipairs(t.paid)do
            if d.id==key and T.cost(d)<=t.free then
               t.saved.D=d;t.keep[d.id]="seal";t.free=t.free-T.cost(d)
            end
         end
      end
   end
   return t
end

local priority={["01"]=true,["32"]=true,["48"]=true,["51"]=true}
local maximum={["01"]=3,["02"]=3,["03"]=3,["06"]=3,["07"]=3,["11"]=2,["16"]=2,
               ["25"]=1,["31"]=3,["32"]=3,["33"]=3,["34"]=3,["35"]=3,["36"]=3,
               ["38"]=2,["44"]=1,["48"]=1,["51"]=2}
function V.shop(cfg,v,units,c)
   local n,dual,level=line(units)
   local safe=c.wave>100 and not c.pressure and n==4 and dual>=4 and level>=3
   local used,missing,maxed=0,0,true
   for id,rank in pairs(c.gear)do
      used=used+1
      if maximum[id]~=rank then maxed=false end
   end
   if used==8 and maxed then return {kind="leave"}end
   for id in pairs(priority)do if not c.gear[id]then missing=missing+1 end end
   local copy={cards={},step=v.step,essence=v.essence,free=v.free,price=v.price,
               hammer=v.hammer,order=v.order}
   local special
   for i,x in ipairs(v.cards)do
      local allow=c.gear[x.id] or priority[x.id] or 8-used>missing
      copy.cards[i]={id=x.id,available=x.available and not not allow,cost=x.cost}
      if x.available and allow and v.essence>=x.cost then
         if x.id=="48"and safe then return {kind="buy",id=x.id,pos=i}end
         if x.id=="44" and c.wave>30 and not c.pressure then special=i end
         if x.id=="32" and c.wave>30 then special=i end
      end
   end
   if special then return {kind="buy",id=v.cards[special].id,pos=special}end
   local a=shop(cfg,copy,units,c)
   if a.kind=="reroll" and used==7 and missing==1 and not c.gear["48"] and not safe and maxed then
      return {kind="leave"}
   end
   return a
end

-- Distinct hosts contribute additively. Work is HP divided by effective
-- attack. Model half of output as coming from bodies hired after the door.
local factors={ash={106,100},blood={95,112},deep={110,100},frost={120,100},
               royal={115,100},sand={92,100},shadow={100,100},venom={100,106}}
function C.door(cards,wave,units)
   if wave<150 then return door(cards)end
   local n,dual,level=line(units)
   if n<4 or dual<4 or level<3 then return door(cards)end
   local low,hp,atk=math.huge,{},{}
   for i,x in ipairs(cards)do
      if x.reward~="fate"then
         local a,b=assert(factors[x.body]),assert(factors[x.gear])
         hp[i],atk[i]=a[1],a[2]
         if x.body~=x.gear then hp[i]=hp[i]+b[1]-100;atk[i]=atk[i]+b[2]-100 end
         low=math.min(low,atk[i])
      end
   end
   local best
   for i=1,#cards do
      if hp[i] and (not best or hp[i]*(low+atk[best])<hp[best]*(low+atk[i]))then best=i end
   end
   return assert(best,"Missing eligible host pair")
end
end
