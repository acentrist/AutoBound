-- A first-pass stop plan for one live Hammer activation. The last five
-- indices reached on this pass were refreshed before delivery in the panel.
-- Never score the old symbols there. Recompute from observed stops as needed.
do
   local F, W = assert(Expedition.pilot), assert(Expedition.menus.weights)
   local reel = Expedition.menus.hammer
   local symbols = { "W", "A", "D", "S", "M", "H" }
   local fallback = { D = 3, A = 2, W = 2, S = 1, M = 1, H = 1 }
   local function integer(n, low, high)
      return type(n) == "number" and n >= low and n <= high and n % 1 == 0
   end
   local function check(v)
      assert(W[v.target] and #v.strips == 3, "Invalid Hammer objective")
      assert(not v.candle or integer(v.candle, 1, 3), "Invalid Candle column")
      if v.preview then
         local p = v.preview
         assert(integer(p.col, 1, 3) and (W[p.symbol] or p.symbol == "J"), "Invalid Hammer preview")
      end
      local rates = {}
      for _, a in ipairs(v.actions or {}) do
         local i, d = a.col, a.direction
         assert(integer(i, 1, 3) and (d == 1 or d == -1) and a.cycle == false, "Invalid Hammer assist")
         local k = i * d
         assert(not rates[k], "Repeated Hammer assist")
         local s = v.preview and v.preview.col == i and v.preview.symbol
         if d == 1 and v.candle == i then
            assert(not s or s == "J", "Conflicting Hammer preview")
            s = "J"
         end
         if s then
            rates[k] = (s == v.target or s == "J") and 10000 or 0
         else
            rates[k] = W[v.target]
         end
      end
      for i = 1, 3 do
         local s = v.strips[i]
         assert(
            type(s) == "string" and #s == reel.length and not s:find("[^WASMDHJ]"),
            "Invalid Hammer strip"
         )
         assert(
            not v.latest or integer(v.latest[i], reel.first, reel.length),
            "No stable stop remaining"
         )
         local fixed = v.fixed and v.fixed[i]
         assert(not fixed or integer(fixed, reel.first, reel.length), "Unsupported fixed stop")
      end
      return rates
   end

   -- The objective depends only on the matching cells and wildcards for
   -- the current symbol. Keep the earliest occurrence of each such window.
   local function windows(v, i, sym)
      local strip = v.strips[i]
      local fixed = v.fixed and v.fixed[i]
      local hi = fixed or v.latest and v.latest[i] or reel.length
      local out, seen = {}, {}
      for j = hi, fixed or reel.first, -1 do
         local m, b = 0, 0
         for r = 0, 2 do
            local k = (j + r - 1) % reel.length + 1
            local x = strip:sub(k, k)
            if x == sym or x == "J" then m = m + 2 ^ r end
            if x == "J" then b = b + 2 ^ r end
         end
         local key = m + 8 * b
         if not seen[key] and (sym == v.target or m == 7) then
            seen[key] = true
            out[#out + 1] = { stop = j, mask = m, wild = b }
         end
      end
      return out
   end
   local function bit(n, b)
      return math.floor(n / b) % 2
   end
   local function wins(a, b, c)
      local n = 0
      for i = 0, 2 do
         local mask = 2 ^ i
         n = n + bit(a, mask) * bit(b, mask) * bit(c, mask)
      end
      n = n + bit(a, 1) * bit(b, 2) * bit(c, 4) + bit(a, 4) * bit(b, 2) * bit(c, 1)
      return n + (a == 7 and 1 or 0) + (b == 7 and 1 or 0) + (c == 7 and 1 or 0)
   end
   local function probability(rates, a, b, c)
      local function edge(k, m)
         if m == 3 then return rates[k] or 0 end
         if m == 6 then return rates[-k] or 0 end
         return 0
      end
      if a == 7 and b == 7 then return edge(3, c) end
      if a == 7 and c == 7 then return edge(2, b) end
      if b == 7 and c == 7 then return edge(1, a) end
      return 0
   end
   local function prefer(x, y)
      if not y then return true end
      for i, n in ipairs(x) do
         if n ~= y[i] then return n > y[i] end
      end
      return false
   end
   function F.hammer(v)
      local rates = check(v)
      local best
      for _, sym in ipairs(symbols) do
         local first, second, third = windows(v, 1, sym), windows(v, 2, sym), windows(v, 3, sym)
         for _, a in ipairs(first) do
            for _, b in ipairs(second) do
               for _, c in ipairs(third) do
                  local full = a.mask == 7
                     and b.mask == 7
                     and c.mask == 7
                     and (a.wild ~= 7 or b.wild ~= 7 or c.wild ~= 7)
                  if full or sym == v.target and (not best or best.direct == 0) then
                     local direct = full and (sym == v.target and 4 or fallback[sym]) or 0
                     local assist = not full and probability(rates, a.mask, b.mask, c.mask) or 0
                     local n = wins(a.mask, b.mask, c.mask) - wins(a.wild, b.wild, c.wild)
                     local x, y, z = a.stop, b.stop, c.stop
                     local rank = { direct, assist, n, math.min(x, y, z), x + y + z, x, y, z }
                     if prefer(rank, best and best.rank) then
                        best = { symbol = sym, direct = direct, assist = assist, lines = n, stops = {
                           x,
                           y,
                           z,
                        }, rank = rank }
                     end
                  end
               end
            end
         end
      end
      local grid = {}
      for r = 0, 2 do
         for i, j in ipairs(best.stops) do
            local k = (j + r - 1) % reel.length + 1
            grid[#grid + 1] = v.strips[i]:sub(k, k)
         end
      end
      best.intent = table.concat(grid)
      return best
   end
end
