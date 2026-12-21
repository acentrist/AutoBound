-- One sensitivity check beyond the projected overtime crossover. Prepare
-- real followers using forced final contacts in the preceding wave. Restore
-- the unmodified battle tick before admission to the measured gatekeeper.
do
suites={}
local function challenge(create)
 local s=create({map=42})
 local b=s.b
 local t=late.lean()
 for i=2,8 do t[i]={"A03","blind",{"earthquake",1}}end
 local r={map=b.endless.seed,first=1199,last=1200,jumps={},frame_limit=75800,stages={},timeline={},
          intervention={wave=1199,hp=1,position=true,heldStatus=true}}
 late.train(s,r,t)
 local tick=s.tick
 s.tick=function(dt)
    for _,x in ipairs(b.allies)do
       x.x=x.rosterIndex==1 and 395 or 65;x.y=205
    end
    for _,e in ipairs(b.enemies)do
       if e.hp>0 then
          e.x=421;e.y=205;e.hp=1;e.blindT=3;e.stunT=3
       end
    end
    return tick(dt)
 end
 local q=late.drive(s,1199,3000,true)
 s.tick=tick
 q.intervention=true
 r.stages[1]=q
 assert(q.result and q.result.victory and #q.post.followers>0,"No preconditioned followers")
 q.refresh=Journey.transition(s.up,s.ui,true,1199,nil,I.offer)
 q.after=Journey.snapshot(s)
 status("gatekeeper W1200, entrants "..#q.post.followers)
 local nextSample=0
 local index=0
 local function sample(dt)
    tick(dt)
    index=index+1
    local sec=b._waveTimeAcc or 0
    if b.mode=="battle"and (sec>=nextSample or not r.cap and Z.overtime.damageMul(b)>=1e9)then
       for _,e in ipairs(b.enemies)do
          if e.isBoss then
             local point={tick=index,seconds=sec,hp=e.hp,maxhp=e.maxhp,
                          blind=e.blindT or 0,stun=e.stunT or 0,stop=b.timeStopT or 0,
                          multiplier=Z.overtime.damageMul(b),actors=#b.allies,enemies=#b.enemies}
             if not r.cap and point.multiplier>=1e9 then r.cap=point end
             r.timeline[#r.timeline+1]=point
             if sec>=nextSample then nextSample=nextSample+10 end
             break
          end
       end
    end
 end
 s.tick=sample
 local result=late.drive(s,1200,r.frame_limit,false)
 s.tick=tick
 r.stages[2]=result
 return r
end
suites.gatekeeper=function()
 return Journey.profile("nudge","full",function(create)return seeded(217,challenge,create)end)
end
end
