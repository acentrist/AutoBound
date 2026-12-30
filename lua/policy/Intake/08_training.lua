-- Decide which mark to train next on the actual field. This is rebuilt
-- after every transfer, including when the player resumes a native save.
do
   local F, T = Expedition.pilot, Expedition.transfer
   local level = Expedition.policy.count
   local maxSupport = F.lineup.supportSlots
   -- Spread Earthquake first. Raise it to L5 once the back line is in
   -- place to shorten the cooldown from seven seconds to six.
   local control = F.controlLevels
   local wanted = T.copy(control)
   wanted.volley = F.maxImprint
   F.supportLevels = wanted
   local finalLevel = F.maxImprint
   local primary = F.recruitLevels
   function F.crowdReady(hero)
      return level(hero, "earthquake") == wanted.earthquake
         and level(hero, "transfer") >= F.twoTargetTransfer
         and level(hero, "volley") > 0
         and level(hero, "lifesteal") > 0
   end
   -- Two-slot archers and Engineers have less space than Prism supports.
   local archer = { blind = control.blind, earthquake = 1 }
   local short = {
      D04 = { blind = control.blind, earthquake = control.earthquake },
      A06 = { blind = control.blind, earthquake = control.earthquake, relentless = control.relentless },
   }
   local function meets(u, goals)
      for key, n in pairs(goals) do
         if level(u, key) < n then return false end
      end
      return true
   end
   -- A resumed controller can still need the fifth Normal M. Reserve
   -- its seat and preserve its fifth mark while finishing Transfer.
   local retained = T.copy(control)
   retained.transfer = F.twoTargetTransfer
   function F.veteran(u)
      return u.owner == "A09"
         and u.rank == 3
         and meets(u, retained)
         and (level(u, "volley") == finalLevel or level(u, "soul_split") > 0 or level(u, "bash") > 0)
   end
   local function targets(u)
      if level(u, "volley") == 0 and F.veteran(u) then return control end
      if u.grade == "prism" then return wanted end
      return short[u.owner] or archer
   end
   local function needs(u, key)
      local n = targets(u)[key]
      return n and level(u, key) < n
   end
   F.needs = needs
   function F.trained(u, leader)
      if u.rank ~= 3 then return false end
      if leader and F.quakeLead(u) then return level(u, "earthquake") == wanted.earthquake end
      return meets(u, leader and primary or targets(u))
   end
   -- A single rear Seraph supplies a secondary target for the recruiter's
   -- Transfer. Commit only after both Engineers and all controllers are ready.
   -- Keep the same holder on resume, even if its level or roster order changes.
   local function splitReceiver(t)
      if not t.controllers or t.exchange or t.search or t.free ~= 0 then return end
      local eclipse, partner, first, holder
      for _, u in ipairs(t.controllers) do
         if not F.trained(u) then return end
         if u.owner == "A10" then
            eclipse = true
         elseif u.owner == "D04" or u.owner == "A06" then
            partner = true
         elseif u.owner == "A09" then
            if level(u, "soul_split") > 0 then
               if not holder or level(u, "soul_split") > level(holder, "soul_split") then holder = u end
            elseif level(u, "volley") > 0 and (not first or u.id < first.id) then
               first = u
            end
         end
      end
      if eclipse and partner then
         if holder and level(holder, "soul_split") >= finalLevel then return nil, true end
         return holder or first
      end
   end
   -- Blind alone leaves Grimwolf free to summon. Finish each remaining
   -- Seraph's on-hit stun before trading the next Volley. Eclipse keeps it.
   local function bashReceiver(line)
      local best, rank
      for _, u in ipairs(line) do
         if u.owner == "A09" and level(u, "soul_split") == 0 then
            local n = level(u, "bash")
            if n < finalLevel and (not best or n > rank or n == rank and u.id < best.id) then
               best, rank = u, n
            end
         end
      end
      return best
   end
   function F.trainingTask(t)
      local line = t.controllers or t.archers
      local leader = t.seraph
      -- Ignore incidental early Earthquakes. The five-seat line deliberately
      -- trains the lead before the first exchange, well before Chain.
      local chained = level(t.hero, "chain") == finalLevel
      t.leadQuake = t.prepareLead or chained and F.quakeLead(leader)
      local capacity = level(leader, "overlord")
      if capacity < F.lineup.firstCapacity then
         return capacity == 0 and "first_recruit" or "recruits"
      end
      if level(leader, "majesty") < primary.majesty then return "aura" end
      if (t.controllers or #line < maxSupport - 1) and t.free > 0 then return "seraph" end
      for _, u in ipairs(line) do
         if level(u, "earthquake") == 0 then return "earthquake" end
      end
      if capacity < primary.overlord then return "power" end
      local missing = F.recruitTask(t)
      if missing then return missing end
      for _, u in ipairs(line) do
         if needs(u, "blind") then return "blind" end
         if needs(u, "relentless") then return "relentless" end
      end
      for _, u in ipairs(line) do
         if needs(u, "volley") then return "volley" end
         if needs(u, "transfer") then return "transfer" end
      end
      if #line >= maxSupport or t.free == 0 then
         for _, u in ipairs(line) do
            if needs(u, "earthquake") then return "earthquake" end
         end
         if level(t.hero, "earthquake") < wanted.earthquake then return "earthquake" end
      end
      if t.search then return t.search.task end
      t.split, t.complete = splitReceiver(t)
      if t.split then return "soul_split" end
      -- Bash and the six-seat lead still wait for the full Phantom hand.
      if t.complete and chained and F.crowdReady(t.hero) then
         t.leadQuake = true
         -- Advanced W and Legendary W can train different fighters on one spin.
         t.bash = bashReceiver(t.controllers)
      end
      if t.leadQuake and level(leader, "earthquake") < wanted.earthquake then return "lead_quake" end
      if t.bash then return "bash" end
      return "support"
   end
end
