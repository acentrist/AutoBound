-- Can a Joker follow an Overlord recruit? Does the copied amount pass
-- through overtime again? The target never needs a second enemy.
do
local q=Scaling
local hands={
   absent={"J07","J05","J16"},
   far={"J04","J05","J16"},
   near={"J04","J05","J16"},
   first={"J04"},
}
function q.recruit(b,c,w)
   b.rosterUnits[3].imprints={copy(c.overlord),copy(c.execute)}
   local actors,e=q.start(b,w-1)
   e.hp=1
   for i=1,320 do
      late.station(b,actors[3],e)
      b:update(1/60)
      if b.mode~="battle"then break end
   end
   local u=b.rosterUnits[4]
   assert(#b.rosterUnits==4 and u and u.isShadowMinion,"No recruit before W"..w)
   u.randomOption=nil;u.randomOptions={}
   return late.stats(b).followers[1]
end

local function contact(c,partner,mode,clock,natural,w)
   w=w or 1000
   local b=q.roster({"J02","A09","W09"})
   local recruitInfo=q.recruit(b,c,w)
   local keys=hands[mode]
   b.rosterUnits[1].awakening=q.picks("J02",keys)
   local actors,e=q.start(b,w)
   local u=actors[1]
   q.active(u,"J02",keys)
   local x=assert(actors[partner=="follower"and 4 or partner=="warrior"and 3 or 2])
   assert((partner=="follower")==not not x.isShadowMinion)
   local r={mode=mode,wave=w,partner=partner,partnerKind=x.kind or x.sym,choices=keys,
            level=A.level(u,"J04")or 0,recruit=recruitInfo,time=clock,natural=natural,
            startBoss=late.enemies(e),shots={},distance=mode=="far"and 80 or 25}
   for _,z in ipairs(b.allies)do FX.protect(z,1e21)end
   b._waveTimeAcc=clock
   -- Late contacts use a round paid ATK close to the observed W1400
   -- admission. The follower always keeps the attack the game assigned.
   r.partnerAttack=partner=="follower"and x.dmg or w>1000 and 70000 or 1000
   if not natural then
      -- Allow enough room for two full multipliers without losing
      -- comparability of the smaller partner hits to HP rounding.
      local cap=clock==0 and 1e8 or clock==180 and 1e13 or 1e22
      FX.protect(e,partner=="follower"and cap*1e7 or cap)
   end
   local seen={}
   local function shots(tick)
      for _,p in ipairs(b.projectiles)do
         if not seen[p]then
            seen[p]=true
            local who=p.owner==u and "owner"or p.owner==x and "partner"or"other"
            local shot={tick=tick,n=p.dmg or p.atk,actor=who,primary=p.target==e}
            for k,v in pairs(p)do
               if v==true and type(k)=="string"then shot[k]=true end
            end
            r.shots[#r.shots+1]=shot
         end
      end
   end
   return q.trace(b,e,u,x,r,270,function()
      for _,z in ipairs(b.allies)do z.x=66;z.y=240 end
      x.x=435;u.x=x.x-r.distance
      if partner~="follower"then x.dmg=r.partnerAttack end
      u.dmg=211
      e.x=454;e.y=240;e.stunT=3;e.blindT=3
   end,shots)
end

function q.cards(emit,c)
   for _,partner in ipairs({"archer","warrior","follower"})do
      for _,mode in ipairs({"absent","far","first","near"})do
         for _,t in ipairs({0,180,416})do
            emit("card/"..partner.."/"..mode.."/"..t,contact,c,partner,mode,t,false)
         end
      end
      for _,mode in ipairs({"absent","near"})do
         emit("card/"..partner.."/"..mode.."/natural",contact,c,partner,mode,416,true)
         if partner~="warrior"then
            for _,w in ipairs({1400,1600})do
               emit("card/"..partner.."/"..mode.."/"..w,contact,c,partner,mode,416,true,w)
            end
         end
      end
   end
end
end
