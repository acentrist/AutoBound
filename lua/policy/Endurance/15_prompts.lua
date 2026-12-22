-- Closed choices use only the known catalog, current hand and observed field.
-- A tie between distinct cards never depends on how the UI arranged them.
do
local V,P,T,C,B=Expedition.vanguard,Expedition.policy,Expedition.transfer,Expedition.choices,Expedition.book
local ranks={}
for owner,ids in pairs(assert(Expedition.orders))do
   local index={}
   for i,k in ipairs(ids)do index[k]=i end
   ranks[owner]=index
end
function P.awaken(hand,u)
   local order=assert(ranks[u.owner],"Unknown awakening owner")
   local pos,top
   for i,k in ipairs(hand)do
      local n=assert(order[k],"Unknown awakening for "..u.owner..": "..tostring(k))
      if not top or n<top then pos,top=i,n end
   end
   return assert(pos,"Missing awakening choices")
end

local values={
   ["01"]=5,["02"]=7,["03"]=6,["04"]=3,["05"]=4,["06"]=6,["07"]=12,["08"]=6,
   ["09"]=6,["10"]=9,["11"]=3,["12"]=11,["13"]=9,["14"]=12,["15"]=10,["16"]=5,
   ["17"]=5,["18"]=9,["19"]=4,["20"]=6,["21"]=7,["22"]=10,["23"]=4,["24"]=5,
   ["25"]=4,["26"]=4,["27"]=6,["28"]=5,["29"]=-9,["30"]=5,["31"]=4,["32"]=-2,
}
local function value(k)
   if not k then return 0 end
   return assert(values[k],"Unreviewed trait "..k)
end
local function offered(list,score)
   local pos,best,code
   for i,o in ipairs(list)do
      if not o.locked then
         local points,key=score(o,i)
         if not best or points>best or points==best and key<code then
            pos,best,code=i,points,key
         end
      end
   end
   return assert(pos,"No legal option")
end

-- A class fork and a trait-only offer are different decisions. Preserve the
-- Phantom, Seraph and High Elf branches. Among the other branches the
-- existing field estimate compares protection, damage and future growth.
local choose=V.chooseClass
local protected={["A/prism/2.1"]=true,["W/prism/2.1"]=true,["A/advanced/2.1"]=true}
function V.chooseClass(u,c,options,field)
   if u.rank==1 and not options[1].class then return choose(u,c,options,field)end
   local f=T.form(u)
   local used=0
   for _,a in ipairs(field or {u})do used=used+T.cost(a)end
   local scarce=used>=7 or c.wave>=40
   if u.rank==1 then
      local live={}
      for i,o in ipairs(options)do
         if not o.locked then
            local form=assert(B.classes[o.class],"Unknown class option")
            assert(B.forms[form].parent==f.code,"Foreign branch")
            value(o.trait)
            live[#live+1]={key=form,pos=i,option=o}
         end
      end
      assert(#live>0,"No legal branch")
      table.sort(live,function(a,b)return a.key<b.key end)
      if #live==1 or protected[live[1].key]then return live[1].pos end
      if scarce then
         local function slots(o)return o.trait=="14"and 0 or o.trait=="32"and 2 or 1 end
         local x,y=slots(live[1].option),slots(live[2].option)
         if x~=y then return live[x<y and 1 or 2].pos end
      end
      local pos=choose(u,c,{live[1].option,live[2].option},field)
      return live[pos].pos
   end
   local final=assert(B.forms[f.children[1]])
   local control=u.symbol=="A" and (u.grade=="advanced"or u.grade=="rare")
   local melee=final.reach<100
   local summon=final.owner=="A09"
   return offered(options,function(o)
      local k=o.trait
      local n=value(k)
      if k=="14"then n=scarce and 30 or 15
      elseif k=="32"then
         -- Concentration still wins the game's slot rule if both occur.
         n=T.cost(u)==0 and 18 or scarce and -30 or melee and 13 or -6
      elseif k=="28"then n=control and 19 or summon and 12 or 4
      elseif k=="22"then n=summon and 0 or control and 14 or 11
      elseif k=="29"then n=melee and -30 or 5
      elseif k=="25" and summon then n=15
      elseif k=="07" and c.pressure then n=16
      elseif k=="20" and c.judgement or k=="21" and c.boss then n=13
      elseif k=="26"then
         for id=31,36 do n=n+2*(c.gear[tostring(id)]or 0)end
      end
      return n,k or ""
   end)
end

local lead={D=65,H=54,W=57,S=38,M=20,A=13}
local backup={D=44,H=31,W=47,S=28,M=48,A=48}
function V.hire(cards,units,c)
   local front,ranged=false,false
   for _,u in ipairs(units)do
      if not u.follower then
         if V.actor(V.branch(u,c.classes),c).ranged then ranged=true else front=true end
      end
   end
   return offered(cards,function(o)
      local points=assert((front and backup or lead)[o.sym],"Unknown hire")
      if front and ranged and (o.sym=="M"or o.sym=="A")then points=points-12 end
      return points+value(o.trait),o.sym..(o.trait or "")
   end)
end

-- Stone 04 reveals symbol and grade. Do not use invisible spawn data.
local symbols={
   prism={W=6,A=5,D=4,M=3,S=2,H=1},
   legendary={W=6,A=5,M=4,H=3,S=2,D=1},
   rare={A=6,W=5,D=4,H=3,S=2,M=1},
   advanced={A=6,W=5,D=4,H=3,S=2,M=1},
   normal={W=6,D=5,H=4,A=3,S=2,M=1},
   special={Joker=1}
}
local grades={normal=1,special=2,advanced=3,rare=4,legendary=5,prism=6}
function C.omen(cards)
   return offered(cards,function(o)
      local priority=assert(symbols[o.grade],"Unknown Stone grade")
      return 10*grades[o.grade]+assert(priority[o.sym],"Unknown Stone symbol"),o.sym
   end)
end

-- Canonicalize only the shop order. Restore the actual button position.
local buy=V.shop
function V.shop(cfg,v,units,c)
   local order={}
   for i,x in ipairs(v.cards)do order[i]={pos=i,card=x}end
   table.sort(order,function(a,b)
      return a.card.id<b.card.id or a.card.id==b.card.id and a.pos<b.pos
   end)
   local copy=T.copy(v)
   copy.cards={}
   for i,x in ipairs(order)do copy.cards[i]=x.card end
   local a=buy(cfg,copy,units,c)
   if a.pos then a.pos=order[a.pos].pos end
   return a
end
end
