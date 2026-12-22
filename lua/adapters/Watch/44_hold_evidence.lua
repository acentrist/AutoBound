-- A hold is one controller command with a receipt for every removed unit.
-- Reading the roster and the game's eligibility list cannot start a hold.
do
local H=Expedition.hold

function W.holdEvidence(q)
   local g=q.group
   if not W.bulk or not g or q.info.effect~="convert"then return end
   local b,plan=W.b,g.plan
   local mass=(package.loaded["src.game.combat"]or {}).mass_absorb
   if not mass or not mass.victims or not mass.eligible or not mass.slotsFull or not mass.count
      or not mass.slotsFull(q.host)or q.info.receiver~=plan.receiver or q.info.victim~=plan.first
      or q.info.expected~=plan.level+plan.gain or q.info.signature~=plan.signature then return end
   local before,objects,donors,protected,bonus={},{},{},{},{}
   for _,u in ipairs(g.roster)do before[u.id]=u end
   for _,id in ipairs(plan.victims)do donors[id]=true end
   for _,id in ipairs(plan.protect)do protected[id]=true end
   for _,r in ipairs(plan.rewards)do bonus[r.id]=r end
   local count,level,gold,essence=q.count,plan.level,coins,jungsu
   if #g.roster~=count or #b.rosterUnits~=count then return end
   for _,u in ipairs(b.rosterUnits)do
      local id=W.knownId(u)
      if not id or objects[id]or not before[id]then return end
      objects[id]=u
   end
   if objects[plan.receiver]~=q.host or objects[plan.first]~=q.donor then return end

   -- Return a fresh snapshot. Reusing an old target list could miss an
   -- unlock or exchange between the preview and controller delivery.
   local function ready()
      local m=b.imprintModal
      if not m or m~=q.modal or m.absorber~=q.host or m.victim~=q.donor or m.pending.id~=plan.signature
         or b._absorbHold or mass.count(b)~=#plan.victims
         or #b.rosterUnits~=count or coins~=gold or jungsu~=essence then return end
      local locked,queue,seen={},{},{}
      for _,u in ipairs(b.rosterUnits)do
         local id=W.knownId(u)
         if objects[id]~=u or seen[id]or W.json(W.member(u))~=W.json(before[id])then return end
         seen[id]=true
         if id~=plan.receiver and not u.isShadowMinion and not donors[id]then
            if not protected[id]or u.absorbLocked~=true then return end
            locked[#locked+1]=id
         end
         if (not not mass.eligible(b,q.host,u))~=(not not donors[id])then return end
      end
      for i,u in ipairs(mass.victims(b,q.host,q.donor))do
         local id=W.knownId(u)
         if not donors[id]or objects[id]~=u then return end
         queue[i]=id
      end
      if queue[1]~=plan.first or not H.sameOrder(plan,queue,before)then return end
      return {locked=locked,queue=queue}
   end
   local proof=ready()
   if not proof then return end
   local info={plan=plan,roster=g.roster,preview=q.info,locked=proof.locked,queue=proof.queue,
               gold=gold,essence=essence}
   local function guard()
      local fresh=ready()
      return fresh and W.json(fresh)==W.json(proof)
   end
   local taken=0
   local function observe(action,finished)
      local n=#b.rosterUnits
      assert(n==count or n==count-1,"Unobserved bulk removal")
      local marks=q.host.imprints or {}
      assert(#marks==#plan.marks,"Bulk changed an imprint")
      for i,mark in ipairs(marks)do
         assert(mark.id==plan.marks[i].id and mark.level==plan.marks[i].level,"Bulk changed an imprint")
      end
      local live,remaining,locked={},{},{}
      for i,u in ipairs(b.rosterUnits)do
         local id=W.knownId(u)
         assert(objects[id]==u and not live[id]and (not not before[id].follower)==(not not u.isShadowMinion),
                "Changed bulk roster")
         live[id]=true
         remaining[i]=id
         if protected[id]then
            assert(u.absorbLocked==true,"Lost absorption lock")
            locked[#locked+1]=id
         elseif donors[id]then
            assert(u.absorbLocked~=true,"Unexpected donor lock")
         end
      end
      local missing
      for id in pairs(objects)do
         if not live[id]then
            assert(donors[id]and not missing,"Protected unit disappeared")
            missing=id
         end
      end
      if missing then
         assert(taken>0 or missing==plan.first,"Different first donor")
         local expected,actual=before[plan.victims[taken+1]],before[missing]
         assert(expected.grade==actual.grade and expected.symbol==actual.symbol,"Changed bulk order")
         local reward=assert(bonus[missing],"Missing bulk yield")
         gold=gold+reward.gold;essence=essence+reward.essence
         count,level,taken=count-1,level+reward.gain,taken+1
         donors[missing]=nil;objects[missing]=nil
      end
      assert(n==count and q.host.absorbLV==level,"Bulk level or count changed")
      assert(coins==gold and jungsu==essence,"Unexpected bulk currency")
      if missing or finished then
         for id,u in pairs(objects)do
            local row=W.member(u)
            if id==plan.receiver then row.level=plan.level end
            assert(W.json(row)==W.json(before[id]),"Bulk changed a survivor or imprint")
         end
      end
      if missing then
         W.record("state",{action=action,absorbed={victim=missing,count=count,level=level,
                  gold=gold,essence=essence,locked=locked}})
         W.status(("Held absorb %d/%d | Lv%d"):format(taken,#plan.victims,level))
      end
      if not finished then return end
      assert(taken==#plan.victims and not next(donors),"Incomplete bulk absorption")
      return {id=plan.receiver,level=level,marks=W.member(q.host).imprints,
              taken=taken,count=count,remaining=remaining,locked=locked,gold=gold,essence=essence}
   end
   return {info=info,guard=guard,observe=observe}
end
end
