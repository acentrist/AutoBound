-- Allocate paid seats after the transition from Phantom to a Prism back line.
do
   local F, P, T = Expedition.pilot, Expedition.policy, Expedition.transfer
   local level = P.count
   local function ready(u)
      return level(u, "blind") > 0 and level(u, "earthquake") > 0
   end
   local function earlier(a, b)
      if a.level ~= b.level then return a.level > b.level end
      if T.cost(a) ~= T.cost(b) then return T.cost(a) < T.cost(b) end
      return a.id < b.id
   end
   F.earlier = earlier
   local function preferLeader(a, b)
      local x, y = level(a, "overlord"), level(b, "overlord")
      if x ~= y then return x > y end
      return earlier(a, b)
   end
   -- Rank three and all three awakenings can arrive before the first
   -- Overlord. Use the intake order for the candidates already on this branch.
   local book = Expedition.book
   local seraphBranch = book.forms[book.owners.A09].parent
   local function seraph(u)
      return u.owner == "A09" or u.rank == 2 and u.form == seraphBranch
   end
   function F.isRecruiter(u, units)
      if not seraph(u) then return false end
      if not units then return level(u, "overlord") > 0 end
      for _, other in ipairs(units) do
         if other.id ~= u.id and seraph(other) and preferLeader(other, u) then return false end
      end
      return true
   end
   -- Six support slots leave the Phantom and the lead Seraph on an eight-slot
   -- field. Keep four trained controllers during the transition from older saves.
   local maxSupport, minimumControl = F.lineup.supportSlots, F.lineup.minimumArchers
   local function preferSupport(a, b)
      if ready(a) ~= ready(b) then return ready(a) end
      local x = level(a, "blind") + level(a, "earthquake")
      local y = level(b, "blind") + level(b, "earthquake")
      if x ~= y then return x > y end
      if T.cost(a) ~= T.cost(b) then return T.cost(a) < T.cost(b) end
      return earlier(a, b)
   end
   local function keep(t, u, role)
      if T.cost(u) > t.free then return false end
      t.keep[u.id] = role
      t.free = t.free - T.cost(u)
      return true
   end
   function F.roster(v)
      local t = F.baseRoster(v)
      if not t.late or not t.ready or t.hero.owner ~= "W09" or not t.seraph then return t end
      local group = {}
      for _, u in ipairs(t.paid) do
         if u.symbol == "A" and u.grade == "prism" then group[#group + 1] = u end
      end
      if #group < 2 then return t end
      -- A marked or leveled archer disables the spawn tie-break.
      local best = 1
      for i, u in ipairs(group) do
         if u.id == t.firstArcher then
            best = i
            break
         end
         if preferLeader(u, group[best]) then best = i end
      end
      local leader = table.remove(group, best)
      if T.cost(leader) + T.cost(t.hero) > v.limit then return t end
      local previous = t.archers
      t.prism = true
      t.seraph = leader
      t.saved, t.keep, t.free, t.archers = {}, {}, v.limit, {}
      keep(t, t.hero, "carry")
      keep(t, leader, "seraph")
      table.sort(group, preferSupport)
      t.controllers = F.supportPlan(t, group)
      if t.controllers then
         for _, u in ipairs(t.controllers) do
            assert(keep(t, u, "support"))
            if u.symbol == "A" then t.archers[#t.archers + 1] = u end
         end
         t.target, t.task = F.target(F.trainingTask(t))
         return t
      end
      -- Never trade a developed line for six level-one bodies on resume.
      -- A trained controller remains until its replacement has a partner.
      local mature = 0
      for _, u in ipairs(previous) do
         if ready(u) then mature = mature + 1 end
      end
      local trained = 0
      for _, u in ipairs(group) do
         if ready(u) then trained = trained + 1 end
      end
      local stay = math.min(mature, math.max(0, minimumControl - trained))
      local function add(u)
         if #t.archers < maxSupport and not t.keep[u.id] and keep(t, u, "support") then
            t.archers[#t.archers + 1] = u
            return true
         end
      end
      for _, u in ipairs(previous) do
         if stay > 0 and ready(u) and add(u) then stay = stay - 1 end
      end
      for _, u in ipairs(group) do
         if #t.archers >= maxSupport - 1 and not ready(u) then break end
         add(u)
      end
      t.target, t.task = F.target(F.trainingTask(t))
      if t.task == "support" then
         for _, u in ipairs(group) do
            add(u)
         end
         t.target, t.task = F.target(F.trainingTask(t))
      end
      if v.seal and t.task ~= "support" then
         local donor = F.spareDonor(t, t.target, t.free)
         if donor then
            keep(t, donor, "seal")
            t.saved[t.target] = donor
         end
      end
      -- During a conversion from an older lineup the remaining slot can
      -- train a second Prism without giving up a reserved Bloodline donor.
      if mature > 0 and t.free > 0 then
         for _, u in ipairs(group) do
            add(u)
         end
      end
      for _, u in ipairs(previous) do
         if ready(u) or u.rank > 1 then add(u) end
      end
      return t
   end
end
