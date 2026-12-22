-- Reusable field with a full recipient, an extra Prism, a seal reserve,
-- five support archers, a follower, and six equivalent conversions.
local W,E=TestWatch,TestExpedition
local function mark(id,level)return {id=id,level=level or 5}end
function holdField(n)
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
      return queue
   end
   local function remove(donor)
      for i,u in ipairs(b.rosterUnits)do
         if u==donor then
            table.remove(b.rosterUnits,i);table.remove(b.rosterSymbols,i)
            host.absorbLV=host.absorbLV+2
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
   local f=holdField(6)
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
   if fault=="unlock"then f.reserve.absorbLocked=false
   elseif fault=="donor"then f.donors[4].absorbLocked=true
   elseif fault=="changed"then f.donors[3].absorbLV=2
   elseif fault=="swapped"then b.rosterUnits[1]=f.extra
   elseif fault=="queue"then
      local old=f.mass.victims
      f.mass.victims=function(...)
         local list=old(...); list[2]=f.extra;return list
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
