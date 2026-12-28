-- Role-specific priorities apply to the visible player only. Validate the
-- whole hand against the catalog before specializing an existing order.
do
   local F, P = Expedition.pilot, Expedition.policy
   local function first(cards, keys, field)
      for _, key in ipairs(keys) do
         for i, v in ipairs(cards) do
            if field then
               if not v.locked and v[field] == key then return i end
            elseif v == key then
               return i
            end
         end
      end
   end

   -- Preserve control range before personal damage. Other Seraphs keep
   -- Return Ward ahead of damage. A support bomb should keep targets together.
   local lead = { "A08", "A07", "A04", "A25", "A24" }
   local support = {
      D04 = { "D06", "D12", "D11" },
      A06 = { "A19", "A08", "A07", "A15", "A04", "A01", "A14", "A05", "A02", "A12", "A18", "A09" },
   }
   function F.awaken(hand, u, units)
      local fallback = P.awaken(hand, u)
      local order = support[u.owner]
      if u.owner == "A09" and F.isRecruiter(u, units) then order = lead end
      if order then return first(hand, order) or fallback end
      return fallback
   end

   -- Rank three offers traits on the same class. The recruiter needs last
   -- hits and benefits from damage against controlled enemies. At high levels
   -- Rapid Strikes can cost 30% ATK after the practical speed limit.
   -- Concentration if offered, then Undying, Predatory Instinct,
   -- Opportunity Strikes, Battle Fervor and Combat Shift.
   local traits = {
      "14",
      "07",
      "25",
      "27",
      "10",
      "15",
      "21",
      "20",
      "05",
      "08",
      "26",
      "09",
      "19",
      "17",
      "06",
      "16",
      "11",
      "04",
      "31",
      "22",
      "30",
      "28",
      "29",
      "32",
   }
   function F.recruitTrait(cards, default)
      return first(cards, traits, "trait") or default
   end
end
