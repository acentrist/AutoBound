-- Plan individual transfers and formation changes, then confirm their effects.
do
local F,T,V=Expedition.pilot,Expedition.transfer,Expedition.vanguard
local function mode(enabled)
   local b=W.b
   if (not not b.absorbMode)==enabled then return false end
   W.present(enabled and "absorb on"or "absorb off")
   W.issue("absorb_mode","absorb",{enabled=enabled},function()
      if (not not b.absorbMode)==enabled then return {enabled=enabled}end
   end,function()
      return not b.imprintModal and not b.classSelect and not b.awakeningModal
         and not uiLocked and b.mode=="spin"and (not not b.absorbMode)~=enabled
   end,nil,nil,function()
      -- This flag selects how the next drop is interpreted. It does not
      -- consume a donor. The game's picker, preview and drop still must agree.
      for _,u in ipairs(b.rosterUnits)do assert(not u._held,"Unit already held")end
      b.absorbMode=enabled
   end)
   return true
end
local function contains(u)
   for _,x in ipairs(W.b.rosterUnits)do if rawequal(x,u)then return true end end
   return false
end
local function intake(t,a,raw,team,reserve)
   W.checkDonor(team,a,reserve)
   local host,donor=assert(raw[a.receiver]),assert(raw[a.victim])
   assert(host~=donor and W.knownId(donor)==a.victim and W.knownId(host)==a.receiver
          and not donor.isShadowMinion and not host.isShadowMinion,"Invalid intake")
   assert(not donor.absorbLocked,"Selected donor is locked")
   if mode(true)then return true end
   local before,victim=W.member(host),W.member(donor)
   local action,index=F.imprint(before,victim,a.imprints,team.context)
   local expected,effect=T.apply(before,victim,action,index)
   local count=#W.b.rosterUnits
   W.present("absorb pair")
   local intent={receiver=before.id,receiverName=T.form(before).name,victim=victim.id,signature=victim.signature,reason=a.reason,
                 action=action,effect=effect.kind,index=index,removed=index and before.imprints[index].id,
                 expected=expected.level,count=count,marks=expected.imprints}
   if t.separate then W.checkRetry(t.separate,host,donor,intent)end
   W.issue("absorb_drag","roster",intent,function()
      if W.pending.returned then
         return W.confirmReturn(t,W.pending.returned,host,donor,intent)
      end
      local m=W.b.imprintModal
      if not m then return end
      assert(m.victim==donor and m.absorber==host and m.pending and m.pending.id==victim.signature,
             "Absorption preview differs from selection")
      assert(m.preview and m.preview.maxSlots==T.capacity(before),"Imprint capacity changed")
      t.separate=nil
      t.intake={host=host,donor=donor,action=action,index=index,expected=expected,count=count,modal=m,
                info=intent,capacity=m.preview.maxSlots,branch=a.branch}
      return {receiver=before.id,victim=victim.id,signature=m.pending.id}
   end,function()
      return W.b.absorbMode and W.knownId(donor)==intent.victim and W.knownId(host)==intent.receiver
             and contains(donor)and contains(host)and not W.b.imprintModal
             and donor.absorbLocked~=true
             and #W.b.rosterUnits==count
   end)
   if W.pending then W.pending.mayReturn=not t.separate end
   return true
