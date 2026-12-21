-- Full and partial research contexts on a clean title instance. Restore
-- research flags and counters after every run, including failures.
suites.grade_pity=function()
  local g=L.grade
  local state,research=copy(g.getState()),copy(g.getResearch())
  local ok,result=pcall(function()
    local out={tables={},spawns={}}
    local base=copy(C.unitGrades.probabilities)
    for _,full in ipairs({false,true}) do
      for _,rare in ipairs({false,true}) do
        for tier=0,3 do
          local flags={full=full,rare=rare,legendaryTier=tier}
          g.setResearch(copy(flags))
          local row={flags=flags,rareStart=g.rareStart(),legendaryStart=g.legendaryStart(),draws={}}
          out.tables[#out.tables+1]=row
          local function sample(a,b)
            g.importState({unitsSinceRare=a,unitsSinceLegendary=b})
            local p=g.boostedProbs(copy(base))
            row.draws[#row.draws+1]={rare=a,legendary=b,changed=p~=nil,p=p or copy(base)}
          end
          for n=0,250 do sample(n,n) end
          for _,a in ipairs({0,19,20,21,36,37,38,60,150,500,1000}) do
            for _,b in ipairs({0,59,60,61,69,70,79,80,81,200,250,500,1000}) do sample(a,b) end
          end
        end
      end
    end
    for _,grade in ipairs(grades) do
      g.importState({unitsSinceRare=5,unitsSinceLegendary=7})
      g.noteSpawn(grade)
      out.spawns[grade]=copy(g.getState())
    end
    return out
  end)
  g.setResearch(research)
  g.importState(state)
  if not ok then error(result) end
  return result
end
