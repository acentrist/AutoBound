-- Occupied roster slots, actual bodies and permission to add Heavyweight.
do
suites.slot_limits=function()
 local rows={}
 for bonus=0,3 do
   withGates({getMaxUnitBonus=bonus},function()
     for n=0,10 do
       for heavy=0,math.min(3,n)do
         local b,ui=field(41)
         b.sandboxMode=false
         local h=Z.heavyweight
         for i=1,n do
            b.rosterUnits[i]={sym="W",grade="prism",randomOptions=i<=heavy and {{id="32"}} or {}}
         end
         local u=b.rosterUnits[n]or{sym="W"}
         local row={bonus=bonus,n=n,heavy=heavy,bodies=b:getActualUnitCount(),slots=b:getOwnedUnitCount(),
             cost=h.slotCost(u),allowed=h.canAcquire(b,u),first=h.canAcquire(b,b.rosterUnits[1] or u)}
         row.room=Q.rosterRoom({event="rank3"},{battlefield=b,roster=b.rosterUnits})
         row.without=Q.rosterRoom({event="rank3"},{battlefield=b,roster={}})
         rows[#rows+1]=row
       end
     end
   end)
 end
 return rows
end
end