end
function W.imprint(t)
   local q=assert(t.intake,"Unrequested imprint prompt")
   local m=W.b.imprintModal
   if not m then return W.wait("imprint panel")end
   assert(m==q.modal and m.victim==q.donor and m.absorber==q.host,"Imprint pair changed")
   W.present("imprint "..(q.action or "normal"))
   local function button()
      local effect=q.info.effect
      local slot=q.index or (m.preview.action or {}).slot
      local targets=W.targets()
      local prefix="imprint_"..effect
      local id=slot and prefix.."_"..slot or prefix
      -- Convert is numbered by its position in the button list. It is not
      -- attached to an occupied slot. Match only the individual button.
      if effect=="convert"then
         id=nil
         for _,v in ipairs(targets)do
            if type(v.id)=="string"and v.id:match("^imprint_convert_%d+$")then
               assert(not id,"Ambiguous conversion")
               id=v.id
            end
         end
      end
      if id and W.find(id,targets)then return id end
   end
   local id=W.fast and "imprint"or button()
   if not id then return W.wait("imprint button "..q.info.effect)end
   W.issue("intake",id,q.info,function()
      if W.b.imprintModal or #W.b.rosterUnits~=q.count-1 then return end
      assert(contains(q.host)and not contains(q.donor),"Wrong roster removal")
      local after=W.member(q.host)
      assert(q.expected.level==after.level and W.json(q.expected.imprints)==W.json(after.imprints),
             "Intake yield changed")
      if q.branch then t.promotion={id=after.id,branch=q.branch}end
      t.intake=nil
      if W.fast then t.lastIntake=W.clock()end
      if q.info.reason=="reserve"then t.redeemed=true end
      return {id=after.id,level=after.level,count=q.count-1,marks=after.imprints}
   end,function()
      return W.b.imprintModal==m and m.victim==q.donor and m.absorber==q.host
             and W.knownId(m.victim)==q.info.victim and W.knownId(m.absorber)==q.info.receiver
             and not m.victim.absorbLocked and contains(m.victim)and contains(m.absorber)
             and #W.b.rosterUnits==q.count and m.pending and m.pending.id==q.info.signature
             and m.preview and m.preview.maxSlots==q.capacity and not W.b._imprintModalResolve
   end,nil,nil,function()
      -- Use the same native resolution as the game's imprint panel. The
      -- previously verified preview owns both objects and the chosen slot.
      local b=W.b
      b.imprintModal=nil
      b._imprintModalResolve={victim=q.donor,absorber=q.host,slot=q.index or m.chosenSlot,action=q.action}
      b:dropRoster(q.donor)
   end)
   return true
end
function W.train(t,deploy)
   if t.separate then
      if not t.separate.readyAt then
         if mode(false)then return true end
         return W.separateReceiver(t.separate)
      end
      if W.clock()<t.separate.readyAt then return W.wait("receiver landing")end
   end
   local v,team,raw=W.view()
   local a,reserve
   if not deploy and not t.redeemed and t.spins+1==t.plan.bet then
      reserve=W.reserveDonor(team,raw,t.plan)
      if reserve then a=F.absorb(v,team,reserve,false)end
      if not a then t.redeemed=true end
   end
   if not a and (deploy or v.used>v.limit)then
      reserve=nil
      a=W.rankIntake(v,team,raw,deploy)
   end
   if a then return intake(t,a,raw,team,reserve)end
   assert(not t.separate,"Missing transfer after separating receiver")
   if v.used>v.limit then
      W.pause(("No safe donor at %d/%d slots. Free %d slot(s) or unlock a spare")
              :format(v.used,v.limit,v.used-v.limit))
      return true
   end
   return false
end
local area=Expedition.deployment
local skipDistance=3
function W.formation(v,team)
   local counts,roles={},{}
   for i,row in ipairs(v.units)do
      local role=team.keep[row.id]or (row.follower and "follower"or "spare")
      local group=(role=="follower"or role=="support")and role or "other"
      counts[group]=(counts[group]or 0)+1
      local x,y=V.position(team,row,counts[group])
      roles[i]={id=row.id,role=role,x=math.max(area.left,math.min(x,area.right)),
                y=math.max(area.top,math.min(y,area.bottom))}
   end
   return F.spread(roles),roles
end
function W.place(t)
   if mode(false)then return true end
   local v,team,raw=W.view()
   local planned,nominal=W.formation(v,team)
   for i,row in ipairs(planned)do
      local x,y=row.x,row.y
      local u=assert(raw[row.id])
      if not t.placed[row.id]and ((u.x-x)^2+(u.y-y)^2)>skipDistance^2 then
         W.present("placement")
         local ox,oy,count=u.x,u.y,#W.b.rosterUnits
         local info={id=row.id,role=row.role,x=x,y=y,nominal=nominal[i]}
         W.issue("place","roster",info,function()
            -- A crowded drop can settle at the original point. Verify the
            -- released unit and its final distance, even if it did not move.
            assert(contains(u)and #W.b.rosterUnits==count and not W.b.absorbMode
                   and not W.b.imprintModal,"Roster changed during placement")
            local near=(u.x-x)^2+(u.y-y)^2<=area.radius^2
            if u._held or (not near and u.x==ox and u.y==oy)then return end
            assert(near,"Placement missed")
            t.placed[row.id]=true
            return {id=row.id,x=u.x,y=u.y}
         end,function()return contains(u)and not W.b.absorbMode end)
         return true
      end
   end
   return false
end
end
