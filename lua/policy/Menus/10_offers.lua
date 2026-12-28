-- Finite offers for the Nudge profile. Do not change the historical expedition policy.
do
   local M, V, T, C, P =
      assert(Expedition.menus),
      Expedition.vanguard,
      Expedition.transfer,
      Expedition.choices,
      Expedition.policy
   local Core = M.coreIds
   local manual = {}
   for _, id in ipairs(M.manual) do
      manual[id] = true
   end
   local F = Expedition.pilot

   local function integer(n)
      return type(n) == "number" and n >= 0 and n < math.huge and math.floor(n) == n
   end
   F.validAmount = integer
   local function known(id)
      local k = assert(M.cores[id], "Unknown core " .. tostring(id))
      assert(k ~= "other machine", "Blast offer on Nudge")
   end

   -- Apply only observed reductions, in the order established by spin_discounts.
   -- Gold Tooth can waive the ordinary charge without spending a free credit.
   function F.price(v)
      assert(
         integer(v.base) and integer(v.left) and integer(v.credits) and integer(v.last),
         "Invalid spin budget"
      )
      if v.credits > 0 or v.waived then return 0 end
      local cost = v.leaf and math.floor(v.base / 2) or v.base
      if v.rewind then cost = cost - 25 end
      if v.nudge then cost = cost - 50 end
      if v.left == 1 then cost = cost - v.last end
      return math.max(0, cost)
   end

   -- Compile the ordered controls for a single ordinary spin. Cooldowns and
   -- availability are observed by the adapter. A second click can disarm X2.
   function F.manual(v, plan, ready, pending)
      assert(
         integer(v.price)
            and integer(v.left)
            and integer(v.gold)
            and integer(v.n)
            and v.n > 0
            and type(v.credit) == "boolean"
            and (not v.credit or v.price == 0),
         "Invalid ordinary spin"
      )
      assert(
         M.weights[plan.target]
            and integer(plan.bet)
            and plan.bet > 0
            and type(v.grid) == "string"
            and #v.grid == 9
            and not v.grid:find("[^AWSDMHJ]"),
         "Invalid manual target"
      )
      for id, enabled in pairs(ready) do
         assert(manual[id] and type(enabled) == "boolean", "Unknown manual control")
      end
      local intent = V.arm(v, plan, ready[Core.HammerOfFate], pending)
      local targets = {
         [Core.OldCrown] = intent.crown and plan.target,
         [Core.BanStamp] = intent.ban and intent.ban[1],
         [Core.X2] = intent.double,
         [Core.HammerOfFate] = intent.hammer,
      }
      local result = {}
      for _, id in ipairs(M.manual) do
         if ready[id] and targets[id] then result[#result + 1] = { id = id, target = targets[id] } end
      end
      return result
   end

   -- A full inventory can still include the starting contract or a temporary passive.
   function F.coresReady(held)
      local seen, n = {}, 0
      for _, k in ipairs(held or {}) do
         known(k)
         assert(not seen[k], "Duplicate equipped core")
         seen[k] = true
         if M.cores[k] == "target" then n = n + 1 end
      end
      assert(not held or #held <= M.coreSlots, "Unexpected core capacity")
      return n == #M.offers.targets, seen
   end

   function F.core(v)
      assert(
         #v.held <= M.coreSlots
            and #v.cards == 3
            and integer(v.price)
            and integer(v.essence)
            and integer(v.spent)
            and integer(v.free)
            and integer(v.order)
            and v.order > 0
            and integer(v.attempt)
            and v.attempt > 0,
         "Incomplete core offer"
      )
      local copy = T.copy(v)
      local complete, seen = F.coresReady(v.held)
      copy.held = T.copy(v.held)
      -- Break ties between expendable cores by ID. Never reorder the visible hand.
      table.sort(copy.held)
      for _, k in ipairs(v.cards) do
         known(k)
         assert(not seen[k], "Duplicate or already equipped offer")
         seen[k] = true
      end
      if complete then return { kind = "skip" } end
      local a = C.core(M.offers, copy)
      if a.kind == "reroll" then assert(v.price > 0 or v.free > 0, "Missing free reroll") end
      return a
   end

   -- Several Seraphs can share the field. Count the recruiter once, and
   -- include every other trained archer when evaluating control coverage.
   function F.line(units)
      local r = { followers = 0, dual = 0, overlord = 0, capped = 0, open = 0 }
      for _, u in ipairs(units) do
         if u.follower then
            r.followers = r.followers + 1
         elseif u.owner == "A09" then
            local n = u.imprints and P.count(u, "overlord") or 0
            if
               not r.leader
               or n > r.overlord
               or n == r.overlord and (u.level or 0) > (r.leader.level or 0)
            then
               r.leader, r.overlord = u, n
            end
         end
      end
      for _, u in ipairs(units) do
         if
            u ~= r.leader
            and u.symbol == "A"
            and (u.grade == "advanced" or u.grade == "rare" or u.grade == "prism")
         then
            local blind = P.count(u, "blind")
            if blind > 0 and P.count(u, "earthquake") > 0 then r.dual = r.dual + 1 end
            if blind == F.controlLevels.blind then
               r.capped = r.capped + 1
            else
               r.open = r.open + 1
            end
         end
      end
      return r
   end
   local function late(wave, units)
      if wave < 150 then return false end
      local r, goal = F.line(units), F.lineup
      return r.followers >= goal.followers
         and r.dual >= goal.minimumArchers
         and r.overlord >= goal.firstCapacity
   end
   local reward = { core = 1, gold = 2, essence = 3, fate = 4 }
   local supplied = { gold = 1, essence = 2, core = 3, fate = 4 }
   local function better(a, b, low, ready)
      if ready then
         local x, y = a.hp * (low + b.atk), b.hp * (low + a.atk)
         if x ~= y then return x < y end
      end
      if a.reward ~= b.reward then return a.reward < b.reward end
      if a.key ~= b.key then return a.key < b.key end
      return a.pos < b.pos
   end
   function F.door(cards, wave, units, held)
      local options, low = {}, math.huge
      local order = F.coresReady(held) and supplied or reward
      for i, x in ipairs(cards) do
         local rank = assert(order[x.reward], "Unknown door reward")
         local a, b = assert(M.hosts[x.body], "Unknown host"), assert(M.hosts[x.gear], "Unknown host")
         if not x.locked and x.reward ~= "fate" then
            local hp, atk = a.hp, a.atk
            if x.body ~= x.gear then
               hp = hp + b.hp - 100
               atk = atk + b.atk - 100
            end
            low = math.min(low, atk)
            options[#options + 1] =
               { pos = i, hp = hp, atk = atk, reward = rank, key = x.body .. "/" .. x.gear }
         end
      end
      local best, ready = nil, late(wave, units)
      for _, x in ipairs(options) do
         if not best or better(x, best, low, ready) then best = x end
      end
      return assert(best, "No unlocked non-Fate door").pos, order == supplied, ready
   end

   -- When more than one quest has completed, prioritize the grade needed now.
   -- Multiple summons and Omen alternatives count as opportunities, not guarantees.
   local function betterStone(a, b)
      if a.expected ~= b.expected then return a.expected > b.expected end
      if a.quality ~= b.quality then return a.quality > b.quality end
      if a.rank ~= b.rank then return a.rank > b.rank end
      return a.id < b.id
   end
   function F.stone(cards, task)
      local grade = assert(F.objectives[task], "Unknown objective").grade
      local best
      for i, x in ipairs(cards) do
         local stone = assert(M.stones[x.id], "Unknown Stone")
         assert(type(x.ready) == "boolean", "Missing eligibility")
         if x.ready then
            local r = stone.rates
            local option = {
               pos = i,
               id = x.id,
               rank = stone.rank,
               expected = stone.draws * r[grade],
               quality = stone.draws * (5 * r.prism + 3 * r.legendary + 2 * r.rare + r.advanced),
            }
            if not best or betterStone(option, best) then best = option end
         end
      end
      return best and best.pos
   end

   -- Preserve the supply of archers until the Seraph and Blind line is built.
   -- Then remove the largest ordinary weight available, retaining the original
   -- tie order. C.arm still excludes the target and symbols absent from the grid.
   function F.stamp(order, units)
      local r = F.line(units)
      local ready = r.leader ~= nil and r.capped >= 5 and r.open == 0
      local copy, positions = {}, {}
      for i, key in ipairs(order) do
         assert(M.weights[key] and not positions[key], "Unexpected Ban Stamp list")
         copy[i], positions[key] = key, i
      end
      assert(#copy == 6, "Missing Ban Stamp candidate")
      if ready then
         table.sort(copy, function(a, b)
            local x, y = M.weights[a], M.weights[b]
            return x > y or x == y and positions[a] < positions[b]
         end)
      end
      return copy, ready
   end
end
