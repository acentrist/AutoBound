-- Matched, time-limited openings. Train the same recipients on the same
-- public stream, then mask signatures without changing the level budget.
-- This is an intervention. Missing signatures are never reassigned.
do
suites={}
local function opening(label,arm)
 return Journey.profile("nudge","full",function(create)
    local s
    local q=seeded(217,function()
       s=create({map=42})
       local r={arm=arm,map=s.b.endless.seed,removed={},line={}}
       late.train(s,r,late.plan())
       return r
    end)
    for j,x in ipairs(s.b.rosterUnits)do
       for i=#x.imprints,1,-1 do
          local k=x.imprints[i].id
          if (k=="timeless"and (arm=="quake"or arm=="neither")) or
             (k=="earthquake"and (arm=="stop"or arm=="neither")) then
             q.removed[#q.removed+1]={index=j,id=k,level=x.imprints[i].level}
             table.remove(x.imprints,i)
          end
       end
       q.line[j]=Journey.describe(s,x)
    end
    q.battle=seeded(label,late.drive,s,581,1800,true)
    return q
 end)
end
suites.openings=function()
 local out={}
 for _,label in ipairs({217,223,227,229,233,239,241,251})do
    for _,arm in ipairs({"both","stop","quake","neither"})do
       local key=tostring(label).."/"..arm
       status("opening "..key)
       out[key]=opening(label,arm)
    end
 end
 return out
end
end
