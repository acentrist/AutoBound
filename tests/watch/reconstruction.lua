-- Rebuild only observed roster and HUD data. This fixture has neither the game
-- nor callbacks. None of its tables or functions ship in a Watch assembly.
local E,W=TestExpedition,TestWatch
local V,T,B,C=E.vanguard,E.transfer,E.book,E.choices
local objects={}
local function body(q)
   for i=#objects+1,q.id do
      local v={}
      objects[i]=v
      assert(W.id(v)==i)
   end
   local u=objects[q.id]
   u.isShadowMinion=q.follower
   if q.follower then
      u.kind=q.kind;u.shadowTier=q.tier;u.isBossFollower=q.boss;u.followerLeavesAtWave=q.leaves
   else
      u.sym=q.symbol;u.grade=q.grade;u.absorbLV=q.level;u.rank=q.rank
      u.imprints=q.imprints;u.randomOptions={};u.awakening={selected={}}
      for i=1,q.awakened or 0 do u.awakening.selected[i]="previous"end
      W.branches[q.id]=q.form or (q.owner and B.forms[B.owners[q.owner]].parent)
      for j,x in ipairs(q.traits)do
         u.randomOptions[j]={id=x.id,variant={value=x.value}}
      end
   end
   return u
end
local function same(x,y,key)
   assert(W.json(x)==W.json(y),key..": "..W.json(x).." vs "..W.json(y))
