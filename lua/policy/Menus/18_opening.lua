-- Make only changes offered by the machine screen. Preserve the order of
-- an already-correct pair, including a target that is in the other slot.
do
   local F = Expedition.pilot
   function F.favorites(candidates, current, limit)
      assert(limit == 0 or limit == 1 or limit == 2, "Unexpected rate-up slots")
      local byID, chosen, available, result = {}, {}, {}, {}
      for _, card in ipairs(candidates) do
         assert(card.key and not byID[card.id], "Duplicate favorite")
         byID[card.id] = card.key
      end
      for _, id in ipairs(Expedition.menus.offers.targets) do
         local key = byID[id]
         if key and #available < limit then
            available[#available + 1] = key
            chosen[key] = true
         end
      end
      for i = 1, limit do
         if chosen[current[i]] then
            result[i] = current[i]
            chosen[current[i]] = nil
         end
      end
      for _, key in ipairs(available) do
         if chosen[key] then
            for i = 1, limit do
               if not result[i] then
                  result[i] = key
                  break
               end
            end
         end
      end
      return result
   end

   local priorities = Expedition.menus.stand
   function F.stand(stock, balance, state)
      assert(type(balance) == "number" and balance >= 0, "Invalid Originite balance")
      if state == "sold" or state == "carry" or state == "closed" then return end
      assert(state == "open", "Unknown Stone stand state")
      local best, score
      for i, card in ipairs(stock) do
         local value = assert(priorities[card.id], "Unknown Stone stand offer")
         assert(card.cost > 0 and card.cost % 1 == 0, "Invalid Stone price")
         if card.cost <= balance and (not score or value < score) then
            best, score = i, value
         end
      end
      return best
   end

   -- A normal hand can show only Back and Reroll. Back keeps the offer
   -- pending. Prefer a passive in a free slot, avoiding targeting dialogs.
   local spare = Expedition.menus.spares
   function F.visibleCore(v)
      local a = F.core(v)
      if a.kind ~= "skip" or v.canSkip then return a end
      if #v.held == Expedition.menus.coreSlots then return { kind = "park" } end
      for _, id in ipairs(spare) do
         for i, card in ipairs(v.cards) do
            if id == card then return { kind = "select", pos = i, id = id, temporary = true } end
         end
      end
      error("No reviewed temporary core")
   end
end
