-- Local, opt-in diagnostics for controls supplied by the preceding draw.
do
-- A small text-only failure record is also useful when tracing is off.
-- Do not copy the save, profile, live objects or graphics into the record.
function W.blocked()
   local p,b=W.pending,W.b
   local report={wave=W.wave,frame=W.frame,task=W.task,phase=phase,stage=W.stage}
   if p then
      report.pending={name=p.name,control=p.control,issued=p.start,delivered=p.up,move=p.move}
      report.unmatched=p.unmatched
   end
   local ok,list,screen=pcall(W.targets)
   if ok then
      report.screen=screen
      local ids={}
      for _,v in ipairs(list)do
         if type(v.id)=="string"and v.id:match("^[%w_]+$")and #v.id<=48 and W.find(v.id,{v})then
            ids[#ids+1]=v.id
         end
      end
      report.controls=ids
   end
   if b then
      report.mode=b.mode
      report.roster=#(b.rosterUnits or {})
      report.arrivals=#(b.rosterSymbols or {})
      report.absorb=not not b.absorbMode
      report.locked=not not uiLocked
      report.coinPopups=not not ui._coinPopupsActive
      report.spinCounters=W.turnCounterWait
      report.nudge=not not ui._nudgeEnabled
      report.lastNudge=ui._nudgeUsedWaveId
      if p and p.name=="nudge"and W.nudgeState then
         report.nudgeBefore=p.nudgeBefore
         report.nudgeAfter=p.nudgeAfter
         report.nudgeTorch=p.torch
         report.nudgeTimeout=W.nudgeState()
      end
      report.selector=ui._manualCoreTargetingKey
      report.deferred=not not ui._deferredCoreSelect
      local h=ui._coreSelect
      if h and h.active then
         report.core={mode=h.mode,confirm=not not h._discardConfirm}
      end
   end
   W.file("blocked.json",W.json(report),"wb")
end
end
