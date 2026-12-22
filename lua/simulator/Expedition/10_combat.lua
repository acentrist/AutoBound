-- Observe combat without retaining game object references in the wave stream.
do
local Driver=Expedition.Driver
local function role(x)
   return x and (x.isShadowMinion and "follower" or x.rosterIndex and "paid" or "other") or "unknown"
end
function Driver:track(run)
   local r,b,s=self.wave,self.s.b,self.s
   local log={damage={},taken={},kills={},followers={},foes={},miss=0,checks=0,casts=0}
   r.combat=log
   local known,seen={},{}
   local function note(x,initial)
      local id=Journey.identity(s,x)
      if known[id]then return end
      local recruit=Journey.describe(s,x)
      recruit.tick=self.tick;recruit.initial=initial
      known[id]=true
      log.followers[#log.followers+1]=recruit
   end
   for _,x in ipairs(b.rosterUnits)do if x.isShadowMinion then note(x,true)end end
   local function foe(e)
      if seen[e]then return seen[e]end
      local f={kind=e.kind,boss=e.isBoss,first=self.tick,hp=e.maxhp,dmg=e.dmg,exposed=0,alive=0}
      seen[e]=f;log.foes[#log.foes+1]=f
      return f
   end
   local function install(set)
      local hit=A.afterDamage
      set(A,"afterDamage",function(test,x,e,n,o,...)
         if test==b and e and e.side=="enemy" and n and n>0 then
            local key=role(x)
            local v=log.damage[key] or {raw=0,clipped=0,count=0}
            v.raw=v.raw+n;v.count=v.count+1
            v.clipped=v.clipped+math.max(0,n+math.min(0,e.hp or 0))
            log.damage[key]=v
         end
         return hit(test,x,e,n,o,...)
      end)
      local hurt=A.onHurt
      set(A,"onHurt",function(test,x,e,n,o,...)
         if test==b and x and x.side=="ally"then
            local key=role(x)
            local v=log.taken[key]or{count=0,first=self.tick,source=e and e.kind,total=0}
            v.count=v.count+1;v.total=v.total+(n or 0);log.taken[key]=v
         end
         return hurt(test,x,e,n,o,...)
      end)
      local cast=A.enemySkillBegin
      set(A,"enemySkillBegin",function(test,x,...)
         if test==b then log.casts=log.casts+1 end
         return cast(test,x,...)
      end)
      local blind=Z.status_effects.blindMiss
      set(Z.status_effects,"blindMiss",function(e,...)
         local ok=blind(e,...)
         if e and seen[e]then
            log.checks=log.checks+1
            if ok then log.miss=log.miss+1 end
         end
         return ok
      end)
   end
   self.monitor=function()
      local stop=(b.timeStopT or 0)>0
      for _,e in ipairs(b.enemies)do
         local f=foe(e)
         f.alive=f.alive+1
         if stop or (e.blindT or 0)>0 or (e.stunT or 0)>0 then
            f.lock=f.lock or self.tick
         elseif f.lock then
            f.gap=f.gap or self.tick;f.exposed=f.exposed+1
         end
         f.last=self.tick;f.remaining=e.hp
      end
      for _,x in ipairs(b.rosterUnits)do
         if x.isShadowMinion and not known[s.identities[x]]then note(x,false)end
      end
   end
   substituted(install,run)
   self.monitor=nil
   for _,x in pairs(r.fighters)do
      log.kills[tostring(x.id)]=x.result._battleKills or 0
   end
end
end
