-- One rule for the combined expedition, practice and offline replay.
-- Keep the selected donor, recipient and spin plan. Past W150, give
-- damage over time no priority when a full hand offers a choice.
do
local P=Expedition.policy
local route=P.absorb
function P.absorb(v,t,donor,deploy)
   local a=route(v,t,donor,deploy)
   if a and t.late and t.context.wave>150 then
      local order={}
      for _,key in ipairs(a.imprints)do
         if key~="poison" and key~="ruin" then order[#order+1]=key end
      end
      a.imprints=order
   end
   return a
end
end
