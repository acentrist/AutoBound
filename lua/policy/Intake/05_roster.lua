-- Reconcile the player's current roles before planning any transfers.
do
local F,V,P,T=Expedition.pilot,Expedition.vanguard,Expedition.policy,Expedition.transfer
-- The opening allocator reserves the highest-level Prism W, while the
-- combat ranking also considers traits, equipment and the current wave.
-- Keep the trained warrior. At equal level use the combat winner (then ID).
local function opening(t)
   local hero=t.hero
   if not hero or hero.symbol~="W"or hero.grade~="prism"or t.protected[hero.id]then return t end
   for _,u in ipairs(t.paid)do
      if u.symbol=="W"and u.grade=="prism"and t.protected[u.id]then
         if u.level>hero.level then
            t.hero=u
            t.keep[hero.id]=nil
         else
            t.protected[u.id],t.keep[u.id]=nil,nil
         end
         break
      end
   end
   t.protected[t.hero.id]=true
   return t
end

-- Pivot and Endurance can redirect W to D after the older allocator
-- has given its last slot to a sixth archer.
local function spare(t,room)
   local best
   for _,d in ipairs(t.paid)do
      if not t.keep[d.id]and d.symbol=="D"and d.level==1 and d.rank==1 and #d.imprints==0
         and (d.grade=="normal"or d.grade=="advanced")and T.cost(d)<=room then
         if not best or T.cost(d)<T.cost(best)
            or T.cost(d)==T.cost(best)and best.grade=="advanced"and d.grade=="normal"then best=d end
      end
   end
   return best
end
function F.roster(v)
   local t=V.roster(v)
   if not t.late then return opening(t)end
   if not v.seal or not t.ready or not t.seraph or t.context.pressure
      or t.target~="D"or t.saved.D or (t.task~="first_recruit"and t.task~="recruits")then return t end
   local d=spare(t,t.free)
   if not d and #t.archers>=6 then
      -- Use only the last archer in the planner's value order. Keep every
      -- Earthquake carrier and the original five-archer Blind threshold.
      local last=t.archers[#t.archers]
      if T.cost(last)==0 or P.count(last,"earthquake")>0 then return t end
      local blind=0
      for i=1,#t.archers-1 do blind=blind+P.count(t.archers[i],"blind")end
      if blind<8 then return t end
      d=spare(t,t.free+T.cost(last))
      if d then
         assert(t.keep[last.id]=="support")
         table.remove(t.archers)
         t.keep[last.id]=nil
         t.free=t.free+T.cost(last)
      end
   end
   if d then
      t.saved.D=d;t.keep[d.id]="seal"
      t.free=t.free-T.cost(d)
      assert(t.free>=0)
   end
   return t
end
end
