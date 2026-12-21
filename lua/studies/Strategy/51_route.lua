-- Preserve the same battlefield across scheduled waves. A jump is always
-- explicit. Consecutive waves use the ordinary admission and reward callbacks.
do
function late.route(create,first,last,checkpoints,cap,plan)
 local s=create({map=42})
 local b=s.b
 local r={map=b.endless.seed,stages={},jumps=checkpoints,first=first,last=last,limit=cap}
 late.train(s,r,plan)
 local function battle(w,skip)
    status("route W"..w)
    local q=late.drive(s,w,cap,skip)
    r.stages[#r.stages+1]=q
    local won=q.result and q.result.victory and not q.over
    status("route W"..w.." "..tostring(q.mode).." "..tostring(q.t).." ticks, followers "..#q.post.followers.." HP "..tostring(q.final))
    if won then
       q.refresh=Journey.transition(s.up,s.ui,true,w,nil,I.offer)
       if b.endless.doorDepth then Journey.door(s,{door={"gold","essence","core","fate"}},q)end
       q.after=Journey.snapshot(s)
    end
    return won
 end
 for _,w in ipairs(checkpoints)do
    if not battle(w,true)then return r end
 end
 for w=first,last do
    if not battle(w,w==first and b.wave.id~=w-1)then break end
 end
 return r
end
suites.lean=function()
 return Journey.profile("nudge","full",function(create)
    return seeded(217,late.route,create,991,1001,{581,811,935},36500,late.lean())
 end)
end
suites.route=function()
 return Journey.profile("nudge","full",function(create)
    return seeded(217,late.route,create,991,1001,{581,811,935},36500,late.plan())
 end)
end
end
