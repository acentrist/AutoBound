-- Match each donor to a retained fighter and its ordered imprint hand.
-- Training decides the current target. An incidental drop can improve
-- another hand during the same spin.
do
   local F, V = Expedition.pilot, Expedition.vanguard
   local level = Expedition.policy.count
   local primary, wanted = F.recruitLevels, F.supportLevels
   local needs, earlier, crowdReady = F.needs, F.earlier, F.crowdReady
   local recruit = { "overlord", "majesty", "execute", "relentless", "transfer" }
   local quakeHand = { "overlord", "majesty", "execute", "earthquake", "transfer" }
   local support = { "blind", "earthquake", "relentless", "volley", "transfer" }
   local splitOrder = { "blind", "earthquake", "relentless", "transfer", "soul_split" }
   local bashOrder = { "blind", "earthquake", "relentless", "transfer", "bash" }
   local phantom = { "majesty", "earthquake", "lifesteal", "relentless", "transfer", "volley" }
   -- Keep the backup aura through the transition. A trained Phantom can
   -- trade it for Chain once Seraph supplies the full aura on its own.
   local reserveHand = { "majesty", "earthquake", "lifesteal", "transfer", "volley" }
   local crowdHand = { "earthquake", "lifesteal", "transfer", "volley", "chain" }
   local reserveTarget = {}
   for _, key in ipairs(reserveHand) do
      reserveTarget[key] = F.maxImprint
   end

   local function choose(t, tag)
      local line = t.controllers or t.archers
      local leader = t.seraph
      local hand = t.leadQuake and quakeHand or recruit
      if
         primary[tag]
         and level(leader, tag) < primary[tag]
         and not (tag == "relentless" and t.leadQuake)
      then
         return leader, hand
      end
      if tag == "soul_split" and t.split then return t.split, splitOrder end
      if tag == "bash" and t.bash then return t.bash, bashOrder end
      if wanted[tag] then
         local best
         for _, u in ipairs(line) do
            if
               needs(u, tag)
               and (
                  not best
                  or level(u, tag) < level(best, tag)
                  or level(u, tag) == level(best, tag) and earlier(u, best)
               )
            then
               best = u
            end
         end
         if best then return best, support end
      end
      local chain = level(t.hero, "chain")
      if tag == "chain" and chain < F.maxImprint and t.complete and crowdReady(t.hero) then
         return t.hero, crowdHand
      end
      -- Reconstruct the choice from the actual hand after a resume. Surplus
      -- Prism W donors must not alternate the fifth slot back to Majesty.
      local trainedChain = chain > 0 and crowdReady(t.hero)
      if tag == "majesty" and trainedChain then return leader, hand end
      if
         tag == "majesty" and level(t.hero, tag) == 0
         or tag == "earthquake" and level(t.hero, tag) < wanted.earthquake
      then
         return t.hero, phantom
      end
      if
         leader.level < F.lineup.recruiterReady
         or tag == "overlord"
         or tag == "timeless"
         or tag == "chain"
      then
         return leader, hand
      end
      for _, u in ipairs(line) do
         if u.grade == "prism" and u.rank < 3 then return u, support end
      end
      if t.complete then
         if tag == "transfer" or reserveTarget[tag] and level(t.hero, tag) < reserveTarget[tag] then
            return t.hero, trainedChain and crowdHand or reserveHand
         end
      elseif tag == "transfer" or tag == "lifesteal" then
         return t.hero, phantom
      end
      return leader, hand
   end

   function F.absorb(v, t, donor, deploy)
      if not t.prism then return V.absorb(v, t, donor, deploy) end
      if not donor and not deploy and v.used <= v.limit then return end
      local swap = t.exchange
      if swap and donor == swap.victim then return end
      if swap and not donor and not t.keep[swap.victim] then
         return {
            victim = swap.victim,
            receiver = swap.receiver,
            imprints = support,
            reason = deploy and "train" or "capacity",
            branch = swap.branch,
         }
      end
      local victim
      for _, u in ipairs(t.paid) do
         local role = t.keep[u.id]
         if donor == u.id and (not role or role == "seal") or not donor and not role then
            if not victim or u.level < victim.level or u.level == victim.level and u.id < victim.id then
               victim = u
            end
         end
      end
      if not victim then return end
      local receiver, order = choose(t, victim.signature)
      assert(receiver ~= victim and t.keep[receiver.id], "Missing retained receiver")
      return {
         victim = victim.id,
         receiver = receiver.id,
         imprints = order,
         reason = donor and "reserve" or deploy and "train" or "capacity",
      }
   end
end
