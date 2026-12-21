-- Only pure decisions are in scope. Do not evaluate Lua from a journal.
do
local P,C=Expedition.policy,Expedition.choices
local opts
local function same(a,b)
   if type(a)~="table"then return a==b end
   if type(b)~="table"then return false end
   for k,value in pairs(a)do if not same(value,b[k])then return false end end
   for k in pairs(b)do if a[k]==nil then return false end end
   return true
end
function practiceCheck(row)
   local kind,p,r=row.kind,row.proposal,row.receipt
   local v=p.input
   if kind=="start"then opts=assert(p.options)
   elseif kind=="plan"then
      assert(same(P.spin(v,P.roster(v)),p.choice),"Plan differs")
   elseif kind=="promote"then assert(C.promotion(p.rank,p.cards)==p.pos,"Class differs")
   elseif kind=="awaken"then assert(P.awaken(p.cards)==p.pos,"Awakening differs")
   elseif kind=="hire_pick"then assert(C.hire(p.cards,"W")==p.pos,"Mercenary differs")
   elseif kind=="omen"then assert(C.omen(p.cards)==p.pos,"Omen differs")
   elseif kind=="door"then assert(C.door(p.cards)==p.pos,"Door differs")
   elseif kind=="intake"then
      local reserve=p.reason=="reserve"and p.victim.id or nil
      local a=assert(P.absorb(v,P.roster(v),reserve,p.reason=="train"),"Missing donor")
      assert(a.victim==p.victim.id and a.receiver==p.before.id and same(a.imprints,p.order)
             and a.reason==p.reason,"Intake differs")
      local op,index=C.imprint(p.before,p.victim.signature,p.order,p.limit)
      assert(op==p.action and index==p.pos,"Imprint differs")
   elseif kind=="battle"then
      local t=P.roster(v)
      assert(not P.absorb(v,t,nil,true),"Missing final intake")
      for i,u in ipairs(v.units)do
         local role=t.keep[u.id]or(u.follower and "follower"or"spare")
         assert(p.roles[i].id==u.id and p.roles[i].role==role,"Battle role differs")
      end
   elseif kind=="shop_buy"or kind=="shop_reroll"then
      assert(same(C.shop(opts,v),p.action),"Purchase differs")
   elseif kind:match("^core_") and v then
      assert(same(C.core(opts,v),p.action),"Core differs")
   elseif kind=="spin"then
      local a=C.arm(v,p.plan)
      local marks=r.armed
      for _,key in ipairs({"hammer","double","crown"})do
         assert(not marks[key]or a[key],"Unplanned core use")
      end
      if marks.ban then
         local ok
         for _,tag in ipairs(a.ban)do if tag==marks.ban then ok=true end end
         assert(ok,"Unplanned ban")
      end
      if r.hammer then
         local expected=Expedition.hammer.plan(r.hammer.strips,p.plan.target)
         for k,value in pairs(expected)do assert(same(value,r.hammer[k]),"Hammer differs")end
      end
   end
end
end
