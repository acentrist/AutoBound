-- Exchange one finished support at a time once the first thousand waves
-- are clear. Reconstruct acquired roles from actual promotions, including
-- on resume or after losing followers. No slot is released for a future roll.
do
   local F, P, T, V, B =
      Expedition.pilot, Expedition.policy, Expedition.transfer, Expedition.vanguard, Expedition.book
   local function specialist(task)
      local goal = assert(F.objectives[task])
      local final = assert(B.forms[B.owners[goal.owner]])
      assert(goal.symbol == final.symbol and goal.grade == final.grade, "Unexpected specialist family")
      return { owner = goal.owner, task = task, symbol = final.symbol, grade = final.grade, branch = final.parent }
   end
   local eclipse = specialist("eclipse")
   local full = { eclipse, specialist("frankenstein") }
   local compact = { eclipse, specialist("demolitionist") }

   local function settled(t)
      local c = t.context
      if c.pressure or #t.followers ~= F.lineup.followers then return false end
      for _, u in ipairs(t.followers) do
         if u.leaves and u.leaves <= c.wave then return false end
      end
      for _, id in ipairs(Expedition.menus.offers.items) do
         if c.gear[id] ~= Expedition.menus.items[id].max then return false end
      end
      return true
   end
   -- A support task can also mean the next exchange is temporarily unsafe.
   -- Check the actual hands and the intended lineup again on each new field.
   local phantomMarks = { "earthquake", "lifesteal", "transfer", "volley" }
   function F.finishedTraining(t)
      if not t.prism or t.task ~= "support" or t.free ~= 0 or not settled(t) then return false end
      local lead, hero = t.seraph, t.hero
      if
         lead.owner ~= "A09"
         or lead.level < F.lineup.stopLeveling
         or not F.trained(lead, true)
         or lead.awakened ~= 3
         or hero.awakened ~= 3
      then
         return false
      end
      for _, key in ipairs(phantomMarks) do
         if P.count(hero, key) ~= F.maxImprint then return false end
      end
      local late = t.context.wave >= F.lineup.specialistWave
      if late then
         if not t.complete or not F.quakeLead(lead) or P.count(hero, "chain") ~= F.maxImprint then
            return false
         end
      elseif P.count(hero, "majesty") == 0 then
         return false
      end
      local line = t.controllers or t.archers
      if #line < F.lineup.minimumArchers + 1 or #t.paid ~= #line + 2 then return false end
      for _, u in ipairs(line) do
         if not F.trained(u) then return false end
         if not late and (u.owner ~= "A09" or P.count(u, "volley") ~= F.maxImprint) then return false end
      end
      return true
   end
   local function safe(t)
      local c = t.context
      -- A new Engineer can enter battle without either control mark.
      -- Keep the veteran through the approach to a terminal wave.
      local upcoming = V.context(c.wave + 1)
      if
         c.boss
         or c.judgement
         or upcoming.boss
         or upcoming.judgement
         or not settled(t)
      then
         return false
      end
      return true
   end
   local function fresh(t, s)
      -- The paid roster is ordered by stable identity. Avoid spending a
      -- second slot on an otherwise eligible duplicate.
      for _, u in ipairs(t.paid) do
         if
            u.symbol == s.symbol
            and u.grade == s.grade
            and u.rank == 1
            and u.level == 1
            and #u.imprints == 0
            and T.cost(u) == 1
            and not u.locked
         then
            return u
         end
      end
   end
   local function find(t, s)
      for _, u in ipairs(t.paid) do
         -- A planned transfer grants a mark and reaches the final class.
         -- A Stone can supply the same branch at rank two or three directly.
         if u.owner == s.owner and u.rank == 3 and #u.imprints > 0 and T.cost(u) == 1 then return u end
      end
   end
   function F.supportPlan(t, group)
      local minimumArchers, maxSupport = F.lineup.minimumArchers, F.lineup.supportSlots
      -- Only trade a one-slot Seraph. Keep the regular allocator for
      -- atypical slot budgets or a line that hasn't trained enough archers.
      local seats = t.free
      if
         t.context.wave < F.lineup.specialistWave
         or seats < minimumArchers + 1
         or seats > maxSupport
         or t.seraph.owner ~= "A09"
      then
         return
      end
      -- Keep five ranged supports at the end even when a carry costs two slots.
      local stages = seats == maxSupport and full or compact
      -- Preserve an in-progress lead hand even on a resumed, unsafe field.
      if stages == compact then t.prepareLead = F.quakeLead(t.seraph) end
      -- Reserve every trained Seraph before recognizing any new class.
      -- Only a confirmed exchange can free one of those seats.
      local veterans = {}
      for _, u in ipairs(group) do
         if #veterans >= seats then break end
         if u.owner == "A09" and T.cost(u) == 1 and F.trained(u) then veterans[#veterans + 1] = u end
      end
      local line, missing, archers = {}, nil, #veterans
      for _, s in ipairs(stages) do
         local u = #line + #veterans < seats and find(t, s)
         if u then
            line[#line + 1] = u
            if u.symbol == "A" then archers = archers + 1 end
         elseif not missing then
            missing = s
         end
      end
      local acquired = #line
      for _, u in ipairs(veterans) do
         line[#line + 1] = u
      end
      if acquired > 0 and #line < seats then
         for _, u in ipairs(group) do
            if #line >= seats then break end
            if T.cost(u) == 1 and (u.rank == 1 or u.owner == "A09" and not F.trained(u)) then
               line[#line + 1] = u
               archers = archers + 1
            end
         end
      end
      -- A missing archer or a failed promotion must not turn an existing
      -- Engineer into a donor. Refill the gap before considering another trade.
      if #line < seats or not missing or archers <= minimumArchers or not safe(t) then
         if acquired > 0 then return line end
         return
      end
      for _, u in ipairs(line) do
         if not F.trained(u) then return line end
      end
      if
         not F.trained(t.seraph, true) or P.count(t.hero, "earthquake") < F.controlLevels.earthquake
      then
         return line
      end
      -- Five seats leave only four Earthquakes during retraining. Finish
      -- the fifth ranged source on the lead before releasing either veteran.
      if stages == compact and not t.prepareLead then
         t.prepareLead = true
         return line
      end
      -- A fresh body can reach its final class from a single veteran. Keep
      -- the four best archers through promotion and all subsequent training.
      local last = line[seats]
      if last.owner ~= "A09" or last.locked then return line end
      local new = fresh(t, missing)
      if new then
         local projected = T.apply(new, last)
         if projected.level >= B.ranks[new.grade]["3"] then
            line[seats] = new
            t.exchange = { victim = last.id, receiver = new.id, branch = missing.branch }
         end
      else
         t.search = missing
      end
      return line
   end

   function F.promotion(u, cards, units, c, request)
      if request and request.id == u.id and u.rank == 1 then
         for i, x in ipairs(cards) do
            if not x.locked and B.classes[x.class] == request.branch then
               -- Run the usual branch validation and record the selected form.
               V.promotion(u, { x }, units, c)
               return i
            end
         end
      end
      local pick = V.promotion(u, cards, units, c)
      if u.rank ~= 2 or not F.isRecruiter(u, units) then return pick end
      return F.recruitTrait(cards, pick)
   end
end
