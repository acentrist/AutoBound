-- Resolve every legal branch via the same promotion queries as the roster.
local function visitForms(visit)
  for _,symbol in ipairs(symbols) do
    local tierList=symbol=="Joker" and {"special"} or C.unitGrades.order
    for _,grade in ipairs(tierList) do
      local prefix=symbol.."/"..grade.."/"
      visit(prefix.."1",symbol,grade,1,nil)
      local base=spawnForm(symbol,grade,1)
      for i,mid in ipairs(G.getPromotionOptions(base,2)) do
        visit(prefix.."2."..i,symbol,grade,2,mid)
        local promoted=spawnForm(symbol,grade,2,mid)
        for j,v in ipairs(G.getPromotionOptions(promoted,3)) do
          visit(prefix.."3."..i.."."..j,symbol,grade,3,v)
        end
      end
    end
  end
end

suites.promotion_gate=function()
  local out={}
  visitForms(function(code,sym,grade,rank,choice)
    local threshold=rank==3 and 30 or assert(C.evolution.rankThresholds[grade][rank+1])
    local row={};out[code]=row
    for _,lv in ipairs({threshold-1,threshold,threshold+1,100}) do
      local b=lineup({{sym,grade,rank,choice and choice.id},{"A","normal"}})
      local a,v=b.rosterUnits[1],b.rosterUnits[2]
      v.absorbLV=math.max(1,(lv-2)*3)
      local before=unitInfo(a)
      local record=resolveVictim(b,a,v)
      local r={level=lv,prior=before.absorbLV,rank=a.rank,actual=a.absorbLV,
               promotion=a.needsClassSelect==true,awakening=A.eligible(a)==true}
      r.began=b:beginBattle(area(),{})
      r.mode=b.mode
      if r.began then
        r.actor=take(b.allies[1],"absorbLV rank maxhp dmg")
      end
      row[#row+1]=r
    end
  end)
  return out
end
