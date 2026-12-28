-- Reconcile the player's current roles before planning any transfers.
do
   local F, V, P, T = Expedition.pilot, Expedition.vanguard, Expedition.policy, Expedition.transfer
   -- The opening allocator reserves the highest-level Prism W, while the
   -- combat ranking also considers traits, equipment and the current wave.
   -- Keep the trained warrior. At equal level use the combat winner (then ID).
   local function opening(t)
      local hero = t.hero
      if not hero or hero.symbol ~= "W" or hero.grade ~= "prism" or t.protected[hero.id] then
         return t
      end
      for _, u in ipairs(t.paid) do
         if u.symbol == "W" and u.grade == "prism" and t.protected[u.id] then
            if u.level > hero.level then
               t.hero = u
               t.keep[hero.id] = nil
            else
               t.protected[u.id], t.keep[u.id] = nil, nil
            end
            break
         end
      end
      t.protected[t.hero.id] = true
      return t
   end

   -- Prefer a cheap, untrained Bloodline donor. Paid units are sorted by ID.
   function F.spareDonor(t, symbol, room)
      local best
      for _, d in ipairs(t.paid) do
         if
            not t.keep[d.id]
            and d.symbol == symbol
            and d.level == 1
            and d.rank == 1
            and #d.imprints == 0
            and (d.grade == "normal" or d.grade == "advanced")
            and T.cost(d) <= room
         then
            if
               not best
               or T.cost(d) < T.cost(best)
               or T.cost(d) == T.cost(best) and best.grade == "advanced" and d.grade == "normal"
            then
               best = d
            end
         end
      end
      return best
   end
   -- Only resolve ties among untouched candidates. If one is already being
   -- trained, preserve the existing Overlord and level ordering, even on resume.
   local function firstArcher(t)
      local old = t.seraph
      if not old or t.hero == old or old.level ~= 1 or old.rank ~= 1 then return end
      local best, score
      for _, u in ipairs(t.paid) do
         if u.symbol == "A" and u.grade == "prism" then
            if u.rank ~= 1 or u.level ~= 1 or #u.imprints > 0 then return end
            local n = F.archerGrowth(u.traits and u.traits[1] and u.traits[1].id)
            if n > 0 and (not best or n > score or n == score and u.id < best.id) then
               best, score = u, n
            end
         end
      end
      if not best or T.cost(best) ~= T.cost(old) then return end
      if best ~= old then
         if t.keep[best.id] or old.locked then return end
         if t.protected then
            t.protected[old.id], t.protected[best.id] = nil, true
         end
         t.keep[old.id], t.keep[best.id] = nil, "seraph"
         t.seraph = best
      end
      t.firstArcher = best.id
   end
   function F.baseRoster(v)
      local t = V.roster(v)
      if not v.successor then firstArcher(t) end
      if not t.late then return opening(t) end
      if
         not v.seal
         or not t.ready
         or not t.seraph
         or t.context.pressure
         or t.target ~= "D"
         or t.saved.D
         or (t.task ~= "first_recruit" and t.task ~= "recruits")
      then
         return t
      end
      local d = F.spareDonor(t, "D", t.free)
      if not d and #t.archers >= F.lineup.supportSlots then
         -- Use only the last archer in the planner's value order. Keep every
         -- Earthquake carrier and the original five-archer Blind threshold.
         local last = t.archers[#t.archers]
         if T.cost(last) == 0 or P.count(last, "earthquake") > 0 then return t end
         local blind = 0
         for i = 1, #t.archers - 1 do
            blind = blind + P.count(t.archers[i], "blind")
         end
         if blind < F.lineup.reserveBlind then return t end
         d = F.spareDonor(t, "D", t.free + T.cost(last))
         if d then
            assert(t.keep[last.id] == "support")
            table.remove(t.archers)
            t.keep[last.id] = nil
            t.free = t.free + T.cost(last)
         end
      end
      if d then
         t.saved.D = d
         t.keep[d.id] = "seal"
         t.free = t.free - T.cost(d)
         assert(t.free >= 0)
      end
      return t
   end
end
