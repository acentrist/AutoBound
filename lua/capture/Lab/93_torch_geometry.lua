-- Rebuild the original payment result and query the pending Torch mask.
-- Queue only. Timed resolution is exercised by torch_trials and setup_trials.
do
suites.torch_geometry=function()
  return withCores(function(set)
    set({"27"})
    local s=labSlot()
    local grid={{},{},{}}
    s.grid=grid
    local out={count=0,queued=0,won=0,jackpot=0,mask={},failures=0,examples={}}
    local lines=s:getWinningLinesDefinition()
    local function run()
      out.count=out.count+1
      local wins,sym,byLine=s:evaluateGrid(grid)
      local hit=#wins>0
      local jackpot=S.isJackpotGrid(grid)
      local result={checked=true,won=hit,winningLines=wins,symbol=sym,symbolsByLine=byLine,_jackpot=jackpot}
      s.result=result
      s._witchTorchPending=nil
      local queued=K.witch_torch.queue(s,result,40+out.count) and true or false
      local mismatch=queued~=(hit and not jackpot)
      if hit then out.won=out.won+1 end
      if jackpot then out.jackpot=out.jackpot+1 end
      if queued then
        local mask=assert(s._witchTorchPending.protectedCells)
        local expected={}
        out.queued=out.queued+1
        local n=0
        for _,id in ipairs(wins)do
          for _,p in ipairs(lines[id])do expected[p[1]..":"..p[2]]=true end
        end
        for row=1,3 do
          for col=1,3 do
            local id=row..":"..col
            if grid[row][col]=="Joker" then expected[id]=true end
            if (mask[id] and true or false)~=(expected[id] and true or false) then mismatch=true end
            if mask[id] then n=n+1 end
          end
        end
        local label=tostring(n)
        out.mask[label]=(out.mask[label] or 0)+1
      end
      if mismatch then
        out.failures=out.failures+1
        if #out.examples<5 then out.examples[#out.examples+1]={code=gridString(grid),queued=queued,hit=hit,jackpot=jackpot}end
      end
    end
    local function visit(i,n)
      if i==10 then run();return end
      local row,col=grid[math.ceil(i/3)],(i-1)%3+1
      row[col]="Joker";visit(i+1,n)
      for j=1,math.min(6,n+1)do
        row[col]=ordinary[j];visit(i+1,math.max(n,j))
      end
    end
    visit(1,0)
    return out
  end)
end
end
