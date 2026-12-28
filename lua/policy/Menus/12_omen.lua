-- Pick the best revealed Omen candidate for the current lineup. Do not
-- assume that a card will roll a particular trait or be a successful donor.
do
   local F, C, P = Expedition.pilot, Expedition.choices, Expedition.policy
   local primary, lineup = F.recruitLevels, F.lineup
   -- Both traits are spawn-only. A candidate never justifies waiting for a
   -- second draw, or replacing a Seraph after training has begun.
   local growth = { ["23"] = 2, ["24"] = 1 } -- Calculated Luck, Combat Experience
   function F.archerGrowth(trait)
      return growth[trait] or 0
   end
   local function state(units)
      local s = { archers = 0, blind = 0, earthquake = 0, stored = 0, prisms = 0 }
      -- A support can outlevel the recruiter. Use the same Overlord owner
      -- as the shop and doors. An unpromoted first Prism still counts.
      local leader = F.line(units).leader
      for _, u in ipairs(units) do
         if not u.follower and u.grade == "prism" then
            if u.symbol == "A" then
               s.prisms = s.prisms + 1
               if not s.a or u.level > s.a.level then s.a = u end
            elseif u.symbol == "W" and (not s.w or u.level > s.w.level) then
               s.w = u
            elseif u.symbol == "D" then
               s.stored = s.stored + 1
            end
         end
      end
      s.a = leader or s.a
      s.ready = s.w and s.w.owner == "W09" and s.w.level >= lineup.phantomReady
      local prism = s.ready and s.prisms >= 2
      for _, u in ipairs(units) do
         if
            not u.follower
            and u ~= s.a
            and u.symbol == "A"
            and (
               prism and u.grade == "prism" or not prism and (u.grade == "advanced" or u.grade == "rare")
            )
         then
            s.archers = s.archers + 1
            if P.count(u, "blind") < F.controlLevels.blind then s.blind = s.blind + 1 end
            if P.count(u, "earthquake") < (prism and F.controlLevels.earthquake or 1) then
               s.earthquake = s.earthquake + 1
            end
         end
      end
      s.capacity = P.count(s.a, "overlord") + s.stored
      return s
   end
   -- Order decisions by reason. A tie uses the family and trait rules below.
   local priority = {}
   for rank, reason in ipairs({
      "signature",
      "first W",
      "first A",
      "follower capacity",
      "majesty",
      "overlord",
      "support",
      "prism",
      "earthquake",
      "legendary",
      "blind",
      "archer",
      "execute",
      "transfer",
      "relentless",
      "grade",
   }) do
      priority[reason] = rank
   end
   local function need(s, x, task)
      local sym, grade = x.sym, x.grade
      -- The final lineup has no open seat for another Prism. Prefer the
      -- missing signature only when the roster planner requested it.
      local goal = F.objectives[task]
      if goal and goal.preferOmen and sym == goal.symbol and grade == goal.grade then
         return "signature", task
      end
      if grade == "prism" then
         if sym == "W" and not s.w then return "first W" end
         if sym == "A" and not s.a then return "first A" end
         if sym == "D" and s.capacity < lineup.firstCapacity then return "follower capacity" end
         if sym == "W" and s.a and P.count(s.a, "majesty") < primary.majesty then return "majesty" end
         if sym == "D" and s.capacity < primary.overlord then return "overlord" end
         if s.ready and sym == "A" and s.prisms < lineup.supportSlots + 1 then return "support" end
         return "prism"
      end
      if grade == "legendary" then
         if sym == "W" and s.earthquake > 0 then return "earthquake" end
         return "legendary"
      end
      if s.ready and sym == "A" then
         if grade == "advanced" and s.blind > 0 then return "blind" end
         if
            s.prisms < 2
            and (grade == "advanced" or grade == "rare")
            and s.archers < lineup.supportSlots - 1
         then
            return "archer"
         end
      end
      if s.ready and s.a then
         if sym == "D" and grade == "rare" and P.count(s.a, "execute") < primary.execute then
            return "execute"
         end
         if sym == "M" and grade == "normal" and P.count(s.a, "transfer") < primary.transfer then
            return "transfer"
         end
         if
            sym == "D"
            and grade == "normal"
            and P.count(s.a, "relentless") < primary.relentless
            and (task == "relentless" or not F.quakeLead(s.a))
         then
            return "relentless"
         end
      end
      return "grade"
   end
   local traitPriority = { ["14"] = 1, ["12"] = 2, ["13"] = 3, ["18"] = 4, ["32"] = 6 }
   local function better(x, y)
      if x.sym ~= y.sym or x.grade ~= y.grade then return C.omen({ x, y }) == 1 end
      if x.sym == "A" and x.grade == "prism" then
         local a, b = F.archerGrowth(x.trait), F.archerGrowth(y.trait)
         if a ~= b then return a > b end
      end
      -- On identical families, prefer free capacity, then extra transfer levels
      -- and resources. Use an ordinary card before one that occupies two slots.
      local a, b = traitPriority[x.trait] or 5, traitPriority[y.trait] or 5
      if a ~= b then return a < b end
      return (x.trait or "") < (y.trait or "")
   end
   function F.omen(cards, units, task)
      local s = state(units)
      local pos, top, why
      for i, x in ipairs(cards) do
         if not x.locked then
            assert(Expedition.book.families[x.sym .. "/" .. x.grade], "Unknown Omen family")
            if x.trait then
               local n = tonumber(x.trait)
               assert(n and n >= 1 and n <= 32 and ("%02d"):format(n) == x.trait, "Unknown Omen trait")
            end
            local reason, detail = need(s, x, task)
            local rank = assert(priority[reason], "Unknown Omen priority")
            if not pos or rank < top or rank == top and better(x, cards[pos]) then
               pos, top, why = i, rank, detail or reason
            end
         end
      end
      return assert(pos, "No legal Omen card"), why
   end
end
