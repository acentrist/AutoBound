-- A unit ID lasts for one process. Never serialize live objects or use
-- indices as identities across a promotion, intake or change of wave.
do
local policy,choice=Expedition.policy,Expedition.choices
local V=Expedition.vanguard
local classes={}
local imprints=module("ui.imprint")
local serial,ids=0,setmetatable({},{__mode="k"})
local function id(u)
   if not ids[u] then serial=serial+1;ids[u]=serial end
   return ids[u]
end
local function member(u)
   if u.isShadowMinion then
      return {id=id(u),follower=true,kind=u.kind,tier=u.shadowTier,
              boss=u.isBossFollower,leaves=u.followerLeavesAtWave}
   end
   local out={id=id(u),symbol=assert(u.sym),grade=assert(u.grade),rank=assert(u.rank),
      level=assert(u.absorbLV),traits={},imprints={},owner=A.identity(u),awakened=A.stage(u),
      signature=assert(imprints.getImprintFromUnit(u).id)}
   for j,x in ipairs(u.imprints or {})do out.imprints[j]=take(x,"id level")end
   for j,x in ipairs(u.randomOptions or {})do out.traits[j]={id=x.id,value=(x.variant or {}).value}end
   if V and out.rank==2 then
      local key=classes[out.id] or Expedition.book.classes[u.subclassKey] or Expedition.book.classes[u.subclass]
      out.form=assert(key,"Missing rank two identity")
      assert(Expedition.transfer.form(out).rank==2)
   end
   return out
end
function Run.formation(v)
   if not V then return end
   if not v then
      v={units={}}
      for i,u in ipairs(Run.b.rosterUnits)do v.units[i]=member(u)end
   end
   v.wave=Run.wave;v.pressure=not not Run.pressure;v.gear={}
   local branches={}
   for _,u in ipairs(v.units)do if u.form then branches[u.id]=u.form end end
   for i,x in ipairs(ui._itemPurchased or {})do v.gear[i]=take(x,"id level")end
   return v,V.context(v.wave,v.gear,v.pressure,branches)
end

