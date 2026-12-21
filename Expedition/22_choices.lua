-- Decisions at non-combat prompts. Inputs contain only the current choices.
do
local C={}
Expedition.choices=C
local function index(array,id)
   for i,x in ipairs(array)do if x==id then return i end end
end
local function highest(cards,score)
   local pos,top
   for i,v in ipairs(cards)do
      local n=score(v,i)
      if n and (not pos or n>top)then pos=i;top=n end
   end
   return pos,top
end
function C.core(cfg,v)
   local function priority(id)
      if not id then return 0 end
      local i=index(cfg.targets,id)
      if i then return 100-i end
      local j=index(cfg.other,id)
      return j and 30-j or 0
   end
   local j,score=highest(v.cards,priority)
   local worst=highest(v.held,function(id)return -priority(id)end)
   local old=#v.held==8 and v.held[worst]or nil
   local redraw=score<90
   if cfg.seek and not index(v.held,"26") and v.order<=6 then
      -- Save the two free offers for the second guaranteed uncommon-or-better
      -- choice. The first hand still takes its best available core.
      redraw=v.order>1 and v.cards[j]~="26"
   end
   if redraw and v.attempt<12 and (v.price==0 or v.price<=math.min(cfg.redraw-v.spent,v.essence))then
      return {kind="reroll"}
   end
   if score<=priority(old)then return {kind="skip"}end
   return {kind="select",pos=j,id=v.cards[j],discard=old}
end
function C.shop(cfg,v)
   local reserve=cfg.keep or 0
   local seeking=cfg.seek and not v.hammer and v.order<=6
   if seeking then reserve=math.max(reserve,3)end
   local i=highest(v.cards,function(c)
      local n=index(cfg.items,c.id)
      if not n or not c.available then return end
      local keep=seeking and c.id=="51"and 0 or reserve
      if v.essence>=keep+c.cost then return 100-n end
   end)
   if i then return {kind="buy",pos=i,id=v.cards[i].id}end
   if v.step<=2 and (v.free or not seeking and v.price<=2 and v.essence>=5)then
      return {kind="reroll"}
   end
   return {kind="leave"}
end
function C.promotion(rank,options)
   if rank==2 and not options[1].locked then return 1 end
   local traits={"22","30","21","07","19","09","06","28","15","10","16"}
   local pos=highest(options,function(o)
      if o.locked then return end
      local i=index(traits,o.trait)
      return i and #traits+1-i or o.trait=="32"and -1 or 0
   end)
   return assert(pos,"No legal class")
end
function C.hire(candidates,target)
   for i,u in ipairs(candidates)do if u.sym==target then return i end end
   return 1
end
function C.omen(cards)
   local ranks={normal=1,advanced=2,special=3,rare=3,legendary=4,prism=5}
   local i=highest(cards,function(x)return ranks[x.grade]end)
   return assert(i,"No stone candidates")
end
function C.door(cards)
   local i=highest(cards,function(x)return -assert(index({"core","gold","essence","fate"},x.reward))end)
   return assert(i,"No door choices")
end
function C.arm(v,plan)
   if v.left<=0 or not v.credit and v.gold<v.price then return {}end
   local armed={crown=v.grid:find(plan.target,1,true)~=nil,ban={}}
   if v.n>=plan.bet then
      for _,key in ipairs(plan.ban)do
         if key~=plan.target and v.grid:find(key,1,true)then armed.ban[#armed.ban+1]=key end
      end
   end
   armed.double=v.n==plan.bet and v.gold>=v.price+200
   armed.hammer=v.n==plan.bet
   return armed
end
function C.imprint(u,tag,order,limit)
   local function weight(k)
      local i=index(order,k)
      return i and #order+1-i or 0
   end
   local pos,w
   for i,x in ipairs(u.imprints or {})do
      if x.id==tag then return end
      local n=weight(x.id)
      if not pos or n<w then pos=i;w=n end
   end
   if #(u.imprints or {})<limit then return end
   if pos and weight(tag)>w then return "replace",pos end
   return "convert"
end
end
