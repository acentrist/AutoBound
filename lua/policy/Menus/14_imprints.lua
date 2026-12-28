-- Resolve ties in a full hand after the role or opening solver has decided
-- which marks take priority. Leave the policy that produced each archive intact.
do
   local B, C, T, V = Expedition.book, Expedition.choices, Expedition.transfer, Expedition.vanguard
   local function prefer(a, b)
      if a.expired ~= b.expired then return a.expired end
      if a.score ~= b.score then return a.score > b.score end
      if a.level ~= b.level then return a.level < b.level end
      return a.id < b.id
   end
   function Expedition.pilot.imprint(host, donor, order, context)
      local tag, limit = T.signature(donor), T.capacity(host)
      local priority, seen = {}, {}
      for _, key in ipairs(order) do
         assert(B.imprints[key] and not priority[key], "Invalid imprint priority")
         priority[key] = true
      end
      local options = {}
      for i, mark in ipairs(host.imprints) do
         assert(
            B.imprints[mark.id] and not seen[mark.id] and B.imprints[mark.id][mark.level],
            "Invalid held imprint"
         )
         seen[mark.id] = true
         if not priority[mark.id] then options[#options + 1] = i end
      end
      assert(#host.imprints <= limit, "Imprint capacity exceeded")
      local action, index = C.imprint(host, tag, order, limit)
      if action ~= "replace" or #options < 2 then return action, index end
      assert(priority[tag], "Unknown replacement objective")
      local best
      for _, i in ipairs(options) do
         local mark = host.imprints[i]
         local projected = T.apply(host, donor, "replace", i)
         local skill = V.actor(projected, context)
         local expired = context.wave > 150 and (mark.id == "poison" or mark.id == "ruin")
         local row =
            { index = i, id = mark.id, level = mark.level, score = skill.personal, expired = expired }
         if not best or prefer(row, best) then best = row end
      end
      return action, best.index
   end
end
