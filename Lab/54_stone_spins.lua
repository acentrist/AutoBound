-- Record which core keys are locked in each stone phase. The isolated result
-- case represents a retained payout after the active overlay has been removed.
do
 local function locks(s,ui)
   local row={active=T.isActive(ui),block=T.blocksAssists(s,ui),lock=T.locksCores(s,ui),
              beside=T.locksBesideCores(s,ui),suppressed=T.suppressesCores(),unlocked={}}
   for _,id in ipairs(K.getIds()) do
     if not T.locksCore(K.getById(id).key,s,ui) then
       row.unlocked[#row.unlocked+1]=id
     end
   end
   table.sort(row.unlocked)
   return row
 end
 suites.stone_locks=function()
  return withQuests(function()
    local out={}
    for _,d in ipairs(T.getAll()) do
      local s,b,ui=labSlot()
      b.wave.id=41
      local r={before=locks(s,ui)};out[d.id]=r
      assert(T.activateSandbox(d.key,ui,b,s))
      local a=assert(ui._stoneActivated)
      r.incoming=take(a,"active phase stoneKey t fadeInDur fadeOutDur")
      r.overlay=locks(s,ui)
      T.armSpin(s,a,41)
      r.armed=locks(s,ui)
      r.flags=take(s,"forceWinOnce stoneSpinOnce stoneWinLinesOnce stoneSpinWave")
      r.pending=s.stonePackOnce.key
      s:startSpin()
      r.spinning=locks(s,ui)
      for i=1,35 do s:update(.1) end
      assert(T.isSpin(s.result))
      r.result=s.result.stonePack.key
      r.finished=T.finishSpin(ui,s.result)
      r.outgoing=take(ui._stoneActivated,"active phase stoneKey t")
      r.overlayEnd=locks(s,ui)
      ui._stoneActivated=nil
      r.resultOnly=locks(s,ui)
      s.result=nil
      r.cleared=locks(s,ui)
      local s2,b2,u2=labSlot()
      T.restoreRun(u2,b2,{version=2,bought={key=d.key,index=1}})
      r.bought={before=T.readyCount(u2),allowed=T.canActivate(u2,b2,s2) and true or false}
      r.bought.activated=T.activate(u2,b2,s2,d,1) and true or false
      r.bought.after=T.readyCount(u2)
      r.bought.key=u2._stoneActivated and u2._stoneActivated.stoneKey
    end
    return out
  end)
 end
 local function counter(t,k,n)
   k=tostring(k)
   t[k]=(t[k] or 0)+(n or 1)
 end
 suites.stone_spins=function()
  return withQuests(function()
    local out={}
    for _,d in ipairs(T.getAll()) do
      local r={trials=100,wins=0,jackpots=0,lines={},draws={},symbols={},grades={},picks=0,targets={},candidateGrades={}}
      out[d.id]=r
      for i=1,r.trials do
        local s,b,ui=labSlot()
        b.wave.id=41
        assert(T.activateSandbox(d.key,ui,b,s),d.key.." at "..i)
        T.armSpin(s,ui._stoneActivated,41)
        s:startSpin()
        for j=1,35 do s:update(.1)end
        local result=s.result
        assert(T.isSpin(result) and result.stonePack.key==d.key)
        if result.won then r.wins=r.wins+1 end
        if result._jackpot then r.jackpots=r.jackpots+1 end
        counter(r.lines,#result.winningLines)
        -- Call every winning line once with one requested summon. The callback
        -- only records the payload. Pick stones use a separate query.
        local function emit(sym,n,opts)
          assert(n==1 and (opts.grade or sym=="Joker"),d.key.." qty "..tostring(n).." sym "..tostring(sym))
          local grade=opts.grade or "special"
          counter(r.symbols,sym)
          counter(r.grades,grade)
          counter(r.targets,opts.stoneRankTarget or 0)
        end
        for _,id in ipairs(result.winningLines) do
          local sym=assert(result.symbolsByLine[id])
          counter(r.draws,sym)
          if result.stonePack.pick then
            -- Generate candidates without opening a global choice screen.
            local candidates=T.rollPickCandidates(result.stonePack,sym)
            r.picks=r.picks+1
            for _,v in ipairs(candidates)do counter(r.candidateGrades,v.grade) end
          else
            assert(T.spawnPackLine(result,sym,1,{},emit))
          end
        end
        assert(T.finishSpin(ui,result))
      end
      -- Distinguish a request for two units from a claim that the X2 core
      -- can be paid on this spin. Compare ordinary and Joker input symbols.
      r.double={}
      for _,symbol in ipairs({"W","Joker"})do
        local pair={trials=100,symbols={},grades={},distinct=0}
        r.double[symbol]=pair
        if T.makePack(d.key).pick then pair.trials=0 end
        for i=1,pair.trials do
          local result={isStoneSpin=true,stonePack=T.makePack(d.key)}
          local first
          local function emit(sym,n,opts)
            assert(n==1 and (opts.grade or sym=="Joker"),d.key.." qty "..tostring(n).." sym "..tostring(sym))
            local grade=opts.grade or "special"
            counter(pair.symbols,sym)
            counter(pair.grades,grade)
            if first and first~=grade then pair.distinct=pair.distinct+1 end
            first=grade
          end
          assert(T.spawnPackLine(result,symbol,2,{},emit))
        end
      end
    end
    return out
  end)
 end
end
