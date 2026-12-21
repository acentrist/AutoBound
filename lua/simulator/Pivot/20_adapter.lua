do
local configure=Expedition.configure
function Expedition.configure(driver,opts,cfg)
   assert(cfg.policy=="pivot","Mixed Pivot experiment")
   configure(driver,opts,{policy="hammer"})
end
end