function Run.followers()
   local followers={}
   for _,u in ipairs(Run.b.rosterUnits)do
      if u.isShadowMinion then followers[#followers+1]=member(u)end
   end
   return followers
end

-- Admission may retire a boss follower ahead of a paid unit. Compare the
-- actual post-entry roster to the expected survivors before mapping indices.
function Run.admitRoster(b,prepared,wave)
   local units,entry={},{}
   for _,u in ipairs(prepared)do
      if u.follower and u.boss and u.leaves==wave then
         assert(wave%10==0 and u.tier=="boss","Unexpected follower expiry")
      else units[#units+1]=u end
   end
   assert(#units==#b.rosterUnits,"Roster count changed on admission")
   for i,u in ipairs(b.rosterUnits)do
      entry[i]=id(u)
      assert(entry[i]==units[i].id,"Roster order changed on admission")
   end
   local live={}
   for _,x in ipairs(b.allies)do
      local u=units[x.rosterIndex]
      if u and not live[u.id]then
         local symbol=u.follower and "ENEMY_"..u.kind or u.symbol
         assert(x.sym==symbol,"Admission actor mismatch")
         live[u.id]=x
      end
   end
   Run.paid={}
   for _,u in ipairs(units)do
      assert(live[u.id],"Missing admitted actor")
      if V and not u.follower then
         Run.paid[#Run.paid+1]={id=u.id,actor=live[u.id]}
      end
   end
   return entry
end
function Run.checkSurvivors(r)
   local fighters={}
   for i,q in ipairs(assert(Run.paid))do
      fighters[i]={id=q.id,result={alive=not not q.actor.alive}}
   end
   r.paid=fighters
   Run.pressure=Run.dropped or V.pressure{event=r,hpChanges={},fighters=fighters}
   r.pressure=not not Run.pressure
   Run.paid=nil;Run.dropped=false
end
function Run.owned(key)
   return not not K.isOwned(assert(K.getById(key)))
end
function Run.usable(key)
   return Run.owned(key) and isManualCoreUsable(K.getById(key),K)
end
function Run.grid(g)
   local cells={}
   for _,row in ipairs(g or slot.grid)do
      for _,c in ipairs(row)do cells[#cells+1]=c=="Joker"and"J"or c end
   end
   local code=table.concat(cells)
   assert(#code==9 and not code:find("[^WASMDHJ]"),"Unexpected reel layout")
   return code
end
function Run.view()
   local b=Run.b
   local v={limit=Run.limit,used=b:getOwnedUnitCount(),units={},gold=coins,price=Run.price(),
      grid=Run.grid(),harvest=true,guard=true,bastion=true,knight=true,spore=Run.owned("45"),
      seal=Run.owned("15"),double=Run.owned("07")}
   local raw={}
   for i,u in ipairs(b.rosterUnits)do
      local row=member(u)
      assert(not raw[row.id],"Duplicate roster entry")
      v.units[i]=row;raw[row.id]=u
   end
   if V then
      v.hammer=Run.owned("26")
      local _,c=Run.formation(v)
      local model=Expedition.transfer.copy(v)
      model.context=c
      return v,V.roster(model),raw
   end
   return v,policy.roster(v),raw
end
local function selectMember(m)
   local b=Run.b
   local cards={}
   for i,o in ipairs(m.options)do
      cards[i]=take(o.mercCandidate,"sym grade")
      if V then cards[i].trait=(o.mercCandidate.randomOption or {}).id end
   end
   local field,ctx=Run.formation()
   local pos=m.stonePick and choice.omen(cards)or V and V.hire(cards,field.units,ctx) or choice.hire(cards,"W")
   local c=m.options[pos].mercCandidate
   local n=#b.rosterSymbols
   Run.issue(m.stonePick and "omen"or"hire_pick",{cards=cards,pos=pos,count=n,field=field},function()
      assert(rawequal(b.classSelect,m)and rawequal(m.options[pos].mercCandidate,c))
      local result=m.onMercContractSelect(c)
      assert(result~=false and #b.rosterSymbols==n+1,"No unit grant")
      if rawequal(b.classSelect,m)then b.classSelect=nil end
      return #b.rosterSymbols
   end,function(total)
      if #b.rosterUnits>=total then
         local u=member(b.rosterUnits[total])
         assert(u.symbol==c.sym and not u.follower,"Unexpected grant")
         return "accepted",{count=total,member=u}
      end
   end)
end
local function promote(m)
   local b,u=Run.b,assert(m.ru)
   local options={}
   for i,c in ipairs(m.options)do
      options[i]={class=c.id,trait=(c.randomOption or {}).id,locked=not not c.locked}
   end
   local rank=assert(m.targetRank)
   local before=member(u)
   local field,ctx=Run.formation()
   local pos=V and V.promotion(before,options,field.units,ctx)or choice.promotion(rank,options)
   Run.issue("promote",{before=before,rank=rank,cards=options,pos=pos,field=field},function()
      assert(rawequal(b.classSelect,m)and rawequal(m.ru,u)and not m.options[pos].locked)
      local card=copy(m.options[pos])
      card.choiceIndex=pos
      Run.promote(b,card)
      assert(m.applied,"Class selection refused")
      if rawequal(b.classSelect,m)then b.classSelect=nil end
   end,function()
      if u.rank==rank and m.applied then
         if V and rank==2 then classes[before.id]=assert(Expedition.book.classes[options[pos].class])end
         return "accepted",{member=member(u)}
      end
   end)
end
function Run.classes()
   local b=Run.b
   local m=b.classSelect
   if m then
      if m.onMercContractSelect then selectMember(m) else promote(m)end
      return true
   end
   local unit
   local modal=b.awakeningModal
   for _,u in ipairs(b.rosterUnits)do
      if u.needsClassSelect then return true end
      if not u.isShadowMinion and A.available(b,u) and not unit then
         if not modal then unit=u
         else
            for _,v in pairs(modal)do if rawequal(v,u)then unit=u;break end end
         end
      end
   end
   if modal and not unit then error("Unknown awakening target at "..table.concat(sortedKeys(modal),","))end
   if unit then
      -- Wait for the game's own offer. Calling A.offer here could reroll an
      -- already open modal and leave it blocking battlefield preparation.
      if not modal then return true end
      local before=member(unit)
      local hand=modal.choices or modal.options or modal.offer or modal.ids
      assert(type(hand)=="table" and #hand>0 and type(hand[1])=="string",
         "Unknown awakening hand at "..table.concat(sortedKeys(modal),","))
      local pos=policy.awaken(hand,before)
      local key=assert(hand[pos])
      Run.issue("awaken",{before=before,cards=copy(hand),pos=pos},function()
         assert(rawequal(b.awakeningModal,modal) and hand[pos]==key,"Awakening hand changed")
         assert(A.available(b,unit) and A.choose(unit,key),"Awakening refused")
         if rawequal(b.awakeningModal,modal)then b.awakeningModal=nil end
      end,function()
         if A.stage(unit)>before.awakened then return "accepted",{member=member(unit),chosen=key}end
      end)
      return true
   end
   return false
end
function Run.intake(a,raw,v)
   local b=Run.b
   local host,donor=assert(raw[a.receiver]),assert(raw[a.victim])
   assert(host~=donor and not host.isShadowMinion and not donor.isShadowMinion and
          not b.imprintModal and not b._imprintModalResolve,"Unsafe intake")
   local before,victim=member(host),member(donor)
   local n=#b.rosterUnits
   local limit=assert(C.imprint.slots[host.grade])
   local action,pos=choice.imprint(before,victim.signature,a.imprints,limit)
   local proposal={before=before,victim=victim,count=n,limit=limit,action=action,pos=pos,
                   order=a.imprints,reason=a.reason,input=v}
   Run.issue("intake",proposal,function()
      -- Separate the intended receiver during the native hit test. Bindings
      -- restore the whole layout even if the offer or preview is refused.
      local x1,x2,y1,y2=b:getRosterClamp()
      local bindings={{b,"absorbMode",true}}
      for i,u in ipairs(b.rosterUnits)do
         local near=(u==host or u==donor)
         bindings[#bindings+1]={u,"x",near and x1+10 or x2-(i%5)*7}
         bindings[#bindings+1]={u,"y",near and y1+10 or y2-math.floor(i/5)*7}
      end
      return Run.bound(bindings,function()
         b:setRosterHeld(donor,true)
         b:beginRosterLift(donor)
         donor.x,donor.y=host.x,host.y
         b:dropRoster(donor)
         local m=assert(b.imprintModal,"No intake offer")
         assert(rawequal(m.absorber,host)and rawequal(m.victim,donor)and
                m.pending.id==victim.signature,"Wrong intake target")
         local p=assert(m.preview)
         assert(p.maxSlots==limit,"Slot limit changed")
         b.imprintModal=nil
         b._imprintModalResolve={victim=donor,absorber=host,slot=pos or m.chosenSlot,action=action}
         b:dropRoster(donor)
         assert(not b.imprintModal and #b.rosterUnits==n-1,"Intake rejected")
         return {expected=p.totalAbsorbLvGain,tag=m.pending.id,kind=p.action.kind}
      end)
   end,function(result)
      local found=false
      for _,u in ipairs(b.rosterUnits)do
         assert(u~=donor and raw[id(u)]==u,"Roster changed during intake")
         if u==host then found=true end
      end
      assert(found and #b.rosterUnits==n-1 and host.absorbLV>before.level,"Unverified intake")
      classes[victim.id]=nil
      result.member=member(host);result.count=#b.rosterUnits
      return "accepted",result
   end)
end
function Run.place(v,t,raw)
   local b=Run.b
   local roles,counts={},{}
   for i,row in ipairs(v.units)do
      local role=t.keep[row.id]or(row.follower and "follower"or"spare")
      local group=(role=="follower"or role=="support")and role or "other"
      counts[group]=(counts[group]or 0)+1
      local x,y=(V or policy).position(t,row,counts[group])
      local unit=assert(raw[row.id])
      unit.x,unit.y=b:clampToRosterArea(x,y)
      roles[i]={id=row.id,role=role,x=unit.x,y=unit.y}
   end
   return roles
end
end
