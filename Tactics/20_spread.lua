-- One reduced-resource bootstrap challenge. Keep Overlord, Majesty,
-- Transfer, Execute and Relentless on a single Seraph. Give each High Elf
-- one Earthquake donor. No Timeless and no inherited follower.
do
suites.spread=function()
 return Journey.profile("nudge","full",function(create)
    return seeded(217,function()
       local s=create({map=42})
       local r={map=s.b.endless.seed,first=581,last=581,frame_limit=32000,jumps={},stages={}}
       local t=late.lean()
       for i=2,8 do t[i]={"A03","blind",{"earthquake",1}}end
       late.train(s,r,t)
       r.stages[1]=late.drive(s,581,r.frame_limit,true)
       return r
    end)
 end)
end
end
