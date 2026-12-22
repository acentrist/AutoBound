-- Use the roster's selected object throughout lift, overlap and release.
do
local F,T,V,P=Expedition.pilot,Expedition.transfer,Expedition.vanguard,Expedition.policy
local function selectUnit(m)
   local cards={}
   for i,o in ipairs(m.options)do
      local u=assert(o.mercCandidate)
      cards[i]={sym=u.sym,grade=u.grade,trait=(u.randomOption or o.randomOption or {}).id,locked=not not o.locked}
   end
   local f,c=W.field()
   local pos,reason
   if m.stonePick then pos,reason=Expedition.pilot.omen(cards,f.units)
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
   end,function()return W.b.classSelect==m and m.options[pos].mercCandidate==selected end)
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
   local pos=V.promotion(before,cards,f.units,c)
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
      if m.t and m.t<2.2 then return W.wait("class reveal")end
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
   if m.t and m.t<2.2 then return W.wait("awakening reveal")end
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
   local pos=P.awaken(cards,before)
   local p="awakening"..pos
   local chosen=cards[pos]
   W.issue("awaken",p,{id=before.id,owner=before.owner,cards=cards,pos=pos,stage=before.awakened},function()
      if b.awakeningModal~=m then
         local applied=(unit.awakening or {}).selected or {}
         assert(#applied==before.awakened+1 and applied[#applied]==chosen,"Wrong awakening granted")
         return {id=W.id(unit),choice=applied[#applied],stage=#applied}
      end
   end,function()return b.awakeningModal==m and cards[pos]==chosen end)
   return true
end
local function mode(enabled)
   local b=W.b
   if (not not b.absorbMode)==enabled then return false end
   W.present(enabled and "absorb on"or "absorb off")
   W.issue("absorb_mode","absorb",{enabled=enabled},function()
      if (not not b.absorbMode)==enabled then return {enabled=enabled}end
   end,function()return not b.imprintModal and (not not b.absorbMode)~=enabled end)
   return true
end
local function contains(u)
   for _,x in ipairs(W.b.rosterUnits)do if rawequal(x,u)then return true end end
   return false
end
local function resolve(id)
   for _,u in ipairs(W.b.rosterUnits)do if W.id(u)==id then return u end end
   error("Missing selected unit")
end
local function move(u,x,y)
   -- The native drop handler reads the selected object's world position.
   -- Never route via sprite hit boxes or move a bystander to force a match.
   u.x,u.y=x,y
end
-- Two sprites may overlap even when their anchors are well separated.
-- Ask the game's target picker which unit would receive the drop. The
-- native aim persists that choice until dropRoster consumes it.
local function aim(b,donor,host,p)
   local targeting=assert(package.loaded["src.game.combat"].absorb_target)
   local sym=assert(b.rosterSymbols[donor.index]or donor.sym)
   local other=assert(b.rosterSymbols[host.index]or host.sym)
   local trace={victim=W.id(donor),receiver=W.id(host),donor=sym,host=other,
                x=host.x,y=host.y,contacts=0}
   local function focus(x,y)
      local hit=targeting.pick(b,donor,sym,x,y)
      if not hit or not rawequal(hit.ref,host)then
         if hit and hit.ref then trace.other=W.knownId(hit.ref)end
         return false
      end
      local selected=targeting.aim(b,donor,sym,x,y)
      return selected and rawequal(selected.ref,host)
   end
   local function near(check,step,limit)
      for d=step,limit,step do
         if check(0,-d)or check(0,d)or check(-d,0)or check(d,0)
            or check(-d,-d)or check(d,-d)or check(-d,d)or check(d,d)then return true end
      end
   end
   local function point(dx,dy)
      local x,y=host.x+dx,host.y+dy
      return b:rosterSpriteHit(host,other,x,y)and focus(x,y)
   end
   local function overlap(dx,dy)
      -- The game filters for touching sprites *before* using the aim point.
      -- Changing the pointer alone cannot fix disjoint opaque pixels.
      local x,y=host.x+dx,host.y+dy
      if dx~=0 or dy~=0 then x,y=b:clampToRosterArea(x,y)end
      move(donor,x,y)
      if not b:areRosterSpritesTouching(donor,sym,host,other)then return false end
      trace.contacts=trace.contacts+1
      if not focus(host.x,host.y)and not near(point,2,20)then return false end
      p.dx,p.dy=x-host.x,y-host.y
      return true
   end
   if overlap(p.dx or 0,p.dy or 0)then return true end
   if near(overlap,4,16)then
      trace.dx,trace.dy=p.dx,p.dy
      W.record("state",{overlap=trace})
      return true
   end
   move(donor,host.x,host.y)
   p.unmatched=trace
   return false
end
function W.release()
   local p=W.pending
   if p and p.preview then
      pcall(W.lockPanel.close)
      p.preview=nil
   end
   if p and p.held then
      move(p.held,p.originX,p.originY)
      W.b:setRosterHeld(p.held,false)
      p.held=nil
   end
end
function W.moveUnit(p)
   local b,v=W.b,p.info
   local u=resolve(v.victim or v.id)
   if not p.held then
      local controls=W.targets()
      local function visible(unit)
         local target=W.find(unit,controls)
         assert(target and target.group=="unit","Selected roster unit unavailable")
      end
      visible(u)
      if v.receiver then visible(resolve(v.receiver))end
      assert(not u._held,"Already holding a unit")
      p.held,p.originX,p.originY=u,u.x,u.y
      b:setRosterHeld(u,true)
      b:beginRosterLift(u)
      p.move="lift";p.delay=.06
      return "lift",false
   end
   assert(p.held==u,"Held unit changed")
   assert(u._held~=false,"Roster hold lost")
   if v.receiver then
      if not aim(b,u,resolve(v.receiver),p)then
         -- Let a landing or idle animation advance. Never release onto a
         -- different unit or count another lift while waiting for a match.
         p.misses=(p.misses or 0)+1
         if p.misses>=5 then return W.returnDonor(p,resolve(v.receiver))end
         p.delay=.12
         return
      end
      p.unmatched=nil
   else
      move(u,b:clampToRosterArea(v.x,v.y))
   end
   if p.move=="lift"then
      p.move="overlap";p.delay=.06
      return "move",false
   end
   b:dropRoster(u)
   p.held=nil
   return "drop",true
end
local function intake(t,a,raw,team,reserve)
   W.checkDonor(team,a,reserve)
   local host,donor=assert(raw[a.receiver]),assert(raw[a.victim])
   assert(host~=donor and W.knownId(donor)==a.victim and W.knownId(host)==a.receiver
          and not donor.isShadowMinion and not host.isShadowMinion,"Invalid intake")
   if mode(true)then return true end
   if W.unlockDonor(donor)then return true end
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
                info=intent,capacity=m.preview.maxSlots}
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
   if not id or not W.find(id,targets)then return W.wait("imprint button "..(id or prefix))end
   W.issue("intake",id,q.info,function()
      if W.b.imprintModal or #W.b.rosterUnits~=q.count-1 then return end
      assert(contains(q.host)and not contains(q.donor),"Wrong roster removal")
      local after=W.member(q.host)
      assert(q.expected.level==after.level and W.json(q.expected.imprints)==W.json(after.imprints),
             "Intake yield changed")
      t.intake=nil
      if q.info.reason=="reserve"then t.redeemed=true end
      return {id=after.id,level=after.level,count=q.count-1,marks=after.imprints}
   end,function()
      return W.b.imprintModal==m and m.victim==q.donor and m.absorber==q.host
             and W.knownId(m.victim)==q.info.victim and W.knownId(m.absorber)==q.info.receiver
             and not m.victim.absorbLocked and contains(m.victim)and contains(m.absorber)
             and #W.b.rosterUnits==q.count and m.pending and m.pending.id==q.info.signature
             and m.preview and m.preview.maxSlots==q.capacity
   end)
   return true
end
function W.train(t,deploy)
   if t.separate then
      if not t.separate.readyAt then
         if mode(false)then return true end
         return W.separateReceiver(t.separate)
      end
      if W.time()<t.separate.readyAt then return W.wait("receiver landing")end
   end
   local v,team,raw=W.view()
   local a,reserve
   if not deploy and not t.redeemed and t.spins+1==t.plan.bet then
      reserve=V.redeem(team,t.plan)
      if reserve then a=V.absorb(v,team,reserve,false)end
      if not a then t.redeemed=true end
   end
   if not a and (deploy or v.used>v.limit)then a=V.absorb(v,team,nil,deploy)end
   if a then return intake(t,a,raw,team,reserve)end
   assert(not t.separate,"Missing transfer after separating receiver")
   assert(v.used<=v.limit,"No legal intake at slot capacity")
   return false
end
function W.formation(v,team)
   local counts,roles={},{}
   for i,row in ipairs(v.units)do
      local role=team.keep[row.id]or (row.follower and "follower"or "spare")
      local group=(role=="follower"or role=="support")and role or "other"
      counts[group]=(counts[group]or 0)+1
      local x,y=V.position(team,row,counts[group])
      roles[i]={id=row.id,role=role,x=math.max(234,math.min(x,394)),y=math.max(174,math.min(y,244))}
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
      if not t.placed[row.id]and ((u.x-x)^2+(u.y-y)^2)>9 then
         W.present("placement")
         local ox,oy=u.x,u.y
         local info={id=row.id,role=row.role,x=x,y=y,nominal=nominal[i]}
         W.issue("place","roster",info,function()
            if u.x==ox and u.y==oy then return end
            assert(contains(u)and not W.b.imprintModal and (u.x-x)^2+(u.y-y)^2<=225,"Placement missed")
            t.placed[row.id]=true
            return {id=row.id,x=u.x,y=u.y}
         end,function()return contains(u)and not W.b.absorbMode end)
         return true
      end
   end
   return false
end
end
