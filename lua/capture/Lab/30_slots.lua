-- Traverse one board per equality pattern. Zero designates a wild symbol.
-- The weighted analysis expands each partition over injections into the six symbols.
suites.slot_patterns=function()
  local slots=S.new()
  local lines=slots:getWinningLinesDefinition()
  local names={"W","A","S","M","H","D"}
  local grid={{},{},{}}
  local freq={0,0,0,0,0,0}
  local byShape,examples={},{}
  local total,errors=0,0
  local function evaluate(used,jokers)
    total=total+1
    local wins,symbol,byLine=slots:evaluateGrid(grid)
    local winning=0
    local first,wrong=nil,false
    for line,cells in ipairs(lines) do
      local match,consistent=nil,true
      for _,xy in ipairs(cells) do
        local s=grid[xy[1]][xy[2]]
        if s~="J" then
          if match and s~=match then consistent=false end
          match=s
        end
      end
      if consistent then
        winning=winning+1
        match=match or "Joker"
        first=first or match
        if wins[winning]~=line or byLine[line]~=match then wrong=true end
      elseif byLine[line] then wrong=true end
    end
    local jackpot=S.isJackpotGrid(grid)
    if wrong or #wins~=winning or first~=symbol or (used<=1)~=jackpot then
      errors=errors+1
      if #examples<10 then
        examples[#examples+1]={board=copy(grid),wins=wins,symbol=symbol,jackpot=jackpot}
      end
    end
    local shape={}
    for i=1,used do shape[i]=freq[i] end
    table.sort(shape)
    local key=jokers..":"..table.concat(shape,",")
    local row=byShape[key]
    if not row then
      row={wild=jokers,counts=shape,lines={0,0,0,0,0,0,0,0,0},jackpots=0}
      byShape[key]=row
    end
    row.lines[#wins+1]=row.lines[#wins+1]+1
    if jackpot then row.jackpots=row.jackpots+1 end
  end
  local function visit(cell,used,wild)
    if cell==10 then evaluate(used,wild);return end
    local row=grid[math.ceil(cell/3)]
    local col=(cell-1)%3+1
    row[col]="J"
    visit(cell+1,used,wild+1)
    for k=1,math.min(used+1,#names) do
      row[col]=names[k]
      freq[k]=freq[k]+1
      visit(cell+1,math.max(used,k),wild)
      freq[k]=freq[k]-1
    end
  end
  visit(1,0,0)
  return {patterns=total,mismatches=errors,examples=examples,lines=lines,shapes=byShape}
end

suites.slot_cases=function()
  local slots=S.new()
  local sample={"WWWWWWWWA","WASMHDSWA","WWWWWWWWW","AWAWAWAWA","WWWMMMDDD",
                "JJJJJJJWA","JJJJJJJJW","JJJJJJJJJ","WWJWWWJWW","WJWASMWDH"}
  return map(sample,function(str)
    local g=board(str)
    local winners,symbol,perLine=slots:evaluateGrid(g)
    local r={checked=true,won=#winners>0,lines=winners,symbol=symbol,lineSymbols=perLine}
    local t={lines=winners,first=symbol,perLine=perLine,gridJackpot=S.isJackpotGrid(g),
             resultJackpot=S.isJackpotResult(r,winners,g),counts=M.countSymbols(g)}
    for _,row in ipairs(g) do
      for col,s in ipairs(row) do if s=="J" then row[col]="Joker" end end
    end
    local a,b,c=slots:evaluateGrid(g)
    t.longForm={lines=a,first=b,perLine=c,gridJackpot=S.isJackpotGrid(g)}
    return t
  end)
end
suites.assists=function()
  local results={}
  local function incoming() return "S" end
  for _,s in ipairs({"AWMWHJWAD","WASMDHAWM","WWWWWWWWW","JJJJJJJJJ","DWDADWHDJ"}) do
    local g=board(s)
    local row={nudge={},blast={},blastable=M.blastableRows(g),allowed=M.blastableSymbols(g,{})}
    for col=1,3 do
      for _,direction in ipairs({-1,1}) do
        for _,cycle in ipairs({false,true}) do
          local opts={direction=direction,cycle=cycle}
          local p=M.planNudge(g,col,incoming,opts)
          row.nudge[#row.nudge+1]={col=col,direction=direction,cycle=cycle,grid=p.finalGrid,
                                    removed=p.removedSymbols,columns=p.columns}
        end
      end
    end
    for _,sym in ipairs({"W","A","S","M","H","D","J"}) do
      for _,rise in ipairs({false,true}) do
        local p=M.planBlast(g,sym,incoming,{rise=rise})
        row.blast[#row.blast+1]={symbol=sym,rise=rise,grid=p.finalGrid,
                                 selected=p.selectedCount,removed=p.removed,incoming=p.incomingCells}
      end
    end
    results[s]=row
  end
  return results
end
suites.luck=function()
  local rows={}
  for _,wave in ipairs({1,2,3,4,5,6,7,8,9,10,20,31,40,41,100,300}) do
    for spin=1,8 do
      for losses=0,9 do
        local t={eligible=true,waveId=wave,waveSpinIndex=spin,endless=true,
                 prospectiveLossStreak=losses,prospectiveLuckDebt=0}
        local combined,reason=L.hidden.getCorrectionChance(t)
        local rule,source=L.hidden.getWaveRuleChance(t)
        local p={wave=wave,spin=spin,losses=losses,combined=combined,reason=reason,
                 waveRule=rule,source=source,streak=L.hidden.getStreakChance(t),
                 round=L.hidden.getRoundChance(t)}
        t.eligible=false
        p.ineligible=L.hidden.getCorrectionChance(t)
        rows[#rows+1]=p
      end
    end
  end
  return rows
end
