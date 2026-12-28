-- One-step Nudge policy. Read the visible board and legal buttons. No game methods or RNG.
do
   local F, W = assert(Expedition.pilot), assert(Expedition.menus.weights)
   local lines =
      { { 1, 2, 3 }, { 4, 5, 6 }, { 7, 8, 9 }, { 1, 5, 9 }, { 3, 5, 7 }, { 1, 4, 7 }, { 2, 5, 8 }, {
         3,
         6,
         9,
      } }
   local scale = 10000
   local function column(n)
      return n == 1 or n == 2 or n == 3
   end
   local function evaluate(g)
      local owner, whole = nil, true
      for i = 1, 9 do
         local x = g[i]
         if x ~= "J" then
            if owner and x ~= owner then whole = false end
            owner = x
         end
      end
      local wins = {}
      for i, line in ipairs(lines) do
         local x, ok = "J", true
         for _, cell in ipairs(line) do
            local s = g[cell]
            if s ~= "J" then
               if x ~= "J" and s ~= x then
                  ok = false
                  break
               end
               x = s
            end
         end
         if ok then wins[i] = x end
      end
      return wins, whole
   end
   local function cells(code)
      assert(type(code) == "string" and #code == 9 and not code:find("[^WASMDHJ]"), "Invalid board")
      local g = {}
      for i = 1, 9 do
         g[i] = code:sub(i, i)
      end
      return g
   end
   local function incoming(v, a)
      if a.cycle then return "wrap", { J = scale } end
      local same = v.preview and v.preview.col == a.col
      if v.candle == a.col and a.direction == 1 then
         assert(not same or v.preview.symbol == "J", "Conflicting Nudge observations")
         return "candle", { J = scale }
      end
      if same then return "preview", { [v.preview.symbol] = scale } end
      return "nominal", W
   end
   local function score(v, g, a)
      local x, d = a.col, a.direction
      local out = g[d == 1 and x + 6 or x]
      local method, choices = incoming(v, a)
      local prism, wanted, yielded, matching, hit = 0, 0, 0, 0, 0
      for s, weight in pairs(choices) do
         local after = { unpack(g) }
         if d == 1 then
            after[x], after[x + 3], after[x + 6] = a.cycle and out or s, g[x], g[x + 3]
         else
            after[x], after[x + 3], after[x + 6] = g[x + 3], g[x + 6], a.cycle and out or s
         end
         local wins, whole = evaluate(after)
         local won, qualifies, last = false, false, nil
         for i = 1, 8 do
            local symbol = wins[i]
            -- The delivery callback can pay a line again when it crosses this reel.
            if symbol and (i <= 5 or i == 5 + x) then
               won = true
               yielded = yielded + weight
               if symbol == v.target then matching = matching + weight end
               if i <= 5 then qualifies = true end
               if symbol ~= "J" then last = symbol end
            end
         end
         if won then hit = hit + weight end
         if whole and qualifies and last then
            prism = prism + weight
            if last == v.target then wanted = wanted + weight end
         end
      end
      local coins = v.pearl and not a.cycle and out ~= "J" and 50 or 0
      return {
         kind = "nudge",
         col = x,
         direction = d,
         cycle = a.cycle,
         source = method,
         lines = yielded,
         rank = { wanted, prism, 2 * yielded + matching, hit, matching, coins },
      }
   end
   local function better(a, b)
      if not b then return true end
      for i, x in ipairs(a.rank) do
         if x ~= b.rank[i] then return x > b.rank[i] end
      end
      if a.col ~= b.col then return a.col < b.col end
      if a.direction ~= b.direction then return a.direction > b.direction end
      return not a.cycle and b.cycle
   end
   local function skip(reason)
      return { kind = "skip", reason = reason }
   end
   function F.nudge(v)
      local g = cells(v.grid)
      local _, won = evaluate(g)
      assert(W[v.target], "Invalid target")
      assert(v.paid == nil, "A prior paid mask is not the integrated Nudge payout")
      for _, k in ipairs({ "last", "battery", "crest", "pearl" }) do
         assert(v[k] == nil or type(v[k]) == "boolean", "Invalid " .. k)
      end
      assert(v.candle == nil or column(v.candle), "Invalid Candle column")
      if v.preview ~= nil then
         assert(
            column(v.preview.col) and (W[v.preview.symbol] or v.preview.symbol == "J"),
            "Invalid preview"
         )
      end
      local best, seen = nil, {}
      for _, a in ipairs(v.actions) do
         assert(
            column(a.col) and (a.direction == 1 or a.direction == -1) and type(a.cycle) == "boolean",
            "Invalid action"
         )
         local key = 4 * a.col + a.direction + (a.cycle and 1 or 0)
         assert(not seen[key], "Repeated button")
         seen[key] = true
         local candidate = score(v, g, a)
         if better(candidate, best) then best = candidate end
      end
      if won then return skip("jackpot") end
      if not best then return skip("unavailable") end
      local r = best.rank
      if r[4] == 0 and r[6] == 0 then return skip("empty") end
      if
         v.last
         or r[2] > 0
         or best.lines >= scale
         or r[5] >= scale / 2
         or v.battery
         or v.crest and r[4] == scale
      then
         return best
      end
      return skip("reserve")
   end
end