end
local function load(v)
   W.wave=v.wave;W.limit=v.limit;W.pressure=v.pressure;W.b={rosterUnits={}};W.turn={}
   coins=v.gold;freeSpinCredits=0;spinCost=v.price
   ui={_equippedCoreRects={},_itemPurchased=v.gear,virtual={W=640,H=360}}
   for _,key in ipairs({{"15","seal"},{"07","double"},{"26","hammer"},{"45","spore"}})do
      if v[key[2]]then ui._equippedCoreRects[#ui._equippedCoreRects+1]={inst={id=key[1]}}end
   end
   slot={grid={{},{},{}}}
   for j=1,9 do
      local s=v.grid:sub(j,j)
      slot.grid[math.ceil(j/3)][(j-1)%3+1]=s=="J"and "Joker"or s
   end
   for i,u in ipairs(v.units)do W.b.rosterUnits[i]=body(u)end
   local view,team,raw=W.view()
   same(view,v,"field")
   return view,team,raw
end
function comparePlan(record)
   local v=record.input
   local view,team=load(v)
   local choice=W.plan()
   local old=T.copy(view);old.context=team.context
   same(V.spin(view,TestPivot(old)),record.choice,"historical plan")
   return W.json({matched=W.json(choice)==W.json(record.choice),task=choice.task,
                  target=choice.target,donor=choice.donor})
end
-- The live queue can break ties by distance instead of ID. Run a second
-- legal order, with every family reversed after the selected donor. Check
-- both the next policy choice and the actual donor at every step.
local function alternate(view,t,plan,deploy)
   local v,rows,order=T.copy(view),{},{}
   v.context=t.context
   for _,u in ipairs(v.units)do rows[u.id]=u end
   local ids=plan.victims
   local start=2
   order[1]=ids[1]
   while start<=#ids do
      local stop=start
      while stop<#ids and rows[ids[stop+1]].grade==rows[ids[start]].grade do stop=stop+1 end
      for j=stop,start,-1 do order[#order+1]=ids[j]end
      start=stop+1
   end
   assert(E.hold.sameOrder(plan,order,rows))
   local host=rows[plan.receiver]
   local varied,lunch=false,false
   for i,id in ipairs(order)do
      local u=rows[id]
      assert(not t.keep[id])
      local selected=assert(V.absorb(v,t,nil,deploy))
      local d=assert(rows[selected.victim])
      assert(d.grade==u.grade and d.symbol==u.symbol and selected.receiver==host.id)
      local force=assert(V.absorb(v,t,id,deploy))
      assert(force.victim==id and force.receiver==host.id)
      local op,index=E.pilot.imprint(host,u,force.imprints,t.context)
      local after,effect=T.apply(host,u,op,index)
      assert(effect.kind=="convert")
      if u.grade~=plan.grade then varied=true end
      if effect.lunch>0 then lunch=true end
      local left={}
      for _,x in ipairs(v.units)do
         if x.id~=id then left[#left+1]=x.id==host.id and after or x end
      end
      rows[host.id],rows[id],host=after,nil,after
      v.units=left;v.used=v.used-T.cost(u)
      t=E.pilot.roster(v)
   end
   return host,varied,lunch
end
-- Recompute the visible adapter's decisions after every removal. Use the
-- archived roster as the starting point, including its cost and pressure.
-- The historical policy redirected W to D later and could train a sixth
-- archer in place of reserving an available D on a full board.
local function checkGroup(r)
   if r.reason=="reserve"then return end
   local deploy=r.reason=="train"
   local view,team,raw=load(r.input)
   local first=V.absorb(view,team,nil,deploy)
   local plan=E.hold.plan(view,team,first,deploy)
   if not plan then return end
   local other,varied,lunch=alternate(view,team,plan,deploy)
   local old=T.copy(view);old.context=team.context
   local historical=TestPivot(old)
   local original=V.absorb(view,historical,nil,deploy)
   assert(original.victim==r.victim.id and original.receiver==r.before.id)
   local changed=first.victim~=original.victim
   local reserved=changed and team.saved.D and team.saved.D.id==original.victim
   if reserved then
      assert(view.seal and not team.context.pressure and historical.task=="first_recruit")
      assert(#team.archers==5 and #historical.archers==6 and not historical.saved.D)
      local last=historical.archers[6]
      assert(T.mark(last,"earthquake")==0 and not team.keep[last.id]and team.free==0)
      assert(team.keep[original.victim]=="seal"and team.saved.D.grade=="normal")
   elseif changed then
      assert(view.wave>=90 and historical.task=="earthquake"and team.task=="recruits")
      assert(first.victim==historical.saved.W.id)
   end
   local expected,rewards,level={},{},plan.level
   for _,id in ipairs(plan.protect)do assert(not raw[id].isShadowMinion);expected[id]=true end
   for _,id in ipairs(plan.followers)do assert(raw[id].isShadowMinion);expected[id]=true end
   for _,item in ipairs(plan.rewards)do rewards[item.id]=item end
   for j,id in ipairs(plan.victims)do
      local a=V.absorb(view,team,nil,deploy)
      assert(a.victim==id and a.receiver==plan.receiver and not team.keep[id])
      local u,d=W.member(raw[a.receiver]),W.member(raw[id])
      local op,slot=E.pilot.imprint(u,d,a.imprints,team.context)
      local after,effect=T.apply(u,d,op,slot)
      assert(effect.kind=="convert"and effect.signature==d.signature)
      local reward=assert(rewards[id])
      assert(reward.gold==effect.gold and reward.essence==effect.essence and reward.gain==effect.net)
      rewards[id]=nil
      same(plan.marks,after.imprints,"hold marks")
      level=level+reward.gain
      assert(after.level==level and not expected[id])
      raw[u.id].absorbLV=after.level
      for i,obj in ipairs(W.b.rosterUnits)do
         if obj==raw[id]then table.remove(W.b.rosterUnits,i);break end
      end
      coins=coins+effect.gold
      view,team,raw=W.view()
      assert(not raw[id]and view.used==r.input.used-j)
   end
   expected[plan.receiver]=true
   for _,u in ipairs(view.units)do assert(expected[u.id]);expected[u.id]=nil end
   assert(not next(expected)and not next(rewards))
   same(W.member(raw[plan.receiver]),other,"equivalent reversed queue")
   return {count=#plan.victims,changed=changed,reserved=not not reserved,mixed=varied,lunch=lunch}
end
function compareIntake(test)
   local r,receipt=test.request,test.receipt
   local a,d=W.member(body(r.before)),W.member(body(r.victim))
   same(a,r.before,"host");same(d,r.victim,"donor")
   assert(T.capacity(a)==r.limit and r.count-1==receipt.count)
   local action,index=C.imprint(a,d.signature,r.order,r.limit)
   assert(action==r.action and index==r.pos,"Prompt mismatch")
   local q,yield=T.apply(a,d,action,index)
   same(q,receipt.member,"transfer")
   assert(yield.preview==receipt.expected and yield.signature==receipt.tag,"Wrong preview")
   local kind,slot=E.pilot.imprint(a,d,r.order,V.context(r.input.wave,r.input.gear,r.input.pressure))
   assert(kind==action)
   local nextUnit,proposed=T.apply(a,d,kind,slot)
   assert(proposed.net==yield.net and nextUnit.level==q.level)
   return W.json({kind=yield.kind,levels=yield.net,body=yield.body,lunch=yield.lunch,group=checkGroup(r),
                  changed=slot~=index,removed=slot and a.imprints[slot].id,old=index and a.imprints[index].id})
end
local function placement(view,team)
   local roles,counts={},{}
   for i,u in ipairs(view.units)do
      local role=team.keep[u.id]or(u.follower and "follower"or"spare")
      local group=(role=="follower"or role=="support")and role or "other"
      counts[group]=(counts[group]or 0)+1
      local x,y=V.position(team,u,counts[group])
      roles[i]={id=u.id,role=role,x=math.max(234,math.min(x,394)),y=math.max(174,math.min(y,244))}
   end
   return roles
end
function compareAdmission(test)
   local r,receipt=test.request,test.receipt
   local view,team,raw=load(r.input)
   local old=T.copy(view);old.context=team.context
   same(placement(view,TestPivot(old)),r.roles,"historical formation")
   local roles=placement(view,team)
   if W.json(roles)~=W.json(r.roles)then assert(team.task=="recruits","Unexpected formation change")end
   local targets,nominal=W.formation(view,team)
   same(nominal,roles,"formation before spacing")
   for i,p in ipairs(targets)do
      local a=roles[i]
      assert(p.role==a.role and p.id==a.id)
      assert((p.x-a.x)^2+(p.y-a.y)^2<=225)
      for j=1,i-1 do
         local q=targets[j]
         assert((p.x-q.x)^2+(p.y-q.y)^2>=324,"Overlapping input targets")
      end
   end
   local b=W.b
   b.rosterUnits={};b.allies={}
   for i,id in ipairs(receipt.entryIds)do
      local u=assert(raw[id])
      b.rosterUnits[i]=u
      b.allies[i]={rosterIndex=i,sym=u.isShadowMinion and "ENEMY_"..u.kind or u.sym,alive=true}
   end
   local ids,paid,entered=W.admission(view.units)
   same(ids,receipt.entryIds,"admission")
   local expected=0
   for _,u in ipairs(view.units)do if not u.follower then expected=expected+1 end end
   assert(#paid==expected,"Follower counted as paid")
   for _,actor in ipairs(paid)do assert(not actor.sym:match("^ENEMY_"))end
   b.allies[1].sym="wrong"
   assert(not pcall(W.admission,view.units),"Invalid actor accepted")
   if #b.rosterUnits>1 then
      b.rosterUnits[1]=b.rosterUnits[2]
      assert(not pcall(W.admission,view.units),"Invalid unit accepted")
   end
   return W.json({retired=#view.units-#ids,matched=W.json(roles)==W.json(r.roles),count=#roles,
                  lineup=W.lineup(entered),fighters=#paid})
end
function verifyRetirement()
   local guest={id=1,follower=true,boss=true,kind="Grimwolf Orc",tier="boss",leaves=80}
   local hero={id=2,symbol="W",traits={}}
   local archer={id=3,symbol="A",traits={}}
   W.wave=80
   W.b={rosterUnits={body(hero),body(archer)},allies={
      {sym="W",rosterIndex=1},{sym="A",rosterIndex=2}}}
   local ids,paid=W.admission({guest,hero,archer})
   same(ids,{2,3},"boss retirement")
   assert(#paid==2 and paid[1]==W.b.allies[1]and paid[2]==W.b.allies[2])
   W.wave=79
   assert(not pcall(W.admission,{guest,hero,archer}),"Early retirement accepted")
end
