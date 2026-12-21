-- A deterministic integration grid, not a Monte Carlo estimate. Midpoints
-- avoid equality ambiguities. Boundary inputs below retain the exact branches.
suites.stone_draws=function()
  local out={}
  local bins=10000
  for _,d in ipairs(T.getAll()) do
    local pack=assert(T.makePack(d.key))
    local x=0
    local function draw(n)
      if n then return 1 end
      return x
    end
    local row={pack=pack,bins=bins,units={},lines={},symbols={},boundaries={},mismatches=0}
    out[d.id]=row
    local function count(counter,key)
      counter[key]=(counter[key] or 0)+1
    end
    for i=1,bins do
      x=(i-0.5)/bins
      local g,chance=T.rollUnit(pack,draw)
      local line=T.rollLine(pack,"W",draw)
      count(row.units,g)
      count(row.lines,line.grade)
      count(row.symbols,line.sym)
      if g~=line.grade or chance~=line.gradeChance then row.mismatches=row.mismatches+1 end
    end
    local total=0
    for _,g in ipairs({"special","normal","advanced","rare","legendary","prism"}) do
      local p=g=="special" and (pack.special or 0) or (pack.probs[g] or 0)
      if p>0 then
        for _,offset in ipairs({-1e-8,0,1e-8,p/2}) do
          x=total+offset
          if x>=0 and x<1 then
            local line=T.rollLine(pack,"A",draw)
            row.boundaries[#row.boundaries+1]={input=x,grade=line.grade,chance=line.gradeChance,symbol=line.sym}
          end
        end
        total=total+p
      end
    end
    if pack.pick then
      row.offers={}
      for _,v in ipairs({0.01,0.30,0.72,0.94,0.99999}) do
        x=v
        local offers={}
        for j,u in ipairs(T.rollPickCandidates(pack,"W",draw)) do
          offers[j]=take(u,"sym grade gradeChance rank")
        end
        row.offers[#row.offers+1]={draw=v,options=offers}
      end
    end
  end
  return out
end
