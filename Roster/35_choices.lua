-- Opening choices receive today's roster and already revealed offers only.
do
local V,T,C=Expedition.vanguard,Expedition.transfer,Expedition.choices
local function best(cards,value)
   local choice,score
   for i,o in ipairs(cards)do
      local n=value(o)
      if n and (not choice or n>score)then choice,score=i,n end
   end
   return choice
end

function V.pressure(r)
   if not r.event.victory then return true end
   for _,change in ipairs(r.hpChanges)do if change.before>change.after then return true end end
   local n,lost=0,0
   for _,x in ipairs(r.fighters)do
      if not x.follower then
         n=n+1
         if not x.result.alive then lost=lost+1 end
      end
   end
   return n>0 and 2*lost>=n
end

function V.branch(u,classes)
   if u.rank==2 then u.form=assert(classes[u.id],"Missing selected branch")end
   return u
end

function V.promotion(u,choices,units,c)
   local field={}
   for _,a in ipairs(units)do
      if not a.follower then field[#field+1]=V.branch(a,c.classes)end
   end
   table.sort(field,function(a,b)return a.id<b.id end)
   local i=V.chooseClass(V.branch(u,c.classes),c,choices,field)
   if u.rank==1 then c.classes[u.id]=assert(Expedition.book.classes[choices[i].class])end
   return i
end

local function coverage(units,c)
   local team={front=0,ranged=0,paid=0,manual=0}
   for _,a in ipairs(units)do
      if not a.follower then
         local p=V.actor(V.branch(a,c.classes),c)
         local role=p.ranged and "ranged" or "front"
         team[role]=team[role]+1;team.paid=team.paid+1
         team[a.symbol]=(team[a.symbol]or 0)+1
         if T.trait(a,"26")>0 then team.manual=team.manual+1 end
      end
   end
   return team
end
function V.hire(offers,units,c)
   local team=coverage(units,c)
   return assert(best(offers,function(o)
      local trait=o.trait
      local sym=o.sym
      local first=({D=65,H=54,W=50,S=38,M=20,A=13})[sym]or 0
      local second=({D=44,H=31,W=40,S=28,M=36,A=36})[sym]or 0
      local score=team.front==0 and first or second
      if team.front>0 and team.ranged==0 and (sym=="M"or sym=="A")then score=score+12 end
      if sym=="W"then score=score+7 end
      return score+(({["02"]=7,["08"]=6,["07"]=7,["10"]=8,["12"]=11,["13"]=9,
          ["14"]=12,["15"]=10,["18"]=9,["21"]=4,["29"]=-9,["32"]=6})[trait]or 0)
   end))
end

function V.shop(cfg,v,units,c)
   local team=coverage(units,c)
   local seek=cfg.seek and not v.hammer and v.order<=6
   local reserve=math.max(cfg.keep or 0,seek and 3 or 0)
   local weight={["51"]=120,["02"]=83,["03"]=81,["01"]=68}
   if team.front>0 then weight["06"]=78 end
   if team.ranged>0 then weight["07"]=70 end
   if team.paid>0 and team.paid<=3 and c.pressure then weight["16"]=64 end
   if team.A then weight["38"]=team.A>=2 and 76 or 59 end
   if team.front>0 and v.hammer then weight["25"]=75 end
   if v.hammer and team.paid>=4 then weight["11"]=73 end
   for i,sym in ipairs({"W","A","S","M","H","D"})do
      local n=team[sym]or 0
      if n>=2 or team.manual>0 then weight[tostring(30+i)]=55+math.min(14,3*n)end
   end
   local i=best(v.cards,function(card)
      local k=card.id
      local hold=(k=="51"or c.pressure and (k=="02"or k=="06"))and 0 or reserve
      if card.available and weight[k]and v.essence>=hold+card.cost then
         return weight[k]-math.min(2,c.gear[k]or 0)*4
      end
   end)
   if i then return {kind="buy",pos=i,id=v.cards[i].id}end
   if v.step<=2 and (v.free or not seek and v.price<=2 and v.essence>=6)then return {kind="reroll"}end
   return {kind="leave"}
end

function V.arm(v,plan,hammer,pending)
   local action=C.arm(v,plan)
   if action.double and not hammer and pending~=plan.target then action.double=false end
   return action
end
function V.redeem(t,plan)
   return plan.donor or (t.late and Expedition.policy.match(t,plan.target)or nil)
end
end
