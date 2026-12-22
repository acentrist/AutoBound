-- One study per process. Vanguard consults P.roster and P.absorb once a
-- trained Phantom is present. The Pivot overrides were loaded before it.
do
local configure=Expedition.configure
function Expedition.configure(driver,opts,cfg)
   assert(cfg.policy=="vanguardpivot" and Expedition.vanguard,"Mixed allocation policies")
   configure(driver,opts,{policy="vanguard"})
end
end
