-- A live roster index can change during battle. Remember the admitted actor
-- object independently and retain the old index-based journal for comparison.
do
local driver=Expedition.Driver
local battle=driver.battle
function driver:battle(s,opts,r)
   local b,enter=s.b,s.enter
   local actors={}
   r.creditActors={}
   local function observe(set)
      set(s,"enter",function(rect)
         local ok=enter(rect)
         if not ok then return ok end
         for _,u in ipairs(b.allies)do
            local unit=u.rosterIndex and b.rosterUnits[u.rosterIndex]
            if unit then actors[u]=s.identities[unit] end
         end
         local coin=b.onCoinEvent
         set(b,"onCoinEvent",function(event)
            local actor=event.source
            local slot=type(actor)=="table" and actor.rosterIndex
            local unit=slot and b.rosterUnits[slot]
            local log=r.creditActors
            log[#log+1]={actor=actors[actor],slot=slot,live=unit and s.identities[unit],
                         tick=self.tick+1,amount=event.amount}
            return coin(event)
         end)
         return ok
      end)
   end
   substituted(observe,function()battle(self,s,opts,r)end)
end
end
