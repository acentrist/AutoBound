-- Only pure decisions are in scope. Do not evaluate Lua from a journal.
do
local P,C=Expedition.policy,Expedition.choices
local V,T=Expedition.vanguard,Expedition.transfer
local strategy=V or P
local function context(v)
   local branches={}
   for _,u in ipairs(v.units)do
      if u.form then
         assert(T.form(u).rank==2,"Invalid class branch")
         branches[u.id]=u.form
      end
   end
   return V.context(v.wave,v.gear,v.pressure,branches)
end
local function roster(v)
   if V then v.context=context(v)end
   return strategy.roster(v)
end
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
   if kind=="start"then
      opts=assert(p.options)
      assert((V~=nil)==(p.policy=="vanguard"or p.policy=="vanguardpivot"or p.policy=="endurance"),"Wrong live policy")
   elseif kind=="plan"then
      assert(same(strategy.spin(v,roster(v)),p.choice),"Plan differs")
   elseif kind=="promote"then
      if V then
         local ctx=context(p.field)
         assert(V.promotion(p.before,p.cards,p.field.units,ctx)==p.pos,"Class differs")
         if p.rank==2 then
            assert(r.member.form==ctx.classes[p.before.id],"Unexpected promoted branch")
         else
            assert(T.form(r.member).parent==p.before.form,"Unexpected promoted owner")
         end
      else assert(C.promotion(p.rank,p.cards)==p.pos,"Class differs")end
   elseif kind=="awaken"then assert(P.awaken(p.cards,p.before)==p.pos,"Awakening differs")
   elseif kind=="hire_pick"then
      local pos=V and V.hire(p.cards,p.field.units,context(p.field))or C.hire(p.cards,"W")
      assert(pos==p.pos,"Mercenary differs")
   elseif kind=="omen"then assert(C.omen(p.cards)==p.pos,"Omen differs")
   elseif kind=="door"then
      assert(C.door(p.cards,p.field and p.field.wave-1,p.field and p.field.units)==p.pos,"Door differs")
   elseif kind=="intake"then
      local reserve=p.reason=="reserve"and p.victim.id or nil
      local a=assert(strategy.absorb(v,roster(v),reserve,p.reason=="train"),"Missing donor")
      assert(a.victim==p.victim.id and a.receiver==p.before.id and same(a.imprints,p.order)
             and a.reason==p.reason,"Intake differs")
      local op,index=C.imprint(p.before,p.victim.signature,p.order,p.limit)
      assert(op==p.action and index==p.pos,"Imprint differs")
      if V then
         local predicted=T.apply(p.before,p.victim,op,index)
         assert(predicted.level==r.member.level and same(predicted.imprints,r.member.imprints),
                "Intake yield differs")
      end
   elseif kind=="battle"then
      local t=roster(v)
      assert(not strategy.absorb(v,t,nil,true),"Missing final intake")
      for i,u in ipairs(v.units)do
         local role=t.keep[u.id]or(u.follower and "follower"or"spare")
         assert(p.roles[i].id==u.id and p.roles[i].role==role,"Battle role differs")
      end
   elseif kind=="shop_buy"or kind=="shop_reroll"then
      local a=V and V.shop(opts,v,p.field.units,context(p.field))or C.shop(opts,v)
      assert(same(a,p.action),"Purchase differs")
   elseif kind:match("^core_") and v then
      assert(same(C.core(opts,v),p.action),"Core differs")
   elseif kind=="spin"then
      local a=V and V.arm(v,p.plan,v.usableHammer,v.pendingSeal)or C.arm(v,p.plan)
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
