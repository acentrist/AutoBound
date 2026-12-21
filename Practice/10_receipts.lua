-- The transaction ID is scoped to this process. No resume or implicit retry.
-- Write and close a request before calling an action that may consume resources.
do
function Run.issue(kind,proposal,send,observe,limit)
   assert(not Run.pending and not Run.finished,"Unsettled action")
   local tx={id=Run.data.actions+1,kind=kind,request=proposal,start=Run.step,
             deadline=Run.step+(limit or 240),observe=observe}
   Run.data.actions=tx.id
   Run.record("request",{id=tx.id,kind=kind,wave=Run.wave,proposal=proposal})
   Run.pending=tx
   tx.result=send()
end
function Run.poll()
   local tx=Run.pending
   if not tx then return false end
   local state,receipt=tx.observe(tx.result,Run.step-tx.start)
   if not state and Run.step<tx.deadline then return true end
   if state~="accepted"and state~="stale"then
      local snap=Run.quick and Run.quick()or {}
      Run.record("unresolved",{id=tx.id,kind=tx.kind,receipt=receipt or {},reason=state or "deadline",state=snap})
      error("Check "..tx.kind.." transaction "..tx.id.." before continuing")
   end
   Run.record(state,{id=tx.id,kind=tx.kind,wave=Run.wave,receipt=receipt or {}})
   Run.pending=nil
   if state=="stale"then
      Run.stale=(Run.stale or 0)+1
      assert(Run.stale<3,"Repeated stale observation")
   else Run.stale=0 end
   return false
end
function Run.unchanged(offer,read,send)
   if json(read())~=json(offer)then return false end
   return true,send()
end
-- Restore synchronous replacements even when the native handler rejects.
function Run.bound(bindings,call)
   local saved={}
   for _,e in ipairs(bindings)do
      assert(type(e[1])=="table" and type(e[2])=="string","Invalid binding")
   end
   for i,e in ipairs(bindings)do
      saved[i]={e[1],e[2],rawget(e[1],e[2])}
      rawset(e[1],e[2],e[3])
   end
   local ok,val=pcall(call)
   for i=#saved,1,-1 do
      local e=saved[i]
      rawset(e[1],e[2],e[3])
   end
   if not ok then error(val)end
   return val
end
end
