-- Offline explanation of the exact action returned by the deployed policy.
-- The caller binds the pure JSON encoder and supplies one observation.
do
local V,T,C,B=Expedition.vanguard,Expedition.transfer,Expedition.choices,Expedition.book
function explainRoster(v)
   local c=V.context(v.wave,v.equipment,v.pressure,v.classes)
   v.context=c;v.used=0;v.review={}
   local lookup={}
   for _,u in ipairs(v.units)do
      assert(not lookup[u.id],"Duplicate physical body")
      lookup[u.id]=u
      if not u.follower then
         V.branch(u,c.classes)
         u.signature=T.signature(u)
         v.used=v.used+T.cost(u)
      end
   end
   local t=V.roster(v)
   local a=V.absorb(v,t,nil,true)
   local info={wave=v.wave,pressure=c.pressure,used=v.used,limit=v.limit,late=not not t.late,
               baseline=t.base or V.power(c,t.paid),carry=t.hero and t.hero.id,
               reserve=t.reserve and t.reserve.id,units={},proposals=#v.review}
   for _,u in ipairs(t.paid)do
      local p=V.actor(u,c)
      local f=p.form
      local nextKey=f.children[1]
      local retained,level,lunch=T.inheritance(u)
      local cost=T.cost(u)
      info.units[#info.units+1]={id=u.id,name=f.name,form=f.code,rank=u.rank,level=u.level,
         reach=p.reach,side=p.ranged and "back"or "front",cost=cost,signature=u.signature,
         nextLevel=nextKey and B.forms[nextKey].minimum,role=t.keep[u.id]or "spare",
         inherited=retained,body=level,lunch=lunch,baseTransfer=1+level+retained+lunch,
         damageEstimate=p.damage,wallEstimate=p.wall,imprints=u.imprints,capacity=T.capacity(u)}
   end
   if a then
      local u,d=lookup[a.receiver],lookup[a.victim]
      local mode,slot=C.imprint(u,d.signature,a.imprints,T.capacity(u))
      local x,g=T.apply(u,d,mode,slot)
      local forms={}
      for i,y in ipairs(T.reachable(x))do forms[i]=T.form(y).code end
      info.action={kind="intake",donor=d.id,recipient=u.id,recipientLevel=u.level,reason=a.reason,
                   request=mode,slot=slot,transfer=g,afterLevel=x.level,reachable=forms,
                   estimate=a.power,score=a.score,depth=a.depth,follow=a.follow,
                   projectedForm=a.form,projectedLevel=a.level}
   else info.action={kind="hold"}end
   return json(info)
end
end
