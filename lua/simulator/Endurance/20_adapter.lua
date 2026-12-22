-- The longer horizon is confined to the fixed-step Endurance assembly.
do
Expedition.horizon=9999
local configure=Expedition.configure
function Expedition.configure(driver,opts,cfg)
   assert(cfg.policy=="endurance","Mixed study")
   configure(driver,opts,{policy="vanguardpivot"})
   local start=driver.onOpen
   function driver:onOpen(s,r)
      start(self,s,r)
      s.awakenChoice=function(unit,hand)
         return Expedition.policy.awaken(hand,Journey.describe(s,unit))
      end
      function s.decisions.door(cards)
         return Expedition.choices.door(cards,r.wave,Journey.roster(s))
      end
   end
   -- A stop at the boundary must not write the closed wave a second time.
   local pump=driver.pump
   function driver:pump()
      if self.wave and self.wave.wave==self.written then self.wave=nil end
      pump(self)
   end
end
end
