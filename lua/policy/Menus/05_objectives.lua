-- Shared by the live roster planner and the offer-only Lua tools.
-- The opening solver can still reserve a different symbol for Bloodline.
do
   local F = {}
   Expedition.pilot = F
   F.objectives = {
      foundation = { symbol = "W", grade = "prism" },
      archers = { symbol = "A", grade = "advanced" },
      seraph = { symbol = "A", grade = "prism" },
      first_recruit = { symbol = "D", grade = "prism" },
      recruits = { symbol = "D", grade = "prism" },
      power = { symbol = "D", grade = "prism" },
      -- A shared W roll supplies Majesty from Prism and Earthquake from
      -- Legendary. The Stone preference for this step is Legendary.
      aura = { symbol = "W", grade = "legendary" },
      earthquake = { symbol = "W", grade = "legendary" },
      blind = { symbol = "A", grade = "advanced" },
      execute = { symbol = "D", grade = "rare" },
      transfer = { symbol = "M", grade = "normal" },
      relentless = { symbol = "D", grade = "normal" },
      volley = { symbol = "A", grade = "normal" },
      support = { symbol = "A", grade = "prism" },
      eclipse = { symbol = "A", grade = "prism", owner = "A10" },
      frankenstein = { symbol = "D", grade = "advanced", owner = "D04" },
      demolitionist = { symbol = "A", grade = "rare", owner = "A06" },
      -- Only these final marks outrank a new Prism in an Omen hand.
      soul_split = { symbol = "S", grade = "legendary", preferOmen = true },
      lead_quake = { symbol = "W", grade = "legendary", preferOmen = true },
      bash = { symbol = "W", grade = "advanced", preferOmen = true },
   }
   function F.target(task)
      return assert(F.objectives[task], "Unknown objective").symbol, task
   end

   -- Two paid slots are reserved for Phantom and the recruiting Seraph.
   F.lineup = {
      supportSlots = 6,
      minimumArchers = 4,
      followers = 4,
      firstCapacity = 3,
      phantomReady = 95,
      recruiterReady = 95,
      stopLeveling = 10000,
      specialistWave = 1001,
      reserveBlind = 8,
   }
   -- Keep the stronger two-target spread on the recruiter. Rear archers
   -- use a third target for additional Blind and Bash opportunities.
   local cap = 5
   F.maxImprint = cap
   F.twoTargetTransfer = 4
   F.recruitLevels =
      { overlord = cap, majesty = cap, execute = cap, relentless = cap, transfer = F.twoTargetTransfer }
   F.controlLevels = { blind = cap, earthquake = cap, relentless = cap, transfer = cap }

   function F.quakeLead(u)
      local count = Expedition.policy.count
      if not u or u.owner ~= "A09" or not u.imprints or count(u, "earthquake") == 0 then
         return false
      end
      for key, n in pairs(F.recruitLevels) do
         if key ~= "relentless" and count(u, key) < n then return false end
      end
      return true
   end

   -- Finish the recruiter's core marks in the same order when a late
   -- formation is reconstructed from an existing save.
   function F.recruitTask(t)
      local count = Expedition.policy.count
      local u, goal = t.seraph, F.recruitLevels
      if count(u, "execute") < goal.execute then return "execute" end
      if count(u, "transfer") < goal.transfer then return "transfer" end
      if not t.leadQuake and count(u, "relentless") < goal.relentless then return "relentless" end
   end
end
