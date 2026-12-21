-- The journal contains only decisions, input coordinates and public play state.
local W=Watch
W.root=assert(require("lovely").mod_dir).."/"
W.frame,W.serial,W.closed,W.wave,W.accepted=0,0,0,0,0
W.start=love.timer.getTime()
W.muted={}
function W.time()return love.timer.getTime()-W.start end
local function quote(s)
   return '"'..s:gsub('[%z\1-\31\\"]',function(c)
      if c=='"'then return '\\"'elseif c=='\\'then return '\\\\'end
      return ('\\u%04x'):format(c:byte())
   end)..'"'
end
local function encode(x,seen)
   local t=type(x)
   if t=="nil"then return "null"end
   if t=="string"then return quote(x)end
   if t=="boolean"then return tostring(x)end
   if t=="number"then
      assert(x==x and math.abs(x)<math.huge,"Invalid journal number")
      return ("%.17g"):format(x)
   end
   assert(t=="table"and not seen[x],"Invalid journal data")
   seen[x]=true
   local keys,out,sequence={},{},true
   for k in pairs(x)do
      if type(k)~="number"or k%1~=0 or k<1 or k>#x then sequence=false end
      keys[#keys+1]=k
   end
   if sequence and #keys==#x and #keys>0 then
      for i,v in ipairs(x)do out[i]=encode(v,seen)end
      seen[x]=nil
      return "["..table.concat(out,",").."]"
   end
   table.sort(keys)
   for i,k in ipairs(keys)do
      assert(type(k)=="string","Journal object key")
      out[i]=quote(k)..":"..encode(x[k],seen)
   end
   seen[x]=nil
   return "{"..table.concat(out,",").."}"
end
function W.json(x)return encode(x,{})end
function W.file(name,data,mode)
   local f=assert(io.open(W.root..name,mode or "ab"))
   assert(f:write(data,"\n"));assert(f:close())
end
function W.record(kind,data)
   W.serial=W.serial+1
   W.file("watch.jsonl",W.json({n=W.serial,t=W.time(),frame=W.frame,wave=W.wave,
                                kind=kind,hp=W.hp,data=data or {}}))
end
function W.status(task,force)
   local now=W.time()
   W.task=task
   if not force and W.recent and now<W.recent+2 then return end
   W.recent=now
   W.file("progress.txt",("W%d | HP %s | %s | %d actions | %ds%s"):format(
        W.wave,tostring(W.hp or "-"),task,W.accepted,now,W.line and " | "..W.line or ""))
end
function W.finish(reason,message)
   if W.done then return end
   W.done=true
   if W.release then W.release()end
   local result={reason=reason,detail=message,closed=W.closed,accepted=W.accepted,
                 pending=W.pending and W.pending.name,muted=W.muted,isolated=W.isolated or false}
   W.record("end",result)
   W.status(reason..(message and " - "..message or ""),true)
   W.file("result.tmp",W.json(result),"wb")
   assert(os.rename(W.root.."result.tmp",W.root.."result.json"))
   love.event.quit()
end
function W.failed(err)
   local msg=tostring(err):gsub("\\","/"):gsub("[A-Za-z]:/[^\n]-/([^/\n]+%.lua:)","%1")
   W.finish("blocked",(msg:match("^[^\n]+")or "Unknown error"):sub(1,280))
end
function W.traceState(label,info)
   if W.trace then W.file("trace.jsonl",W.json({frame=W.frame,wave=W.wave,label=label,info=info}))end
end
W.record("boot",{build=W.build,waves=W.waves,inspect=W.inspect,trace=W.trace})
