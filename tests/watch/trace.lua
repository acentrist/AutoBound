-- Take a compact snapshot at the failing frame, before releasing a drag.
local function diagnostic()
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
   return report
end

-- Snapshot immediately. Later game actions can mutate tables in place.
local events,lines={},{}
local failure,result
function W.record(kind,data)
   local i=#events+1
   events[i]=W.json({n=i,t=W.time(),frame=W.frame,wave=W.wave,kind=kind,hp=W.hp,data=data})
end
function W.output(text)
   if text~=""then lines[#lines+1]=text end
end
-- F8 can interrupt the frame between dispatch and confirmation. Keep the
-- cancelled request distinct from a completed purchase.
local pause=W.pause
function W.pause(reason)
   local pending=W.pending
   pause(reason)
   assert(W.manual and not W.pending)
   W.record("manual",{action=pending and pending.id,name=pending and pending.name})
end
local finish=W.finish
function W.finish(reason,message)
   if W.done then return end
   if reason=="blocked"then failure=W.json(diagnostic())end
   finish(reason,message)
   result={reason=reason,detail=message,closed=W.closed,accepted=W.accepted,
           pending=W.pending and W.pending.name,muted=W.muted}
   W.record("end",result)
end
function afterTestDraw()return W.done end
function readTrace()
   assert(result,"Missing terminal event")
   return '{"events":['..table.concat(events,",")..'],"result":'..W.json(result)..
          ',"progress":'..W.json(table.concat(lines,"\n"))..',"failure":'..(failure or "null")..'}'
end
W.record("boot",{build=W.build,waves=W.waves})
