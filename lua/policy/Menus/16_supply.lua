-- A late aggregate threshold can hide a missing mark on one archer.
-- Refine only the post-acquisition order and never unlock a field member
-- to manufacture a Bloodline donor. Earlier policies remain replayable.
do
   local F, P, V = Expedition.pilot, Expedition.policy, Expedition.vanguard
   local function remaining(t)
      for _, u in ipairs(t.archers) do
         if P.count(u, "earthquake") == 0 then return "earthquake" end
      end
      for _, u in ipairs(t.archers) do
         if P.count(u, "blind") < F.controlLevels.blind then return "blind" end
      end
      return F.recruitTask(t)
   end

   function F.supply(view, team)
      local choice = V.spin(view, team)
      if not team.late or choice.task ~= "support" or not team.seraph then return choice end
      local task = remaining(team)
      if not task then return choice end
      choice.target, choice.task = F.target(task)
      choice.donor = P.match(team, choice.target)
      return choice
   end
end
