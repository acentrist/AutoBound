suites.upgrade_tree=function()
 local up=module("ui.upgrade")
 local gates={}
 for name,rule in pairs(up.SECTION_REWARDS)do
  local t=copy(rule)
  gates[name]=t
 end
 return {sections=copy(up.SECTION_TITLE_IDS),requirements=gates,unlocks=copy(up._unlockNodeFor)}
end
suites.quest_room=function()
 local out={}
 local function sample(q,cap,n)
   local ctx={unitCap=cap,roster={}}
   for i=1,n do ctx.roster[i]={grade="normal",rank=1,imprints={}}end
   local room=Q.rosterRoom(q,ctx)
   return room==math.huge and "unlimited" or room
 end
 for _,q in pairs(Q.definitions)do
   out[q.id]={event=q.event,rooms=seq(0,10,function(n)
     return seq(0,10,function(cap)return sample(q,cap,n)end)
   end)}
 end
 return out
end
