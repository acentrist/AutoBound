-- Verify recruits, promotions and awakening choices against the displayed hand.
do
local T,V,F=Expedition.transfer,Expedition.vanguard,Expedition.pilot
local function selectUnit(m)
   local cards={}
   for i,o in ipairs(m.options)do
      local u=assert(o.mercCandidate)
      cards[i]={sym=u.sym,grade=u.grade,trait=(u.randomOption or o.randomOption or {}).id,locked=not not o.locked}
   end
   local f,c=W.field()
   local pos,reason
   if m.stonePick then
      pos,reason=F.omen(cards,f.units,W.turn and W.turn.stoneTask)
   else pos=V.hire(cards,f.units,c)end
   local name=m.stonePick and "omen"or "hire_pick"
   W.present(name)
   local p="class"..pos
   local n=#W.b.rosterUnits
   local selected=m.options[pos].mercCandidate
   W.issue(name,p,{cards=cards,pos=pos,reason=reason},function()
      local list=W.b.rosterUnits
      if #list==n+1 and W.b.classSelect~=m then
         local member=W.member(list[#list])
         assert(member.symbol==cards[pos].sym and member.grade==cards[pos].grade,"Wrong hire")
         local trait=(member.traits[1]or {}).id
         assert(not cards[pos].trait or trait==cards[pos].trait,"Wrong recruit trait")
         return {id=member.id,grade=member.grade,symbol=member.symbol,trait=trait}
      end
   end,function()return W.b.classSelect==m and m.options[pos].mercCandidate==selected end,nil,nil,function()
      assert(not m.options[pos].locked and m.onMercContractSelect(selected)~=false,"Recruit declined")
      if W.b.classSelect==m then W.b.classSelect=nil end
   end)
   return true
end
local function promote(m)
   local u=assert(m.ru)
   local cards={}
   for i,o in ipairs(m.options)do
      cards[i]={class=o.id,trait=(o.randomOption or {}).id,locked=not not o.locked}
   end
   local before=W.member(u)
   local f,c=W.field()
   local pos=F.promotion(before,cards,f.units,c,W.turn and W.turn.promotion)
   local rank=assert(m.targetRank)
   assert(before.rank+1==rank and not cards[pos].locked,"Invalid promotion")
   local branch=assert(c.classes[before.id],"Unknown branch")
   local form=rank==2 and branch or assert(Expedition.book.forms[branch].children[1])
   W.present("promote "..rank)
   local p="class"..pos
   local card=m.options[pos]
   W.issue("promote",p,{id=before.id,rank=rank,cards=cards,pos=pos,form=form,traits=#before.traits},function()
      if u.rank==rank and W.b.classSelect~=m then
         if rank==2 then
            local actual=u.subclassKey or u.subclass
            assert(actual==cards[pos].class and Expedition.book.classes[actual]==branch,"Wrong class granted")
            W.branches[before.id]=branch
         end
         local member=W.member(u)
         local last=member.traits[#member.traits]
         assert(T.form(member).code==form and #member.traits==#before.traits+1
                and last and last.id==cards[pos].trait,"Wrong promotion trait")
         return {id=member.id,rank=member.rank,form=T.form(member).code,trait=last.id,traits=#member.traits}
      end
   end,function()return W.b.classSelect==m and m.ru==u and m.options[pos]==card and not card.locked
      and card.id==cards[pos].class and (card.randomOption or {}).id==cards[pos].trait end)
   return true
end
function W.classes()
   local b=W.b
   local m=b.classSelect
   if m then
      if not m.options or #m.options==0 then return W.wait("class offer")end
      if m.t and m.t<W.pacing.reveal then return W.wait("class reveal")end
      if m.onMercContractSelect then return selectUnit(m)end
      return promote(m)
   end
   m=b.awakeningModal
   if not m then
      -- A single intake can unlock several picks. After accepting one, the
      -- field may look interactive before the game shows the next hand.
      local awakening=assert(package.loaded["src.game.awakening"])
      for _,u in ipairs(b.rosterUnits)do
         if u.needsClassSelect then return W.wait("class selection")end
         if not u.isShadowMinion and awakening.available(b,u)then
            return W.wait("awakening offer")
         end
      end
      return false
   end
   assert(not m.doors,"Unexpected door")
   -- Like class cards, the game's controller lists these targets from
   -- t=0. The reveal still ignores selection at that point.
   if not W.fast and m.t and m.t<W.pacing.reveal then return W.wait("awakening reveal")end
   W.present("awakening")
   local unit
   for _,u in ipairs(b.rosterUnits)do
      if not u.isShadowMinion then
         for _,v in pairs(m)do
            if rawequal(v,u)then
               assert(not unit or unit==u,"Ambiguous awakening")
               unit=u
            end
         end
      end
   end
   local before=W.member(assert(unit,"Missing awakening recipient"))
   local cards=assert(m.choices or m.options or m.offer or m.ids)
   local roster=before.owner=="A09"and W.field().units or nil
   local pos=F.awaken(cards,before,roster)
   local p="awakening"..pos
   local chosen=cards[pos]
   W.issue("awaken",p,{id=before.id,owner=before.owner,cards=cards,pos=pos,stage=before.awakened},function()
      if b.awakeningModal~=m then
         local applied=(unit.awakening or {}).selected or {}
         assert(#applied==before.awakened+1 and applied[#applied]==chosen,"Wrong awakening granted")
         return {id=W.id(unit),choice=applied[#applied],stage=#applied}
      end
   end,function()return b.awakeningModal==m and cards[pos]==chosen end,nil,nil,function()
      local api=assert(package.loaded["src.game.awakening"])
      assert(api.available(b,unit)and api.choose(unit,chosen),"Awakening declined")
      if b.awakeningModal==m then b.awakeningModal=nil end
   end)
   return true
end
end
