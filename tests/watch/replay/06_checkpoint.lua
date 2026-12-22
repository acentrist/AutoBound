-- Journal a game-created private slot. Keep numeric keys (including
-- sparse upgrade and inventory indices) distinct from string keys.
do
local function pack(x,seen)
   if type(x)~="table"then return x end
   assert(not seen[x],"Cycle in private slot")
   seen[x]=true
   local t={}
   for k,v in pairs(x)do
      local key
      if type(k)=="number"then
         assert(k%1==0 and math.abs(k)<2^53,"Non-integral snapshot index")
         key="#"..("%.0f"):format(k)
      else
         assert(type(k)=="string","Unexpected snapshot field")
         key=k:sub(1,1)=="#"and "#"..k or k
      end
      t[key]=pack(v,seen)
   end
   seen[x]=nil
   return t
end
local previous
function W.storeCheckpoint(slot,state)
   W.check()
   assert(W.isolated and not W.pending and not W.inBattle and W.closed>0 and W.hp>0
      and type(slot)=="table"and next(slot)and type(state)=="table","Unsafe checkpoint")
   local out={schema=1,build=W.build,stage=1,endless=true,machine="nudge",after=W.closed,
              hp=W.hp,state=state,slot=pack(slot,{})}
   local text=W.json(out)
   local bytes=text.."\n"
   local digest=love.data.encode("string","hex",love.data.hash("sha256",bytes))
   local name="checkpoint-"..W.closed..".json"
   local dest=W.root..name
   W.file(name..".tmp",text,"wb")
   assert(os.rename(dest..".tmp",dest),"Cannot commit private slot")
   -- A partial write or an interrupted journal entry leaves the older
   -- checkpoint in place. Only retire a file written by this process.
   W.record("checkpoint",{after=W.closed,hp=W.hp,bytes=#bytes,sha256=digest})
   if previous and previous~=dest then os.remove(previous)end
   previous=dest
end
end
