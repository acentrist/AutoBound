-- Repeated fixed payouts separate the reveal and roster delivery credits.
-- Pending lever states are assigned inputs, including on the Base profile.
do
local codes={"WASMDHAWM","WWAAMWHDW","WWAAWWWAA","WWWWAWAWA","WWWWWAAWA","WWWWWWAWA","WWWWWWWAA",
   "WWWWWWWWA","WWWWWWWAW","WWWWWWWWW","WJJJJJJJJ","JJJJJJJJJ","WAWASMWHD","WAWMWASWD","WASMDHAJM","WWAWJSMHD","WWAJSMHJD","WJAJSMHDJ","WWAWSWMJH"}
suites.draw_income=function()
 local out={}
 for _,mode in ipairs({"base","full"})do
    Journey.profile("nudge",mode,function(build)
       for _,free in ipairs({false,true})do
          for _,mirror in ipairs({false,true})do
             for _,code in ipairs(codes)do
                local function trial()
                   local s=build({from=41})
                   local env,b,slot=s.env,s.b,s.slot
                   env.coins=2000
                   if mirror then K.select(copy(K.getById("08")),b)end
                   local t={mode=mode,free=free,echo=mirror,code=code,steps={}}
                   local begin=slot.startSpin
                   slot.startSpin=function(self,...)
                      forceGrid(self._coreSpinMods,code)
                      return begin(self,...)
                   end
                   for i=1,2 do
                      if free then env.freeSpinCredits=1 end
                      local a={before=env.jungsu}
                      assert(s.start(false),"Unfunded draw")
                      a.paid=env.lastSpinWasPaid
                      for _=1,35 do slot:update(.1)end
                      Journey.reveal(s,{},i-1)
                      a.revealed=env.jungsu
                      local x=s.drain()
                      a.settled=env.jungsu
                      a.lines=#x.calls;a.jackpot=x.award;a.grid=x.code
                      t.steps[i]=a
                   end
                   return t
                end
                out[#out+1]=seeded(91,trial)
             end
          end
       end
    end)
 end
 return out
end
end

-- Observe the grid returned by the generator before modifiers and the
-- pending grid after forced cells. No assisted play or extra cores.
do
suites.lever_test=function()
 local out={}
 local function checks(mode,wave,n)
    Journey.profile("nudge",mode,function(build)
      for _,kind in ipairs({"cash","free","poor","bloodline","joker","both"})do
        for _,pending in ipairs({false,true})do
           for seed=1,n do
              local r={mode=mode,wave=wave,kind=kind,pending=pending}
              local function go()
                local s=build({from=wave})
                local env,b,slot=s.env,s.b,s.slot
                s.update(1/60)
                if kind=="bloodline"or kind=="both"then
                    K.select(copy(K.getById("15")),b)
                    K.onAbsorb({waveId=wave,info={victim={sym="W"}}})
                elseif kind=="free"then env.freeSpinCredits=1
                elseif kind=="poor"then env.coins=0 end
                if kind=="joker"or kind=="both"then K.select(copy(K.getById("19")),b)end
                b._comebackGuaranteedSpinUsed=pending
                b._comebackGuaranteedSpinPending=pending
                local start=slot.startSpin
                slot.startSpin=function(self,...)
                   r.armed=self.forceWinOnce==true
                   r.paid=env.lastSpinWasPaid
                   r.special=(self._hiddenLuckSpinContext or {}).specialGuaranteed
                   return start(self,...)
                end
                local buildGrid=slot.buildResultGrid
                slot.buildResultGrid=function(self,...)
                   local g=buildGrid(self,...)
                   r.generated=gridString(g)
                   return g
                end
                r.price=s.price()
                r.allowed=s.start(false)
                r.remaining=b._comebackGuaranteedSpinPending==true
                if r.allowed then
                   r.fixed={}
                   local m=slot._coreSpinMods
                   for _,cell in ipairs(m.forceCells)do r.fixed[#r.fixed+1]={3*(cell.row-1)+cell.col,cell.symbol}end
                   for _,cell in ipairs(m.forceJokerCells)do r.fixed[#r.fixed+1]={3*(cell.row-1)+cell.col,"J"}end
                   r.prepared=gridString(slot.pendingGrid)
                   for j=1,35 do slot:update(.1)end
                   Journey.reveal(s,{},0)
                   r.code=gridString(slot.grid)
                   local t=s.drain()
                   r.count=#t.members
                   r.lines=#slot:evaluateGrid(slot.grid)
                end
                return r
              end
              out[#out+1]=seeded(seed,go)
           end
        end
      end
    end)
 end
 for _,wave in ipairs({1,5,41})do
    checks("base",wave,4);checks("full",wave,wave==41 and 512 or 4)
 end
 return out
end
end
