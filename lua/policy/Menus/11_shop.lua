-- Keep one full core redraw budget until all eight target IDs are equipped.
-- Item upgrades and first purchases compete for exactly the same surplus.
do
   local F, M = Expedition.pilot, Expedition.menus
   local ids, order = M.itemIds, M.offers.items
   local maxRefreshPrice = 2
   local integer = F.validAmount
   function F.shopBudget(essence, held)
      assert(integer(essence), "Invalid shop balance")
      if F.coresReady(held) then return essence, true end
      return math.max(0, essence - M.offers.redraw), false
   end

   local function readyForHeart(c, units)
      if c.wave <= 100 or c.pressure then return false end
      local line, goal = F.line(units), F.lineup
      return line.followers == goal.followers
         and line.dual >= goal.minimumArchers
         and line.overlord >= goal.firstCapacity
   end

   -- Preserve the displayed position even when a lower price breaks a tie.
   local function inspect(v, gear)
      local slots, best = 0, {}
      for id, level in pairs(gear) do
         local item = assert(M.items[id], "Unknown item")
         assert(integer(level) and level >= 1 and level <= item.max, "Unexpected gear level")
         slots = slots + 1
      end
      assert(
         slots <= M.itemSlots and integer(v.step) and v.step >= 1 and integer(v.price) and #v.cards > 0,
         "Incomplete shop offer"
      )
      for i, x in ipairs(v.cards) do
         local item = assert(M.items[x.id], "Unknown shop item")
         local level = gear[x.id] or 0
         assert(
            type(x.available) == "boolean"
               and (not x.available or integer(x.cost))
               and (x.level == nil or x.level == level),
            "Stale shop card"
         )
         if
            x.available
            and level < item.max
            and (not best[x.id] or x.cost < v.cards[best[x.id]].cost)
         then
            best[x.id] = i
         end
      end
      return M.itemSlots - slots, best
   end

   function F.shop(v, units, c)
      local gear = c.gear
      local room, cards = inspect(v, gear)
      local surplus, complete = F.shopBudget(v.essence, v.held)
      local largest = 0
      for _, id in ipairs(order) do
         local item, level = M.items[id], gear[id] or 0
         local heart = id == ids.BurningHeart
         local eligible = not (id == ids.ScatterScope and gear[ids.RapidFireManual])
            and not (heart and v.heartUnlocked == false)
         if eligible and level < item.max and (level > 0 or room > 0) then
            -- Preserve the Heart slot even while the health penalty is unsafe.
            if level == 0 then room = room - 1 end
            if not heart or readyForHeart(c, units) then
               local pos = cards[id]
               if pos and v.cards[pos].cost <= surplus then
                  return { kind = "buy", pos = pos, id = id }
               end
               largest = math.max(largest, item.prices[level + 1])
            end
         end
      end
      -- Use at most one redraw at the start of this preparation. A free
      -- shop token is separate from the free offers on the core screen.
      if largest > 0 and v.step == 1 and surplus > 0 then
         if v.free or complete and v.price <= maxRefreshPrice and surplus >= v.price + largest then
            return { kind = "reroll" }
         end
      end
      return { kind = "leave" }
   end
end
