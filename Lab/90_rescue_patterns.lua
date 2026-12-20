-- Exhaust the losing boards up to relabeling of six ordinary symbols.
-- Use the game's board evaluator for each achievable geometry. No incoming
-- symbol is assumed for the Magic Lamp lower bound.
do
 local function change(t,k)
   t[k]=(t[k]or 0)+1
 end
 local function asGrid(g)
   local x={{},{},{}}
   for i=1,3 do for j=1,3 do x[i][j]=g[i][j]end end
   return x
 end
 suites.rescue_patterns=function()
  return withCores(function(set)
    set({"24"})
    local s,b,ui=labSlot()
    local ctx=spinFixture(s,ui,41,1)
    local lines=s:getWinningLinesDefinition()
    local out={losses=0,examples={},mismatches={},shapes={},hits={},lamp={},direction={}}
    local grid={{},{},{}}
    local function check(tag,act,exp)
      if exp~=act then
        change(out.mismatches,tag)
        local cases=out.examples[tag]or{};out.examples[tag]=cases
        if #cases<8 then cases[#cases+1]={code=gridString(grid),actual=act,expected=exp} end
      end
    end
    local function win(g)return #s:evaluateGrid(g)>0 end
    local function inspect(used,jokers)
      if win(grid)then return end
      out.losses=out.losses+1
      local counts={};local shape={}
      for i=1,3 do for j=1,3 do change(counts,grid[i][j])end end
      for i=1,used do shape[i]=counts[ordinary[i]] end
      table.sort(shape)
      local name=jokers..":"..table.concat(shape,",")
      local totals=out.shapes[name] or {counts=shape,wild=jokers,hits={},n=0}
      out.shapes[name]=totals;totals.n=totals.n+1
      local flags={}
      local function tag(k)flags[k]=true end
      -- A freely chosen 2x2 rotation, center swap or first-reel copy.
      for i=1,2 do
        for j=1,2 do
          local p=K.trickster_cube.plan(grid,i,j)
          if win(p.finalGrid)then tag("cube") end
        end
      end
      for i=1,3 do for j=1,3 do
        if i~=2 or j~=2 then
          local g=asGrid(grid)
          g[i][j],g[2][2]=g[2][2],g[i][j]
          if win(g)then tag("fang")end
        end
      end end
      local twin=asGrid(grid)
      for i=1,3 do
        twin[i][3]=grid[i][1]
        if grid[1][i]==grid[3][i]then tag("copycap")end
      end
      if win(twin)then tag("cherries") end
      local choices=K.getLuckyNailCandidates(grid) or {}
      local expected={}
      for row=1,3 do
        local cells=grid[row]
        for col=1,3 do
          local a=cells[col%3+1]
          if a~="Joker"and a==cells[(col+1)%3+1]and a~=cells[col]then
            expected[#expected+1]=row.."/"..col.."/"..a
          end
        end
      end
      local got={}
      for i,c in ipairs(choices)do got[i]=c.lineId.."/"..c.rerollCol.."/"..c.symbol end
      check("nail",table.concat(got," "),table.concat(expected," "))
      if #got>0 then tag("nailChoice")end
      local best=0
      local withCandle=0
      local bound={}
      for j=1,3 do
        bound[j]={}
        for _,dir in ipairs({1,-1})do
          local plan=M.planNudge(grid,j,function()return "W"end,{direction=dir,cycle=false})
          local g=plan.finalGrid
          local free=dir==1 and 1 or 3
          local guaranteed=0
          for _,id in ipairs(s:evaluateGrid(g))do
            local dependent=false
            for _,xy in ipairs(lines[id])do
              if xy[1]==free and xy[2]==j then dependent=true end
            end
            if not dependent then guaranteed=guaranteed+1 end
          end
          bound[j][dir]=guaranteed
          best=math.max(guaranteed,best)
          if guaranteed>0 then tag(dir==1 and "down" or "up")end
          g[free][j]="Joker"
          if win(g)then
            tag(dir==1 and "downWithJoker" or "upWithJoker")
            if dir==1 then withCandle=withCandle+1 end
          end
          if win(M.planNudge(grid,j,function()return "W"end,{direction=dir,cycle=true}).finalGrid)then
            tag(dir==1 and "cycleDown" or "cycleUp")
          end
        end
      end
      ctx.grid=grid;s.grid=grid
      local lamp=K.magic_lamp.find(grid,ctx)
      change(out.lamp,tostring(best))
      if lamp then
        tag("lamp")
        change(out.direction,tostring(lamp.direction))
        check("lampActual",lamp.guaranteedCount,bound[lamp.col][lamp.direction])
      end
      check("lampBest",lamp and lamp.guaranteedCount or 0,best)
      tag("candleColumns"..withCandle)
      if flags.cycleDown or flags.cycleUp then tag("cycleEither")end
      if flags.lamp or flags.fang then tag("lampOrFang")end
      if flags.cube or flags.fang then tag("cubeOrFang")end
      if flags.lamp or flags.fang or flags.cube then tag("lampFangCube")end
      if flags.lamp or flags.fang or flags.cube or flags.copycap or flags.cherries then tag("anyFixed")end
      for k in pairs(flags)do change(out.hits,k);change(totals.hits,k)end
    end
    local function visit(i,n,jokers)
      if i==10 then inspect(n,jokers);return end
      local row=grid[math.ceil(i/3)]
      local col=(i-1)%3+1
      row[col]="Joker";visit(i+1,n,jokers+1)
      for j=1,math.min(6,n+1)do
        row[col]=ordinary[j]
        visit(i+1,math.max(j,n),jokers)
      end
    end
    visit(1,0,0)
    return out
  end)
 end
end
