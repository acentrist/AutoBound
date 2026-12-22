-- Follow the same surviving shadow across an Overlord increase. Use one
-- controlled victim per wave so an older follower cannot be displaced by
-- capacity. All extra donors are supplied at rank one after the first fight.
do
suites={}
local function recipe()
 local t=late.lean()
 for i=2,8 do t[i]={"A03","blind",{"earthquake",1}}end
 return t
end
local function receipt(s)
 local b=s.b
 local units={}
 for i,x in ipairs(b.rosterUnits)do
    if x.isShadowMinion then
       local key=tostring(Journey.identity(s,x))
       units[key]={kind=x.kind,index=i,base=take(x.shadowBaseStats,"atk hp aspd"),
                   stats=take(x.stats,"atk hp aspd distance"),trait=(x.randomOption or{}).id}
    end
 end
 return {shadows=units,main=Journey.describe(s,b.rosterUnits[1]),paid=b:getOwnedUnitCount()}
end
local function contact(s,w,skip)
 local tick=s.tick
 local selected
 s.tick=function(dt)
    local b=s.b
    for _,x in ipairs(b.allies)do x.x=x.rosterIndex==1 and 395 or 65;x.y=205 end
    if not selected and #b.enemies>0 then
       selected=b.enemies[1]
       b.enemies={selected}
    end
    for _,e in ipairs(b.enemies)do
       if e.hp>0 then e.x=421;e.y=205;e.hp=1;e.blindT=3;e.stunT=3 end
    end
    return tick(dt)
 end
 local q=late.drive(s,w,3000,skip)
 s.tick=tick
 assert(q.result and q.result.victory,"Contact failed")
 Journey.transition(s.up,s.ui,true,w,nil,I.offer)
 return {wave=w,entry=q.friends,enemy=late.enemies(selected),after=receipt(s),ready=q.can}
end
local function grant(s,sym)
 local b=s.b
 local k=#b.rosterUnits+1
 b:spawn(sym,1,{grade="prism"})
 local meta=b.rosterSpawnMeta[k]
 meta.randomOption=nil;meta.randomOptions={}
 for j=1,6 do s.tick(1/60)end
 local v=b.rosterUnits[k]
 assert(v and v.sym==sym and v.grade=="prism" and v.rank==1,"Prism delivery changed")
 local steps={}
 Journey.consume(s,{branch=1},b.rosterUnits[1],v,steps)
 return {steps=steps,after=receipt(s)}
end
local function arm(create,apply)
 local s=create({map=42})
 local r={map=s.b.endless.seed,apply=apply,contacts={},grants={}}
 late.train(s,r,recipe())
 for j=1,3 do
    r.contacts[j]=seeded(413+j,contact,s,1196+j,j==1)
    if apply and j<3 then
       r.grants[j]={duelist=grant(s,"D"),warrior=grant(s,"W")}
    end
 end
 return r
end
suites.upgrades=function()
 local out={}
 for _,k in ipairs({"control","increase"})do
    out[k]=Journey.profile("nudge","full",function(create)
       return seeded(217,arm,create,k=="increase")
    end)
 end
 return out
end
end
