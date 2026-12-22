-- All ordered subsets of the four interacting position effects. Advance
-- to preparation 30 so all selected periodic effects fire together.
do
local function positions(ctx)
   local m=K.prepareSpin(ctx)
   local r={cells={}}
   local function pos(c)return c.col+3*(c.row-1)end
   for _,c in ipairs(m.forceCells)do
      assert(c.symbol=="W")
      r.cells[#r.cells+1]=pos(c)
   end
   for _,c in ipairs(m.forceJokerCells)do r.cells[#r.cells+1]=pos(c)end
   if m.goldenCell then r.gold=pos(m.goldenCell)end
   K.finishSpinModifiers()
   return r
end
suites.draw_order=function()
 return machineTrials(function(machine,set)
    local pool={"14","15","19","23"}
    local out={labels={},cases={}}
    if machine~="nudge"then return out end
    for i=1,32 do
       local seed=672162+i*113
       local rng=love.math.newRandomGenerator(seed)
       local row={seed=seed,rolls={}}
       out.labels[i]=row
       for j=1,30 do row.rolls[j]=rng:random()end
    end
    local order,used={},{}
    local function visit()
       local id=table.concat(order,"+")
       local rows={}
       out.cases[id~=""and id or"none"]=rows
       for i,label in ipairs(out.labels)do
          local _,ui=set(order)
          local slot=labSlot()
          for wave=36,40 do
             local turns=wave==36 and 5 or 6
             for j=1,turns do
                local ctx=spinContext(wave,j==1,true,false)
                ctx.spinIndexInWave=j
                prepare(ctx)
             end
             K.onBattleStart({waveId=wave,remainingBaseSpins=6-turns,gold=0})
             K.onBattleEnd({waveId=wave,victory=true})
          end
          slot.grid=board("WASMDHAWM")
          absorbCore("W")
          local ctx=spinFixture(slot,ui,41,1)
          rows[i]=seeded(label.seed,positions,ctx)
       end
       for _,k in ipairs(pool)do
          if not used[k]then
             used[k]=true;order[#order+1]=k
             visit()
             used[k]=nil;order[#order]=nil
          end
       end
    end
    visit()
    return out
 end).nudge
end
end
