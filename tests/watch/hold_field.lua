-- Reusable field with a full recipient, an extra Prism, a seal reserve,
-- five support archers, a follower, and six equivalent conversions.
local W,E=TestWatch,TestExpedition
local function mark(id,level)return {id=id,level=level or 5}end
function holdField(n,mixed)
   local b=W.b
   b.rosterUnits={};b.rosterSymbols={}
   local function add(sym,grade,level,owner,marks)
      local i=#b.rosterUnits+1
      local u={x=240+5*i,y=190,index=i,sym=sym,grade=grade,absorbLV=level or 1,
               owner=owner,rank=owner and 3 or 1,imprints=marks or {},randomOptions={},
               awakening={selected=owner and {"one","two","three"}or {}}}
      b.rosterUnits[i]=u;b.rosterSymbols[i]=sym
      return u
   end
   local phantom=add("W","prism",711,"W09",
      {mark("majesty",4),mark("bash"),mark("lifesteal"),mark("volley"),mark("relentless",1)})
   local host=add("A","prism",310,"A09",
      {mark("majesty",4),mark("transfer",2),mark("execute"),mark("timeless",1),mark("relentless")})
   for i=1,5 do add("A","advanced",4,nil,{mark("blind",2)})end
   local reserve=add("D","normal")
   local donors={}
   for i=1,n do
      local u=add("D","normal")
      local tid=({[2]="13",[3]="18"})[i]or "02"
      u.randomOptions={{id=tid,variant={value=tid=="13"and "+2"or tid=="18"and "+75"or "+5%"}}}
      donors[i]=u
   end
   local extra=add("D","prism")
   if mixed then
      donors[4].grade="advanced";donors[4].sym="M"
      donors[5].grade="advanced";donors[5].sym="M"
      donors[6].grade="rare"
      donors[4].randomOptions={{id="12",variant={value="+5"}}}
      for i,u in ipairs(b.rosterUnits)do b.rosterSymbols[i]=u.sym end
   end
   local shadow=add("ENEMY_Goblin")
   shadow.isShadowMinion=true;shadow.kind="Goblin"
   local mass={}
   package.loaded["src.game.combat"]={mass_absorb=mass}
   function mass.slotsFull(u)return #u.imprints==5 end
   function mass.eligible(field,a,u)
      return field==b and u~=a and not u.isShadowMinion and u.absorbLocked~=true
   end
   function mass.victims(field,a,d)
      local queue={}
      if d and mass.eligible(field,a,d)then queue[1]=d end
      for i=#field.rosterUnits,1,-1 do
         local u=field.rosterUnits[i]
         if u~=d and mass.eligible(field,a,u)then queue[#queue+1]=u end
      end
      if mixed then
         local grades={normal=1,advanced=2,rare=3,prism=4}
         table.sort(queue,function(x,y)
            if x==y then return false end
            if x.grade~=y.grade then return grades[x.grade]<grades[y.grade]end
            return x==d or y~=d and x.index>y.index
         end)
      end
      return queue
   end
   function mass.count(field)
      local m=field.imprintModal
      if not m or not mass.slotsFull(m.absorber)then return 0 end
      local n=#mass.victims(field,m.absorber,m.victim)
      return n>1 and n or 0
   end
   local function remove(donor)
      for i,u in ipairs(b.rosterUnits)do
         if u==donor then
            table.remove(b.rosterUnits,i);table.remove(b.rosterSymbols,i)
            local award=mixed and (donor==donors[4]and 8 or donor==donors[5]and 3 or donor==donors[6]and 4)
            host.absorbLV=host.absorbLV+(award or 2)
            if u==donors[2]then jungsu=jungsu+2 elseif u==donors[3]then coins=coins+75 end
            return
         end
      end
      error("Unknown donor")
   end
   return {phantom=phantom,host=host,reserve=reserve,donors=donors,extra=extra,
           follower=shadow,mass=mass,remove=remove}
end

function testHoldEvidence(fault)
   W.b={};W.limit=8;W.wave=45
   coins=300;jungsu=11
   ui={_spinPrice=100,_itemPurchased={},_equippedCoreRects={}}
   slot={grid={{"W","W","W"},{"D","D","S"},{"A","A","A"}}}
   local b=W.b
   local f=holdField(6,fault=="mixed"or fault=="earlyrare")
   local v,t,raw=W.view()
   local a=assert(E.vanguard.absorb(v,t,nil,false))
   local p=assert(E.hold.plan(v,t,a,false))
   for _,id in ipairs(p.protect)do raw[id].absorbLocked=true end
   assert(f.reserve.absorbLocked and f.phantom.absorbLocked and f.extra.absorbLocked and #p.victims==6)
   local q={group={plan=p,roster=v.units},count=#v.units,host=f.host,donor=f.donors[1],
            info={receiver=p.receiver,victim=p.first,effect="convert",expected=312,marks=p.marks,
                  reason="capacity",count=#v.units,signature="relentless"}}
   b.imprintModal={absorber=q.host,victim=q.donor,pending={id="relentless"}}
   q.modal=b.imprintModal
   local proof=assert(W.holdEvidence(q))
   assert(proof.guard())
   if fault=="count"then f.mass.count=function()return 0 end
   elseif fault=="busy"then b._absorbHold={}
   elseif fault=="unlock"then f.reserve.absorbLocked=false
   elseif fault=="donor"then f.donors[4].absorbLocked=true
   elseif fault=="changed"then f.donors[3].absorbLV=2
   elseif fault=="swapped"then b.rosterUnits[1]=f.extra
   elseif fault=="queue"then
      local old=f.mass.victims
      f.mass.victims=function(...)
         local list=old(...); list[2]=f.extra;return list
      end
   elseif fault=="earlyrare"then
      local old=f.mass.victims
      f.mass.victims=function(...)
         local list=old(...);list[4],list[6]=list[6],list[4];return list
      end
   elseif fault=="stale"then q.modal.pending.id="blind"
   end
   if not proof.guard()then
      assert(not W.holdEvidence(q))
      return W.json({refused=true})
   end
   local steps={}
   W.record=function(kind,x)
      assert(kind=="state"and x.action==42 and x.absorbed)
      steps[#steps+1]=x.absorbed
   end
   local queue=f.mass.victims(b,q.host,q.donor)
   assert(not proof.observe(42,false))
   local function run()
      if fault=="drift"then
         f.host.imprints[4].level=2
         proof.observe(42,false)
      end
      for j,u in ipairs(queue)do
         if fault=="protected"then u=f.extra
         elseif fault=="order"and j==1 then u=queue[2]end
         f.remove(u)
         if fault=="many"then f.remove(queue[2])
         elseif fault=="loss"then f.phantom.absorbLocked=nil
         elseif fault=="level"then f.host.absorbLV=f.host.absorbLV+1
         elseif fault=="gold"then coins=coins+1
         elseif fault=="marks"then f.host.imprints[1].level=5
         elseif fault=="identity"then b.rosterUnits[1]={}
         end
         local result=proof.observe(42,j==#queue or fault=="early")
         if result then return result end
         assert(not proof.observe(42,false))
      end
   end
   local ok,result=pcall(run)
   if not ok then return W.json({error=result})end
   return W.json({info=proof.info,steps=steps,receipt=assert(result)})
end

function testLocks(fault)
   W.b={mode="spin"};W.limit=8;W.wave=45
   coins=300;jungsu=11
   ui={_spinPrice=100,_itemPurchased={},_equippedCoreRects={{inst={id="15"}}}}
   slot={grid={{"W","W","W"},{"D","D","S"},{"A","A","A"}}}
   local f=holdField(21)
   local t={}
   local function plan()
      local v,team,raw=W.view()
      local a=E.vanguard.absorb(v,team,nil,false)
      return W.protectGroup(t,v,team,raw,a,false,.4)
   end
   local group,change=plan()
   assert(not group and not change,"First Bloodline absorption grouped")
   t.absorbed=true
   local _,_,raw=W.view()
   local history={}
   f.phantom.absorbLocked=true
   assert(not pcall(W.lockProof,f.phantom,false))
   for j=1,10 do
      group,change=plan()
      if group then break end
      local ref=raw[change.id]
      local p=W.lockProof(ref,change.enabled)
      assert(p.guard()and p.info.enabled and not p.info.before and not p.ack())
      if fault=="late"then
         W.b.imprintModal={}
         assert(not p.guard())
         return
      end
      ref.absorbLocked=true
      if fault=="changed"then
         f.phantom.absorbLocked=nil
         assert(not pcall(p.ack));return
      elseif fault=="missing"then
         W.b.rosterUnits[1]=f.extra
         assert(not pcall(p.ack));return
      end
      local result=assert(p.ack())
      assert(not p.guard()and result.id==p.info.id and result.locked and result.count==p.info.count)
      history[#history+1]=result.id
   end
   assert(group and #history==#group.plan.protect-1 and f.reserve.absorbLocked)
   assert(not f.host.absorbLocked and not f.follower.absorbLocked)
   local v,team,list=W.view()
   local a={victim=W.id(f.reserve),reason="reserve"}
   group,change=W.protectGroup(t,v,team,list,a,false,.4)
   assert(not group and not change.enabled and change.id==a.victim)
   local proof=W.lockProof(f.reserve,false)
   assert(proof.guard())
   f.reserve.absorbLocked=false
   assert(proof.ack().locked==false and not pcall(W.lockProof,f.reserve,false))
   group,change=W.protectGroup(t,v,team,list,a,false,.4)
   assert(not group and not change)
   f.reserve.absorbLocked=true
   assert(not pcall(W.protectGroup,t,v,team,list,a,false,.4))
   t.individual=true
   group,change=plan()
   assert(not group and not change)
end
