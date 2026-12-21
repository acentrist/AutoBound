-- A resource projection. New bodies and shop purchases are supplied from
-- recorded receipts. No future body is passed to the decision functions.
do
local V,T,C=Expedition.vanguard,Expedition.transfer,Expedition.choices
function projectSupply(rows)
   local units,seen,results={},{},{}
   local function add(group,r)
      local first=#units+1
      for _,u in ipairs(group)do
         assert(u.rank==1 and u.level>=1 and not seen[u.id],"Bad grant")
         seen[u.id]=true
         u.signature=T.signature(u)
         units[#units+1]=u
      end
      -- Rank-one stone rewards can arrive at either promotion threshold.
      for i=first,#units do
         units[i]=V.project(units[i],V.context(r.wave,r.gear,r.pressure),units)
      end
   end
   for w,r in ipairs(rows)do
      assert(w==r.wave,"Missing supply wave")
      local out={wave=w,added=0,intakes={},spent=0}
      results[w]=out
      for _,group in ipairs(r.extra)do
         add(group,r)
         out.added=out.added+#group
      end
      local function view(x)
         local v={units=units,used=0,limit=8,seal=x.seal,hammer=x.hammer,grid=x.grid,
                  spore=x.spore,double=x.double,gold=x.gold,price=x.price,
                  harvest=true,guard=true,knight=true,bastion=true}
         v.context=V.context(w,r.gear,r.pressure)
         for _,u in ipairs(units)do v.used=v.used+T.cost(u)end
         return v,V.roster(v)
      end
      local function reduce(x,deploy,plan)
         local v,t=view(x)
         local d
         if plan then
            d=V.redeem(t,plan)
            if not d then return end
         end
         local a=V.absorb(v,t,d,deploy)
         if not a then
            assert(plan or v.used<=8,"No available slots")
            return
         end
         local j,k
         for i,u in ipairs(units)do
            if a.receiver==u.id then j=i elseif a.victim==u.id then k=i end
         end
         local u,food=assert(units[j]),assert(units[k])
         local op,slot=C.imprint(u,food.signature,a.imprints,T.capacity(u))
         local y,g=T.apply(u,food,op,slot)
         units[j]=V.project(y,v.context,t.paid,food)
         table.remove(units,k)
         out.intakes[#out.intakes+1]={recipient=u.id,donor=food.id,level=y.level,reason=a.reason}
         out.spent=out.spent+1
         return true
      end
      local v,t=view(r.spins[1])
      local plan=V.spin(v,t)
      for i,spin in ipairs(r.spins)do
         if i==plan.bet then reduce(spin,false,plan)end
         while reduce(spin,false)do end
         add(spin.join,r)
         out.added=out.added+#spin.join
      end
      while reduce(r.final,true)do end
      local final,team=view(r.final)
      out.slots=final.used
      out.hero=team.hero and team.hero.id
      out.training=team.apprentice and team.apprentice.id
      out.line={}
      for _,u in ipairs(units)do
         out.line[#out.line+1]={id=u.id,level=u.level,rank=u.rank,owner=u.owner,form=T.form(u).code}
      end
   end
   return json(results)
end
end
