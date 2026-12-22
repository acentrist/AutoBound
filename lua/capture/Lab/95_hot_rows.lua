-- Exercise each three-symbol row in each position on an otherwise fixed grid.
-- Each row blast is armed and validated through both the selector and slot.
do
local function rowMatrix(set,uiFlow,part,index)
  local base={"HMD","SMA","DHS"}
  base[index]=part
  local code=table.concat(base)
  local target=part:match("[^J]") or "W"
  set({"41","45"})
  local s,b,ui=labSlot()
  local c=spinFixture(s,ui,41,1)
  local m=K.prepareSpin(c)
  forceGrid(m,code);spinRun(s,m)
  c.grid=s.grid
  assert(gridString(s.grid)==code)
  K.hot_chili.setArmed(true,41)
  local entry={armed=K.hot_chili.isArmed(41),allowed=M.blastableRow(s.grid,index) and true or false}
  entry.select=uiFlow.arm(ui,s.grid,{waveId=41,row=true}) and true or false
  entry.marked=ui._blastAim and ui._blastAim.eligibleRows[index] or false
  s.onBlastComplete=function(v,ok,event)
    local t=event.blastEvent
    entry.removed=t.removed
    entry.selected=t.selectedCount
    entry.resolved=t.resolved
    for col=1,3 do
      if part:sub(col,col)=="J"then assert(not t.targetCells[index..":"..col]) end
    end
  end
  -- One requested symbol matches, one conflicts and the last is absent.
  local requested
  if index==1 then requested=target elseif index==2 then requested=target=="W" and "A" or "W" end
  entry.passed=requested
  entry.started,entry.reason=s:startBlast(requested,{waveId=41,row=index})
  if entry.started then for i=1,40 do s:update(.1)end end
  K.finishSpinModifiers()
  local n=K.prepareSpin(spinFixture(s,ui,41,2))
  entry.spore=n.sporeSymbol
  K.finishSpinModifiers()
  return entry
end
suites.hot_rows=function()
  return inMachine("blast",function(set)
    local flow=module("ui.flow").blast_assist
    local out={}
    for a in ("WASMDHJ"):gmatch(".")do
      for b in ("WASMDHJ"):gmatch(".")do
        for c in ("WASMDHJ"):gmatch(".")do
          local key=a..b..c
          out[key]=seq(1,3,function(j)return rowMatrix(set,flow,key,j)end)
        end
      end
    end
    return out
  end)
end
end
