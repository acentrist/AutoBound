-- A visible loss can return a preview. The fixture explicitly hands it to the
-- slot before an ordinary or reverse Nudge. Two controls omit or misdirect it.
do
suites.nudge_preview=function()
  return inMachine("nudge",function(set)
    local modes={"down","up","candle","wrong","absent","off","stone","alreadyWon","cycle","rebound","reboundUp","doubleCandle"}
    return map(modes,function(mode)
      local out={n=128,previews=0,again=0,cols={},wild=0,started=0,hits=0,caught=0,seconds=0,followed=0,
                 doubleHits=0,rebound=0,reentrant=0,firsts={},extras={},traces={}}
      for i=1,out.n do
        local axis=mode=="rebound" or mode=="reboundUp" or mode=="doubleCandle"
        local ids=mode=="off"and {} or {"33"}
        if mode=="candle" or mode=="doubleCandle" then ids[#ids+1]="39" end
        if axis then ids[#ids+1]="35" end
        if mode=="up" or mode=="reboundUp"then ids[#ids+1]="36" end
        if mode=="cycle"then ids[#ids+1]="37"end
        set(ids)
        local s,b,ui=labSlot()
        local c=spinFixture(s,ui,41,1)
        local m=K.prepareSpin(c)
        local code=mode=="alreadyWon"and "WWWAMDHAS" or "WWAAMWHDW"
        forceGrid(m,code)
        spinRun(s,m)
        assert(gridString(s.grid)==code)
        c.grid=s.grid
        if mode=="stone"then c.isStoneSpin=true;s.result.isStoneSpin=true end
        local p=(K.onVisibleSpinLoss(s.result,c)or{}).nudgePreview
        local q=(K.onVisibleSpinLoss(s.result,c)or{}).nudgePreview
        if p then
          out.previews=out.previews+1
          if q and q.symbol==p.symbol and q.col==p.col then out.again=out.again+1 end
          addCount(out.cols,tostring(p.col))
          if p.symbol=="Joker"then out.wild=out.wild+1 end
          if mode~="absent"then s._resonoscopeNudgePreview=copy(p)end
          local col=mode=="wrong"and (p.col%3+1) or p.col
          local dir=(mode=="up" or mode=="reboundUp")and -1 or 1
          local trace={p=copy(p),col=col}
          local follow=false
          local function play(second)
            local x={waveId=41,direction=dir,cycle=mode=="cycle",spentNudge=not second,isReboundAxisFollowup=second}
            s.onNudgeComplete=function(result,won,h)
              local e=h.nudgeEvent
              local incoming=e.newSymbol or "none"
              local rec={incoming=incoming,grid=gridString(s.grid),col=e.ownerCol,won=won,spent=e.spentNudge}
              c.nudgeCol=col;c.nudgeEvent=e;c.grid=s.grid
              c.isReboundAxisFollowup=second
              local a=K.onNudgeComplete(result,c)or{}
              if second then
                out.followed=out.followed+1
                addCount(out.extras,incoming)
                if incoming==p.symbol then out.doubleHits=out.doubleHits+1 end
                if a.reboundNudgeCol then out.reentrant=out.reentrant+1 end
                trace.second=rec
              else
                out.caught=out.caught+1
                addCount(out.firsts,incoming)
                if incoming==p.symbol then out.hits=out.hits+1 end
                if a.reboundNudgeCol==col then out.rebound=out.rebound+1;follow=true end
                trace.first=rec
              end
              s:recordPaidWinningLines(e.newRewardWinningLines)
            end
            if s:nudgeColumn(col,x)then
              if second then out.seconds=out.seconds+1 else out.started=out.started+1 end
              for j=1,25 do s:update(.1)end
            end
          end
          play(false)
          if follow then play(true) end
          if i<=3 then out.traces[#out.traces+1]=trace end
        end
        K.finishSpinModifiers()
      end
      return out
    end)
  end)
end
end

-- Test selection, fill direction and target counting on fixed boards.
-- The mirror sees two scripted draws. All further slot draws remain random.
do
local function blastTrial(set,code,rise,row,idx)
  set({"41","42","43","44","45","46"})
  local s,b,ui=labSlot()
  local c=spinFixture(s,ui,41,1)
  local m=K.prepareSpin(c)
  forceGrid(m,code)
  spinRun(s,m)
  assert(gridString(s.grid)==code)
  c.grid=s.grid
  s:recordPaidWinningLines(s.result.winningLines)
  local draws=0
  local function draw()draws=draws+1;return draws==1 and "D"or "M"end
  local mk=K.oracle_hand_mirror
  local mirror=mk.prepare(41,draw)
  local cached=mk.prepare(41,draw)
  local opt={waveId=41,rise=rise,row=row}
  if idx~=0 then opt.extraCell={row=math.floor((idx-1)/3)+1,col=(idx-1)%3+1}end
  local hit={row=row,extra=idx,rise=rise,draws=draws,mirror={},cached=true}
  for col,sym in pairs(mirror.firstIncomingByCol)do
    if cached.firstIncomingByCol[col]~=sym then hit.cached=false end
    hit.mirror[tostring(col)]=sym
  end
  local planOpt=copy(opt)
  planOpt.firstIncomingByCol=copy(mirror.firstIncomingByCol)
  local plan=M.planBlast(copy(s.grid),"W",function()return "H"end,planOpt)
  if plan then hit.plan=gridString(plan.finalGrid);hit.targets=copy(plan.targetCells)end
  s.onBlastComplete=function(result,won,h)
    local e=h.blastEvent
    hit.event=take(e,"rise removed selectedCount primaryRemoved resolved targetCells")
    hit.cart=K.blast_cart.apply(e,c)
    hit.again=K.blast_cart.apply(e,c)
  end
  hit.ok,hit.reason=s:startBlast("W",opt)
  for i=1,40 do s:update(.1)end
  hit.after=gridString(s.grid)
  hit.available=mk.getState(41).available
  K.finishSpinModifiers()
  hit.spore=K.prepareSpin(spinFixture(s,ui,41,2)).sporeSymbol
  K.finishSpinModifiers()
  return hit
end
suites.mirror_fill=function()
 return inMachine("blast",function(set)
   local scenes={"WWJAMDHSA","WWWHAMMDH","WAWMWAWAW","WJWWAHMWW","AWAHWSWAS","WWAAMWHDW","AAAJWWDWM","JAWASWWAH","WDHWWAWWM"}
   return map(scenes,function(code)
     local group={}
     for _,rise in ipairs({false,true})do
       for r=0,3 do
         for idx=0,10 do
           group[#group+1]=blastTrial(set,code,rise,r~=0 and r or nil,idx)
         end
       end
     end
     return group
   end)
 end)
end
end
