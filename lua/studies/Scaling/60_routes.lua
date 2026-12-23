-- A large secondary hit only helps the gate if a legal second target
-- exists or if the engine can route the damage back to the first target.
do
local q=Scaling
local hands={
   direct={},
   spread={"transfer"},
   soul={"soul_split"},
   combined={"soul_split","transfer"},
   bounce={"chain"},
   bounce_soul={"chain","soul_split"},
   echo={"volley"},
   repeated={"volley","transfer","chain"},
}
local function contact(c,hand,mode,t)
   local w=mode=="gate"and 1000 or 1001
   local b=q.roster({"A09"})
   for i,key in ipairs(hands[hand])do b.rosterUnits[1].imprints[i]=copy(c[key])end
   local a,e,v=q.start(b,w)
   local u=a[1]
   if w==1001 then
      assert(v and v~=e and not e.isBoss,"Expected a normal pair")
      b.enemies={e,v}
   else
      assert(e.isBoss,"Missing gatekeeper")
      v=nil
   end
   local hp=t==0 and 1e8 or 1e22
   FX.protect(e,hp)
   if v then FX.protect(v,hp)end
   FX.protect(u,1e7)
   b._waveTimeAcc=t
   local r={mode=mode,wave=w,hand=hand,time=t,marks=hands[hand],target=e.kind,
            side=v and v.kind,sideHits={},sideInputs={},soulTicks=0,soulContacts={}}
   local gap=mode=="near"and 24 or 96
   local function step()
      u.x=375;u.y=240;u.dmg=1000
      e.x=455;e.y=240;e.stunT=3;e.blindT=3
      if v then v.x=e.x+gap;v.y=240;v.stunT=3;v.blindT=3 end
   end
   q.trace(b,e,u,nil,r,560,step,function()
      for _,y in ipairs(b.enemies)do
         if y.isSoulSplit then r.soulTicks=r.soulTicks+1 end
      end
   end)
   r.secondary=v and v.hp
   return r
end
function q.routes(emit,c)
   for _,key in ipairs(sortedKeys(hands))do
      for _,mode in ipairs({"near","far","gate"})do
         for _,t in ipairs({0,416})do
            emit("route/"..key.."/"..mode.."/"..t,contact,c,key,mode,t)
         end
      end
   end
end
end
