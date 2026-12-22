-- The journal contains decisions, visible control IDs and play receipts.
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
function W.status(task,force)
   local now=W.time()
   W.task=task
   if not force and W.recent and now<W.recent+2 then return end
   W.recent=now
   local encounter=""
   if W.wave>=100 and W.wave%50==0 then encounter=" Gatekeeper"
   elseif W.wave>0 and W.wave%10==0 then encounter=" Boss"
   elseif W.wave%10==5 then encounter=" Judgement"end
   W.file("progress.txt",("W%d%s | HP %s | %s | %d actions | %ds%s"):format(
        W.wave,encounter,tostring(W.hp or "-"),task,W.accepted,now,W.line and " | "..W.line or ""))
end
-- Only name a purchase or promotion once the game has confirmed it.
local lastSingle
function W.progress(p,r)
   local name,info=p.name,p.info
   local function label(kind,id)
      return W.labels and W.labels[kind][id]or tostring(id)
   end
   local line
   if name=="menu_favorite_pick"or name=="menu_favorite_on"then
      line="Rate-up "..r.slot.." | "..r.key
   elseif name=="menu_stand"then
      line="Reserved "..label("stone",r.id).." | "..r.reserved.." Originite"
   elseif name=="stone"then line="Activated "..label("stone",r.id)
   elseif name=="core_select"then line="Equipped "..label("core",info.choice.id)
   elseif name=="core_discard"then line="Removed "..label("core",r.id)
   elseif name=="shop_buy"then
      line=("Bought %s Lv%d | %d Essence left"):format(label("item",r.id),r.level,r.essence)
   elseif name=="promote"then line="Promoted to "..Expedition.book.forms[r.form].name
   elseif name=="awaken"then line="Awakening "..r.stage.." | "..label("awakening",r.choice)
   elseif name=="door"then line="Door "..info.depth.." | "..r.reward
   elseif name=="absorb_lock"then
      line=(r.skipped and "No lock control for unit "or r.locked and "Protected unit "or "Released unit ")..r.id
   elseif name=="intake"then
      local who=info.receiverName.." #"..r.id
      if info.effect=="convert"then
         local now=W.time()
         if lastSingle and lastSingle.id==r.id and lastSingle.why==r.singleReason
            and now-lastSingle.at<3 then return end
         lastSingle={id=r.id,why=r.singleReason,at=now}
         local why=r.singleReason
         local cost=r.lockEstimate
         if cost then
            why=why..(" | %d donors, %d new locks, %d expected releases"):format(
               cost.donors,cost.locks,cost.releases)
         end
         return W.status(("Single | %s Lv%d | %s"):format(who,r.level,why),true)
      end
      for _,m in ipairs(r.marks)do
         if m.id==info.signature then
            local change=info.removed and "replaced "..label("imprint",info.removed)or info.effect
            line=("%s | %s Lv%d | %s"):format(who,label("imprint",m.id),m.level,change)
         end
      end
   elseif name=="bulk_intake"then
      line=("Held absorb | %d conversions | Lv%d | %s #%d"):format(r.taken,r.level,info.preview.receiverName,r.id)
   end
   if line then W.status(line,true)end
end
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
local function explain(err)
   local msg=tostring(err):gsub("\\","/"):gsub("[A-Za-z]:/[^\n]-/([^/\n]+%.lua:)","%1")
   return (msg:match("^[^\n]+")or "Unknown error"):sub(1,280)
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
                detail=explain(message or err),closing=explain(err)}),"wb")
      end)
   end
   love.event.quit()
end
function W.failed(err)
   if W.blocked then pcall(W.blocked)end
   W.finish("blocked",explain(err))
end
function W.traceState(label,info)
   if W.trace then W.file("trace.jsonl",W.json({frame=W.frame,wave=W.wave,label=label,info=info}))end
end
do
local ok,err=pcall(W.record,"boot",{build=W.build,waves=W.waves,inspect=W.inspect,trace=W.trace,
                                     pointer=W.pointer,bulk=W.bulk,resume=W.resume})
if not ok then W.bootError=err end
end
