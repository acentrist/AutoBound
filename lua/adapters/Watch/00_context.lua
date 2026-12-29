-- In-memory observations, pacing and English console messages.
local W=Watch
-- 1 uses native controls. A nil target runs until the next draw is due.
W.fast=W.speed~=1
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
-- Sample only when a console line is due. A recruit can keep fighting after
-- losing its roster slot. Settlement also clears the entire actor list.
local overtime,quietSeconds,minimumChange=420,300,0.0001
local baseline
local function battleProgress()
   local b=W.b
   if not W.inBattle or W.manual or not b or b.mode~="battle"or b.gameOver then
      baseline=nil
      return ""
   end
   local followers,count,hp,capacity=0,0,0,0
   local recruiterAlive=false
   for _,u in ipairs(b.allies or {})do
      if u.alive and (u.hp or 0)>0 then
         if u.isShadowMinion then followers=followers+1
         elseif W.recruiterSlot and u.rosterIndex==W.recruiterSlot then recruiterAlive=true end
      end
   end
   local fractions,known={},true
   local bosses,boss=0,nil
   for _,e in ipairs(b.enemies or {})do
      -- A temporary soul shares the body's damage. Count the body once.
      if not e.isSoulSplit and (e.hp or 0)>0 then
         count=count+1
         if e.isBoss then bosses,boss=bosses+1,e end
         if (e.maxhp or 0)>0 and e.maxhp<math.huge and e.hp<math.huge then
            hp,capacity=hp+e.hp,capacity+e.maxhp
            fractions[e]=e.hp/e.maxhp
         else known=false end
      end
   end
   local line=(" | followers %d | enemies %d"):format(followers,count)
   if not known or count==0 or capacity>=math.huge or hp>=math.huge then
      baseline=nil
      return line
   end
   line=line..(" | enemy HP %.3f%%"):format(hp/capacity*100)
   if bosses==1 then
      line=line..(" | boss HP %.3f%%"):format(fractions[boss]*100)
      if boss.kind then line=line.." ("..tostring(boss.kind)..")"end
      line=line..(" | boss Blind %.2fs"):format(math.max(0,boss.blindT or 0))
      if W.recruiterSlot then line=line..(recruiterAlive and " | recruiter alive"or " | recruiter down")end
      -- Grimwolf's summons change the combined percentage even when
      -- the boss has stopped taking damage. Track that actor separately.
      count,fractions=1,{[boss]=fractions[boss]}
   end
   -- Damage ramps up for the first ~416 battle seconds. Compare each
   -- tracked actor with its own fraction at the start of the window.
   local seconds=b._waveTimeAcc or 0
   if followers>0 or seconds<overtime then
      baseline=nil
      return line
   end
   if baseline then
      for e,fraction in pairs(fractions)do
         local prior=baseline.fractions[e]
         if not prior or math.abs(fraction-prior)>=minimumChange then baseline=nil;break end
      end
   end
   if not baseline or baseline.count~=count or seconds<baseline.since or baseline.wave~=W.wave then
      baseline={wave=W.wave,since=seconds,count=count,fractions=fractions}
   elseif seconds-baseline.since>=quietSeconds then
      line=line.." | Possible stall: no followers and little HP change. Press F8 to take control."
   end
   return line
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
        W.wave,encounter,tostring(W.hp or "-"),task..battleProgress(),W.accepted,W.accepted==1 and ""or "s",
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
