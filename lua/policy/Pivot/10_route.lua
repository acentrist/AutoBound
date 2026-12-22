-- This overlay runs only in the Pivot policy. Keep the original Hammer
-- comparison available, including its unmodified donation priorities.
do
local P=Expedition.policy
local originalRoster,originalIntake=P.roster,P.absorb
local control={"earthquake","blind","bash","relentless","volley","transfer"}
local carry={"majesty","lifesteal","earthquake","relentless","volley","poison","transfer","bash","brace","block"}
local function actor(t,id)
   for _,u in ipairs(t.paid)do if u.id==id then return u end end
end
local function slots(u)
   local cost=1
   for _,trait in ipairs(u.traits)do
      if trait.id=="14"then return 0 end
      if trait.id=="32"then cost=2 end
   end
   return cost
end
local function inNeed(t,donor)
   local best,top
   for _,u in ipairs(t.archers)do
      if u~=donor and P.count(u,"earthquake")==0 then
         local score=math.min(u.level,25)*10+P.count(u,"blind")
         if not best or score>top or score==top and u.id<best.id then
            best,top=u,score
         end
      end
   end
   return best
end
function P.roster(v)
   local t=originalRoster(v)
   -- Do not put the very first recruit behind four scarce Legendary W.
   -- At this point the base policy has already required five archers and
   -- eight levels of Blind. One Overlord unlocks the return to control.
   if t.task=="earthquake" and t.seraph and P.count(t.seraph,"overlord")==0 then
      local w=t.saved.W
      if w then
         assert(t.keep[w.id]=="seal")
         t.keep[w.id]=nil;t.saved.W=nil;t.free=t.free+slots(w)
      end
      t.target,t.task="D","first_recruit"
      local d=actor(t,P.match(t,"D"))
      if d and slots(d)<=t.free then
         t.saved.D=d;t.keep[d.id]="seal";t.free=t.free-slots(d)
      end
   end
   return t
end
function P.absorb(v,t,donor,deploy)
   local a=originalIntake(v,t,donor,deploy)
   if not a or not t.ready or not t.bastion then return a end
   local d=assert(actor(t,a.victim))
   local hero,seraph=t.hero,t.seraph
   -- A missing mark on Phantom used to prevent all archer assignments once
   -- his levels had moved to Seraph. Let the actual controllers go first.
   if d.signature=="earthquake" then
      local archer=inNeed(t,d)
      if archer then
         a.receiver,a.imprints=archer.id,control
      elseif hero~=seraph and P.count(hero,"earthquake")==0 then
         a.receiver,a.imprints=hero.id,carry
      end
   elseif d.signature=="majesty" and seraph and hero~=seraph
      and P.count(seraph,"majesty")==5 and P.count(hero,"majesty")==0 then
      -- A backup source if the current owner falls. No stacking assumed.
      a.receiver,a.imprints=hero.id,carry
   end
   assert(a.receiver~=a.victim)
   return a
end
end
