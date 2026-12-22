-- A late aggregate threshold can hide a missing mark on one archer.
-- Refine only the post-acquisition order and never unlock a field member
-- to manufacture a Bloodline donor. Earlier policies remain replayable.
do
local F,P,V=Expedition.pilot,Expedition.policy,Expedition.vanguard
local function remaining(t)
   for _,u in ipairs(t.archers)do
      if P.count(u,"earthquake")==0 then return "W","earthquake"end
   end
   for _,u in ipairs(t.archers)do
      if P.count(u,"blind")<5 then return "A","blind"end
   end
   if P.count(t.seraph,"execute")<5 then return "D","execute"end
   if P.count(t.seraph,"transfer")<4 then return "M","transfer"end
   if P.count(t.seraph,"relentless")<5 then return "D","relentless"end
end

function F.supply(view,team)
   local choice=V.spin(view,team)
   if not team.late or choice.task~="support"or not team.seraph then return choice end
   local target,task=remaining(team)
   if not target then return choice end
   choice.target,choice.task=target,task
   choice.donor=P.match(team,target)
   return choice
end
end
