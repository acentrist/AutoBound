-- The journal contains decisions, visible control IDs and play receipts.
W.root=assert(require("lovely").mod_dir).."/"
W.serial=0
-- Keep the writer open for the whole session. On Windows a reader
-- denying write sharing must never slip between two journal entries.
do
local streams={}
local fault
local function append(name,text)
   local f=streams[name]
   if not f then
      f=assert(io.open(W.root..name,"ab"))
      streams[name]=f
   end
   assert(f:write(text,"\n"))
   assert(f:flush())
end
function W.file(name,data,mode)
   if not mode and (name=="watch.jsonl"or name=="progress.txt")then
      assert(not fault,"Recording stopped for "..tostring(fault))
      local ok,err=pcall(append,name,data)
      if not ok then
         fault=name
         error("Cannot record "..name.." / "..tostring(err))
      end
      return
   end
   local f=assert(io.open(W.root..name,mode or "ab"))
   local written,why=f:write(data,"\n")
   local closed,err=f:close()
   assert(written,why);assert(closed,err)
end
function W.closeStreams()
   for name,f in pairs(streams)do
      local ok,closed=pcall(f.close,f)
      if not ok or not closed then fault=fault or name end
      streams[name]=nil
   end
   assert(not fault,"Recording stopped for "..tostring(fault))
end
end
function W.record(kind,data)
   W.file("watch.jsonl",W.json({n=W.serial+1,t=W.time(),frame=W.frame,wave=W.wave,
                                kind=kind,hp=W.hp,data=data or {}}))
   W.serial=W.serial+1
end
function W.output(line)W.file("progress.txt",line)end
local function finish(reason,message)
   if W.release then W.release()end
   local result={reason=reason,detail=message,closed=W.closed,accepted=W.accepted,
                 pending=W.pending and W.pending.name,muted=W.muted,isolated=W.isolated or false,
                 pointer=W.pointerStats}
   W.record("end",result)
   W.status(reason..(message and " - "..message or ""),true)
   W.closeStreams()
   W.file("result.tmp",W.json(result),"wb")
   assert(os.rename(W.root.."result.tmp",W.root.."result.json"))
end
function W.finish(reason,message)
   if W.done then return end
   W.done=true
   local ok,err=pcall(finish,reason,message)
   if not ok then
      -- Never resend the pending action or certify a damaged journal.
      -- Quit even if the disk cannot accept a diagnostic file.
      pcall(W.closeStreams)
      pcall(function()
         W.file("interrupted.json",W.json({reason=reason,wave=W.wave,pending=W.pending and W.pending.name,
                detail=W.explain(message or err),closing=W.explain(err)}),"wb")
      end)
   end
   love.event.quit()
end
function W.failed(err)
   if W.blocked then pcall(W.blocked)end
   W.finish("blocked",W.explain(err))
end
do
local ok,err=pcall(W.record,"boot",{build=W.build,waves=W.waves,inspect=W.inspect,trace=W.trace,
                                     pointer=W.pointer,controls=W.controls,absorption=W.absorption,resume=W.resume})
if not ok then W.bootError=err end
end
