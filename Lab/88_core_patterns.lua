-- One fresh wave index per canonical pattern releases the per-wave guards.
-- Uniform pattern frequencies are coverage counts, never board probabilities.
suites.extra_patterns=function()
 return withCores(function(set)
  set({"20","22","08"})
  local s,b,ui=labSlot()
  local lines=s:getWinningLinesDefinition()
  local ctx=spinFixture(s,ui,41,1)
  local grid={{},{},{}}
  ctx.grid=grid;s.grid=grid
  local out={n=0,won=0,wild=0,anvil=0,mirror=0,mismatches={},examples={},hist={}}
  local function check(k,exp,act)
    if exp~=act then
      out.mismatches[k]=(out.mismatches[k] or 0)+1
      if not out.examples[k]then out.examples[k]={} end
      if #out.examples[k]<6 then
        out.examples[k][#out.examples[k]+1]={board=gridString(grid),expected=exp,actual=act}
      end
    end
  end
  local function run()
    local wins,sym,byLine=s:evaluateGrid(grid)
    local result={checked=true,won=#wins>0,winningLines=wins,symbol=sym,symbolsByLine=byLine}
    s.result=result
    out.n=out.n+1
    ctx.waveId=40+out.n;ctx.spinKey=tostring(ctx.waveId)..":1"
    local expected,counts={},{}
    local max=0
    for _,row in ipairs(grid)do
      for _,x in ipairs(row)do
        counts[x]=(counts[x] or 0)+1
        if x~="Joker" then max=math.max(max,counts[x]) end
      end
    end
    local anvil
    for _,id in ipairs(wins)do
      local x=byLine[id]
      if not anvil and x~="Joker"and counts[x]>=4 then anvil=x end
      for _,c in ipairs(lines[id])do
        if grid[c[1]][c[2]]=="Joker"then expected[#expected+1]=x;break end
      end
    end
    if #wins>0 then out.won=out.won+1 end
    K.applyWinPostEvaluate(result,ctx)
    local effects=K.onSpinResult(result,ctx)
    local got={};local actual
    for _,x in ipairs(result._coreExtraSpawns or {})do
      if x.sourceKey=="Wildcard"then got[#got+1]=x.sym
      elseif x.sourceKey=="ResonantAnvil" then actual=x.sym;out.anvil=out.anvil+1 end
    end
    out.wild=out.wild+#got
    local essence=(effects and effects.essence or 0)
    out.mirror=out.mirror+essence
    check("wild",table.concat(expected,","),table.concat(got,","))
    check("anvil",anvil or "-",actual or "-")
    check("mirror",#wins==0 and max>=4 and 1 or 0,essence)
    local k=tostring(#got)
    out.hist[k]=(out.hist[k] or 0)+1
  end
  local function visit(cell,n)
    if cell==10 then run();return end
    local row=grid[math.ceil(cell/3)]
    local col=(cell-1)%3+1
    row[col]="Joker";visit(cell+1,n)
    for i=1,math.min(6,n+1)do
      row[col]=ordinary[i]
      visit(cell+1,math.max(n,i))
    end
  end
  visit(1,0)
  return out
 end)
end
