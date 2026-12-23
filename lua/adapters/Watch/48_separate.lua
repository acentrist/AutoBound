-- The native picker can keep selecting a third unit on a crowded field.
-- Only a held donor which has never been dropped can be put back.
do
local area=Expedition.deployment
local function snapshot()
   local locks={}
   for i,u in ipairs(W.b.rosterUnits)do locks[i]=not not u.absorbLocked end
   return W.json({field=W.field(),locks=locks,gold=coins,essence=jungsu})
end
local function unchanged(r)
   return W.b.mode=="spin"and not W.b.imprintModal and not r.donor._held and not r.host._held
          and snapshot()==r.state
end
function W.returnDonor(p,host)
   local miss=assert(p.unmatched)
   local donor=assert(p.held)
   local other
   for _,u in ipairs(W.b.rosterUnits)do
      if miss.other and W.knownId(u)==miss.other and u~=donor and u~=host then other=u end
   end
   assert(p.mayReturn and other and miss.contacts>0,"No matching absorption target")
   assert(not p.up and W.b.absorbMode and not W.b.imprintModal,"Cannot return a dropped donor")
   local r={donor=donor,host=host,other=other,state=snapshot(),intent=W.json(p.info)}
   W.release()
   assert(donor.x==p.originX and donor.y==p.originY and unchanged(r),"Donor return changed the field")
   p.returned=r
   return "return",true
end
function W.confirmReturn(t,r,host,donor,info)
   assert(not t.separate and r.host==host and r.donor==donor and W.b.absorbMode
          and unchanged(r),"Unconfirmed donor return")
   t.separate=r
   return {returned=true,victim=info.victim,receiver=info.receiver,signature=info.signature,
           count=#W.b.rosterUnits,other=W.id(r.other)}
end
-- Find an interior point clear of the obstruction and as far from
-- the rest of the roster as possible. This is a temporary placement.
local step,obstructionGap,moveDistance,clearance=4,40,20,12
local function space(r)
   local best,px,py=-1
   for y=area.top+area.inset,area.bottom-area.inset,step do
      for x=area.left+area.inset,area.right-area.inset,step do
         if (r.other.x-x)^2+(r.other.y-y)^2>=obstructionGap^2 and (r.host.x-x)^2+(r.host.y-y)^2>=moveDistance^2 then
            local gap=math.huge
            for _,u in ipairs(W.b.rosterUnits)do
               if u~=r.host then gap=math.min(gap,(u.x-x)^2+(u.y-y)^2)end
            end
            if gap>best then best,px,py=gap,x,y end
         end
      end
   end
   assert(best>=clearance^2,"No clear space for the receiver")
   return px,py
end
function W.separateReceiver(r)
   local u=r.host
   assert(not W.b.absorbMode and unchanged(r),"Changed field before separating receiver")
   local x,y=space(r)
   W.present("separate receiver")
   W.issue("place","roster",{id=W.id(u),x=x,y=y,role="separate",donor=W.id(r.donor),
                             other=W.id(r.other)},function()
      assert(unchanged(r)and not W.b.absorbMode and (u.x-x)^2+(u.y-y)^2<=area.radius^2,
             "Receiver placement missed")
      -- A visible toggle was ignored 0.33 s after disabling absorption.
      -- Give this exceptional placement a full landing before enabling it.
      r.readyAt=W.clock()+1.2
      return {id=W.id(u),x=u.x,y=u.y}
   end,function()
      return not W.b.absorbMode and not W.b.imprintModal and snapshot()==r.state
   end)
   return true
end
function W.checkRetry(r,host,donor,info)
   assert(r.host==host and r.donor==donor and r.readyAt and W.clock()>=r.readyAt and unchanged(r)
          and r.intent==W.json(info),"Absorption changed after separating receiver")
end
function W.checkSeparation(r,name,info)
   local enabling=r.readyAt~=nil
   local toggle=name=="absorb_mode"and info.enabled==enabling
   local place=name=="place"and not enabling and info.role=="separate"and info.id==W.id(r.host)
   local retry=name=="absorb_drag"and enabling and r.intent==W.json(info)
   assert((toggle or place or retry)and unchanged(r),"Interrupted receiver placement")
end
end
