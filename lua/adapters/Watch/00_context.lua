-- In-memory observations, pacing and English console messages.
local W=Watch
W.frame,W.closed,W.wave,W.accepted=0,0,0,0
W.start=love.timer.getTime()
W.muted={}
function W.time()return love.timer.getTime()-W.start end
-- UI readiness uses simulated seconds. Timeouts and progress always use wall time.
function W.clock()return W.simTime or W.time()end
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
      assert(x==x and math.abs(x)<math.huge,"Invalid observation number")
      return ("%.17g"):format(x)
   end
   assert(t=="table"and not seen[x],"Invalid observation data")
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
      assert(type(k)=="string","Observation object key")
      out[i]=quote(k)..":"..encode(x[k],seen)
   end
   seen[x]=nil
   return "{"..table.concat(out,",").."}"
end
function W.json(x)return encode(x,{})end
function W.wait(label,deadline)
   -- A long payout or reveal must not consume the next screen's wait.
   if W.waitLabel~=label or not W.waitSince then
      W.waitLabel=label
      W.waitSince=W.time()
   end
   W.status(label)
   assert(W.time()-W.waitSince<=(deadline or 18),"Waiting for "..label)
   return true
end
function W.enter(tag)
   if not W.waitSince then W.waitSince=W.time()end
   W.stage=tag
end
function W.present(label)
   W.enter(label)
   W.status(label)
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
   W.output(("W%d%s | HP %s | %s | %d action%s | %ds%s"):format(
        W.wave,encounter,tostring(W.hp or "-"),task,W.accepted,W.accepted==1 and ""or "s",
        now,W.line and " | "..W.line or ""))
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
   elseif name=="nudge"and r.unused then line="Nudge still available | Skipping for this wave"
   elseif name=="absorb_drag"and r.returned then
      line="Returned donor #"..r.victim.." | Separating "..info.receiverName.." #"..r.receiver
   elseif name=="intake"then
      local who=info.receiverName.." #"..r.id
      if info.effect=="convert"then
         local now=W.time()
         if lastSingle and lastSingle.id==r.id and now-lastSingle.at<3 then return end
         lastSingle={id=r.id,at=now}
         return W.status(("Converted | %s Lv%d"):format(who,r.level),true)
      end
      for _,m in ipairs(r.marks)do
         if m.id==info.signature then
            local change=info.removed and "replaced "..label("imprint",info.removed)or info.effect
            line=("%s | %s Lv%d | %s"):format(who,label("imprint",m.id),m.level,change)
         end
      end
   end
   if line then W.status(line,true)end
end
function W.explain(err)
   local msg=tostring(err):gsub("\\","/"):gsub("[A-Za-z]:/[^\n]-/([^/\n]+%.lua:)","%1")
   msg=msg:gsub('^%[lovely autobound_watch "watch%.lua"%]:%d+: ', '')
   return (msg:match("^[^\n]+")or "Unknown error"):sub(1,280)
end
