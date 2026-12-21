-- Supply one rank-one body per step. Consume it before the next grant.
-- The slot count may go over the limit during preparation. Check the
-- actual admission guard after all transfers and choices have settled.
do
function late.plan()
 local t={{"A09","overlord","majesty","transfer","execute","timeless"}}
 for j=2,3 do t[j]={"A09","blind","bash","timeless","relentless","earthquake"}end
 for j=4,8 do t[j]={"A03","blind",j<=5 and"earthquake"or"bash"}end
 return t
end
-- Change the whole resource constraint once. One recruiting Seraph with
-- no time stop and seven two-slot controllers. Keep the same eight items.
function late.lean()
 local t={{"A09",{"overlord",3},{"majesty",1},{"transfer",4},"execute","relentless"}}
 for j=2,8 do
    t[j]={"A03","blind",j<=5 and {"earthquake",1}or "bash"}
 end
 return t
end
late.gear={"07","32","38","44","53","01","48","51"}
function late.train(s,r,plan)
 local opts={branch=1,traits={"28","07","03","10","21","19","15","09","16"}}
 local b,ui=s.b,s.ui
 local defs=module("data.awakening").units
 local pool=donorTypes()
 s.rect=StageField.configure(b,ui)
 r.units={};r.supply={};r.peak=0;r.limit=s.info.getMaxUnitBonus+5
 r.inventory=_G.getItemInventoryCapacity()
 local function spawn(sym,grade)
    local k=#b.rosterUnits+1
    b:spawn(sym,1,{grade=grade})
    local meta=b.rosterSpawnMeta[k]
    meta.randomOption=nil;meta.randomOptions={}
    for j=1,6 do s.tick(1/60)end
    local x=assert(b.rosterUnits[k],"Missing grant "..k)
    assert(x.rank==1 and x.sym==sym and x.grade==grade,"Unexpected grant "..k)
    addCount(r.supply,sym.."/"..grade)
    r.peak=math.max(r.peak,b:getOwnedUnitCount())
    return x
 end
 for i,entry in ipairs(plan)do
    local key=entry[1]
    local d=assert(defs[key])
    local a=spawn(d.sym,d.grade)
    local q={target=key,initial=Journey.describe(s,a),steps={},promotions={}}
    r.units[i]=q
    local function feed(sym,grade)
       local v=spawn(sym,grade)
       local steps={}
       Journey.consume(s,opts,a,v,steps)
       for _,ev in ipairs(steps)do
          if ev.kind=="intake"then
             local t=take(ev,"tag request action preview bonus extra")
             t.level=ev.after.level;t.grade=ev.victim.grade;t.symbol=ev.victim.symbol
             q.steps[#q.steps+1]=t
          else
             q.promotions[#q.promotions+1]=ev
          end
       end
    end
    for j=2,#entry do
       local id,n=entry[j],5
       if type(id)=="table"then id,n=unpack(id)end
       assert(n>=1 and n<=5,"Invalid imprint level")
       local p=assert(pool[id])
       for copyNumber=1,n do feed(p[1],p[2])end
       assert(a.imprints[j-1].id==id and a.imprints[j-1].level==n,"Missing "..id)
    end
    while a.rank<3 do
       assert(#q.steps<40,"Missing promotion")
       feed("H","normal")
    end
    q.final=Journey.describe(s,a)
    assert(#q.final.imprints==#entry-1,"Unexpected transfer")
    for j,imp in ipairs(q.final.imprints)do
       local id,n=entry[j+1],5
       if type(id)=="table"then id,n=unpack(id)end
       assert(imp.id==id and imp.level==n,"Lost "..id)
    end
    assert(q.final.owner==key,"Expected "..key.." obtained "..tostring(q.final.owner))
 end
 r.gear={}
 for j,id in ipairs(late.gear)do
    local item=copy(assert(I.getById(id)))
    item.level=item.maxLevel
    ui._itemPurchased[j]=item
    r.gear[j]=take(item,"id level")
 end
 r.paid=b:getOwnedUnitCount()
 r.ready=s.env.__slotCanStartBattleNow()
 r.profile=take(s.info,"getMaxUnitBonus getItemInventoryAdd getBaseHPBonus getAwakeningUnlocked")
 r.held=Journey.owned()
 assert(r.paid<=r.limit and #r.gear<=r.inventory,"Over capacity")
end
end
