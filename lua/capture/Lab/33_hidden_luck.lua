-- Direct public method tests. Restore the hidden-luck and guarantee
-- counters after every suite independently.
local function withLuck(fn)
  local h=L.hidden
  local save=copy(h.getState())
  local original=copy(L.pity.getState())
  local ok,result=pcall(fn,h,L.pity)
  h.importState(save);L.pity.importState(original)
  if not ok then error(result)end
  return result
end

-- All nonwinning canonical patterns with the long Joker spelling.
suites.correction_patterns=function()
 local s=labSlot()
 local lines=s:getWinningLinesDefinition()
 local function eval(a)return s:evaluateGrid(a)end
 local o={shapes={},tested=0,mismatches=0,examples={},counts={}}
 local grid={{},{},{}}
 local function validate()
   if #eval(grid)>0 then return end
   o.tested=o.tested+1
   local items=L.hidden.collectSingleCellCorrectionCandidates(grid,lines,eval)
   local expected,seen={},{}
   for i,cells in ipairs(lines)do
     for pos,xy in ipairs(cells)do
       local a,b=cells[pos%3+1],cells[(pos+1)%3+1]
       local sym=grid[a[1]][a[2]]
       if sym~="Joker" and sym==grid[b[1]][b[2]]then
         local prev=grid[xy[1]][xy[2]]
         grid[xy[1]][xy[2]]=sym
         if #eval(grid)==1 then expected[#expected+1]=i..":"..xy[1]..xy[2]..sym end
         grid[xy[1]][xy[2]]=prev
       end
     end
   end
   for i,v in ipairs(items)do seen[i]=v.lineId..":"..v.row..v.col..v.symbol end
   local key=tostring(#items)
   o.counts[key]=(o.counts[key]or 0)+1
   local counts={}
   for _,line in ipairs(grid)do
     for _,sym in ipairs(line)do counts[sym]=(counts[sym] or 0)+1 end
   end
   local pattern={}
   for _,sym in ipairs(ordinary)do if counts[sym]then pattern[#pattern+1]=counts[sym]end end
   table.sort(pattern)
   local shape=(counts.Joker or 0)..":"..table.concat(pattern,",")
   o.shapes[shape]=o.shapes[shape] or {}
   local s=o.shapes[shape]
   s[key]=(s[key] or 0)+1
   if table.concat(seen," ")~=table.concat(expected," ")then
     o.mismatches=o.mismatches+1
     if #o.examples<15 then o.examples[#o.examples+1]={gridString(grid),seen,expected}end
   end
 end
 local function visit(n,used)
    if n==10 then validate();return end
    local row,col=math.ceil(n/3),(n-1)%3+1
    grid[row][col]="Joker"
    visit(n+1,used)
    for k=1,math.min(6,used+1)do
      grid[row][col]=ordinary[k]
      visit(n+1,math.max(k,used))
    end
 end
 visit(1,0)
 return o
end
suites.correction_weights=function()
 local s=labSlot()
 local lines=s:getWinningLinesDefinition()
 local function eval(a)return s:evaluateGrid(a)end
 return withLuck(function(h,p)
   local out={}
   for _,sym in ipairs(symbols)do
     local cand=copy(h.collectSingleCellCorrectionCandidates(board("WWAMSMADH"),lines,eval))
     cand[3]=nil
     cand[2].symbol=sym;cand[2].winSymbol=sym
     local row={};out[sym]=row
     local lo,hi=0,1
     for j=1,48 do
        local mid=(lo+hi)/2
        local function rng()return mid end
        local choice=h.chooseWeightedCorrectionCandidate(cand,rng)
        if choice.lineId==1 then lo=mid else hi=mid end
     end
     row.cut=hi;row.ratio=1/hi-1
   end
   return out
 end)
end

suites.luck_state=function()
  return withLuck(function(h,p)
    local out={runs={},force={},early={},correction={}}
    -- Artificial outcome sequences exercise the state machines, independent
    -- of whether the slot's natural outcome could have been corrected.
    for _,start in ipairs({1,2,3,4,41})do
      local tests={};out.runs[tostring(start)]=tests
      for _,mode in ipairs({"loss","win","mixed","skip","excluded"})do
        h.reset();p.reset()
        local path={};tests[mode]=path
        for w=start,start+5 do
          h.onWaveStart(w)
          local r={wave=w,steps={}};path[#path+1]=r
          for i=1,4 do
            local win=mode=="win" or mode=="mixed" and w==start+4 and i==3
            local t=h.beginPaidSpin(true,w,true)
            local z={won=win,context=copy(t),chance=h.getCorrectionChance(t)}
            z.done=h.finalizePaidSpinOutcome(t,win)
            z.repeated=h.finalizePaidSpinOutcome(t,win)
            z.state=take(h.getState(),"luckDebt paidLossStreak wonThisWave paidSpinsThisWave")
            r.steps[i]=z
            if mode~="skip" or w~=start+1 then p.noteSpinResult(w,win,{exclude=mode=="excluded"}) end
          end
          p.finishWave(w)
          r.pity=copy(p.getState())
        end
      end
    end
    for _,mode in ipairs({"ordinary","excluded","alreadyForced","early","second","stoneFlag"})do
      p.reset()
      for w=41,43 do p.noteSpinResult(w,false);p.finishWave(w)end
      local test={waveId=mode=="early"and 3 or 44,excluded=mode=="excluded",alreadyForced=mode=="alreadyForced",
                  spinIndexInWave=mode=="second" and 2 or 1,isStoneSpin=mode=="stoneFlag"}
      local r={ctx=copy(test)}
      r.first=p.shouldForceSpin(test)
      r.pending=p.getState().guaranteePending
      r.next=p.shouldForceSpin({waveId=44})
      out.force[mode]=r
    end
    for _,w in ipairs({2,3,4,6,7,8,41})do
      local samples={};out.early[tostring(w)]=samples
      for perm=0,3 do
        for _,won in ipairs({false,true})do
          for _,used in ipairs({false,true})do
            for _,debt in ipairs({-3,0,3})do
              h.reset();h.onWaveStart(w)
              h.importState({luckDebt=debt,earlyCorrectionUsedThisWave=used,wonThisWave=won})
              h.recordPermanentUnits(perm)
              local ctx=h.beginPaidSpin(true,w,true)
              local row={won=won,used=used,perm=perm,debt=debt,chances={}}
              for _,spin in ipairs({1,3})do
                ctx.waveSpinIndex=spin
                local v={};row.chances[tostring(spin)]=v
                for loss=1,9 do
                  ctx.prospectiveLossStreak=loss
                  v[loss]=h.getCorrectionChance(ctx)
                end
              end
              samples[#samples+1]=row
            end
          end
        end
      end
    end
    local s=labSlot()
    local lines=s:getWinningLinesDefinition()
    local function evaluate(g)return s:evaluateGrid(g)end
    for _,code in ipairs({"WWAMSMADH","WASMDHAWM","WJAMDHASM","WWSWWSAAH","WWWWWWWWA","WWWWWWWWW","JWAWWAAAS"})do
      local block={};out.correction[code]=block
      for mask=0,9 do
        local protected={}
        if mask>0 then protected[math.ceil(mask/3)..":"..((mask-1)%3+1)]=true end
        local row={mask=mask,samples={}}
        block[mask+1]=row
        for i=1,100 do
          h.reset()
          local g=unpackGrid(code)
          local ctx={eligible=true,waveId=41,endless=true,waveSpinIndex=4,
                     prospectiveLossStreak=8,prospectiveLuckDebt=1}
          local pick=h.tryCorrection({context=ctx,grid=g,lines=lines,evaluate=evaluate,
                    protectedCells=protected,random=function()return (i-.5)/100 end})
          local after=gridString(g)
          row.samples[after]=(row.samples[after]or 0)+1
        end
      end
    end
    return out
  end)
end
