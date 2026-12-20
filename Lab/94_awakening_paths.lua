-- Offer windows and selection graph. The only randomness here is an explicit
-- bounded draw argument accepted by the normal awakening function.
do
local function dealt(unit,picks)
 local u=copy(unit)
 local limits={}
 local function draw(n)
   limits[#limits+1]=n
   return math.min(n,picks[#limits] or 1)
 end
 local cards=assert(A.offer(u,draw),"Unreachable offer")
 return u,copy(cards),limits
end
local function pastKey(list)
 local seen={}
 for _,id in ipairs(list)do seen[id]=true end
 return seen
end
local function expandOffers(unit,stage,old,visit,row)
 local latest={}
 local _,_,limits=dealt(unit,{})
 local function attempt(i,j)
   local u,cards,actual=dealt(unit,{i,1,j})
   assert(#cards==3 and #actual==5 and actual[4]==3 and actual[5]==2)
   local seen=pastKey(old)
   local all=copy(old)
   local prior,distinct=0,{}
   for _,id in ipairs(cards)do
     assert(not distinct[id] and not A.has(u,id))
     if seen[id]then prior=prior+1 else all[#all+1]=id end
     distinct[id]=true
   end
   if prior~=(stage==1 and 0 or 1)then row.mixed=row.mixed+1 end
   for _,id in ipairs(cards)do
     if not latest[id]then
       latest[id]=true
       local choice=copy(u)
       assert(A.choose(choice,id),"Offered choice refused")
       assert(A.stage(choice)==stage)
       local order=choice.awakening.selected
       for _,selected in ipairs(order)do
         if A.level(choice,selected)~=stage then row.levelError=row.levelError+1 end
       end
       if stage==3 then
         if A.eligible(choice) then row.more=row.more+1 end
         row.triples=row.triples+1
       elseif stage==2 then row.pairs=row.pairs+1
       else row.singles=row.singles+1 end
       visit(id,choice,all)
     end
   end
 end
 for i=1,limits[1]do attempt(i,1)end
 if stage>1 then for i=2,limits[3]do attempt(1,i)end end
 local n=0
 for _ in pairs(latest)do n=n+1 end
 addCount(row.width[stage],tostring(n))
 addCount(row.limits[stage],table.concat(limits,"/"))
end
suites.awakening_orders=function()
 local result={}
 for _,owner in ipairs(sortedKeys(module("data.awakening").units))do
   local u=awakenedUnit(module("data.awakening").units[owner])
   u.absorbLV=300
   local row={pool=copy(A.pool(u)),singles=0,pairs=0,triples=0,more=0,mixed=0,levelError=0,
              width={{},{},{}},limits={{},{},{}},byFirst={}}
   result[owner]=row
   expandOffers(u,1,{},function(a,ua,prior)
     local paths={};row.byFirst[a]=paths
     expandOffers(ua,2,prior,function(b,ub,recent)
       local choices={}
       expandOffers(ub,3,recent,function(c)table.insert(choices,c)end,row)
       table.sort(choices)
       paths[b]=table.concat(choices," ")
     end,row)
   end,row)
 end
 return result
end

-- Exhaust all bounded draw tuples for each distinct pool size, at a fixed
-- legal hand before each stage. Retain the frequencies for each 3-card set.
local function offerSample(u,prior)
 local _,_,limits=dealt(u,{})
 local data={limits=limits,previous=copy(prior),n=0,hands={},ordered=0,pool=copy(A.pool(u))}
 local seen={}
 for a=1,limits[1]do
  for b=1,limits[2]do
   for c=1,limits[3]do
    for d=1,limits[4]do
     for e=1,limits[5]do
       local test={a,b,c,d,e}
       local dest,hand,actual=dealt(u,test)
       assert(table.concat(limits,"/")==table.concat(actual,"/"))
       data.n=data.n+1
       local key=table.concat(hand," ")
       if not seen[key]then seen[key]=true;data.ordered=data.ordered+1 end
       table.sort(hand)
       addCount(data.hands,table.concat(hand," "))
     end
    end
   end
  end
 end
 return data
end
suites.awakening_hands=function()
 local result={}
 for _,owner in ipairs(sortedKeys(module("data.awakening").units))do
   local u=awakenedUnit(module("data.awakening").units[owner])
   local size=tostring(#A.pool(u))
   if not result[size]then
     local row={owner=owner,stages={}}
     result[size]=row
     local prior={}
     for stage=1,3 do
       local r=offerSample(u,prior)
       row.stages[stage]=r
       local v,cards=dealt(u,{})
       r.offered=cards;r.chosen=cards[1]
       r.same=A.offer(v,function(n)return n end)
       local known=pastKey(prior)
       for _,id in ipairs(cards)do if not known[id]then prior[#prior+1]=id end end
       assert(A.choose(v,r.chosen))
       r.selected=copy(v.awakening.selected)
       u=v
     end
   end
 end
 return result
end
end
