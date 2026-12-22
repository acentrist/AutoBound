-- Five alternatives, including the reference, and a repeat. Reconstruct
-- eight supplied paid units. W999 only supplies followers. No altered
-- health, clocks or contact after W1000 starts.
do
local case=assert(Expedition.sample)
local function marks()
   local pool=donorTypes()
   local needed={block=5,timeless=5}
   for _,u in ipairs(case.bodies)do
      for _,m in ipairs(u.imprints)do needed[m.id]=m.level end
   end
   local cache={}
   for _,id in ipairs(sortedKeys(needed))do
      local list={}
      for n=1,needed[id]do list[n]=assert(pool[id])end
      local _,a=intakeSequence({"W","prism"},list)
      local item=assert(a.imprints[1])
      assert(item.id==id and item.level==needed[id],"Wrong cached mark")
      cache[id]=copy(item)
   end
   return cache
end

local function supply(s,cache,arm)
   local b=s.b
   local defs=module("data.awakening").units
   local selected={}
   s.rect=StageField.configure(b,s.ui)
   s.phase="fixture"
   s.promoteChoice=function()error("Unexpected promotion")end
   s.awakenChoice=function(a,hand)
      hand[1]=assert(selected[a][A.stage(a)+1],"Missing supplied awakening")
      return 1
   end
   local function spawn(sym,grade,def,traits)
      local i=#b.rosterUnits+1
      b:spawn(sym,1,{grade=grade,rankOverride=def and 3 or 1,subclass=def and def.key,
                     subclassKey=def and def.key,subclassName=def and def.name})
      local meta=assert(b.rosterSpawnMeta[i])
      meta.rankOverride=def and 3 or 1
      meta.randomOptions={};meta.randomOption=nil
      for j,t in ipairs(traits or{})do meta.randomOptions[j]=Expedition.fixtureOption(t)end
      meta.randomOption=meta.randomOptions[1]
      for j=1,6 do s.tick(1/60)end
      return assert(b.rosterUnits[i])
   end
   for i,source in ipairs(case.bodies)do
      local owner=i==3 and arm=="deadeye"and"A04"or source.owner
      local a=spawn(source.symbol,source.grade,assert(defs[owner]),source.traits)
      assert(A.identity(a)==owner and a.rank==3,"Changed class "..owner)
      selected[a]=source.chosen
      -- A single supplied high-level donor replaces thousands of intakes.
      -- HP rounding and any kill history can differ from W950.
      local v=spawn("A","normal")
      v.absorbLV=math.max(1,(source.level-2)*3)
      Journey.consume(s,{},a,v,{})
      assert(a.absorbLV==source.level,"Different level for "..owner)
      a.imprints={}
      for j,m in ipairs(source.imprints)do a.imprints[j]=copy(cache[m.id])end
   end
   K.importState({})
   for _,id in ipairs(case.held)do K.select(copy(assert(K.getById(id))),b)end
   for j,z in ipairs(case.gear)do
      local item=copy(assert(I.getById(z.id)))
      item.level=z.level;s.ui._itemPurchased[j]=item
   end
   -- late.drive normally places an all-archer formation. Restore the
   -- recorded paid positions immediately before the game accepts entry.
   local enter=s.enter
   s.enter=function(rect)
      for i,p in ipairs(case.positions)do
         local x=assert(b.rosterUnits[i])
         x.x,x.y=b:clampToRosterArea(p[1],p[2])
      end
      return enter(rect)
   end
   return {}
end

local function scenario(create,cache,arm)
   local s
   seeded(1171,function()
      s=create({map=case.map})
      return supply(s,cache,arm)
   end)
   local b,tick=s.b,s.tick
   s.tick=function(dt)
      for _,x in ipairs(b.allies)do
         x.x=x.rosterIndex==6 and 395 or 65;x.y=205
      end
      for _,e in ipairs(b.enemies)do
         if e.hp>0 then e.x=421;e.y=205;e.hp=1;e.blindT=3;e.stunT=3 end
      end
      tick(dt)
   end
   local setup=seeded(217,late.drive,s,999,3000,true)
   s.tick=tick
   assert(setup.result and setup.result.victory and #setup.post.followers==4,"Expected four recruits")
   if arm=="warm"then return {setup=setup.result,entrants=setup.post.followers}end
   local r={arm=arm,setup=setup.result,entrants=setup.post.followers,paid={},
            attacks={moving=0,stopped=0},lastStop=0,preStop=0}
   seeded(217,function()Journey.transition(s.up,s.ui,true,999,nil,I.offer);return {}end)
   if arm=="timeless"or arm=="block"then
      local x=b.rosterUnits[2]
      assert(x.imprints[2].id=="poison")
      x.imprints[2]=copy(cache[arm])
   elseif arm=="heart"then
      assert(s.ui._itemPurchased[7].id=="11")
      local x=copy(assert(I.getById("48")))
      assert(x.maxLevel==1)
      x.level=1;s.ui._itemPurchased[7]=x
   end
   r.held=Journey.owned()
   for i,x in ipairs(case.bodies)do
      local q=Journey.describe(s,b.rosterUnits[i])
      q.id=x.id -- Label the supplied slot with the source body ID.
      local wanted=copy(x)
      if i==3 and arm=="deadeye"then wanted.owner="A04"end
      if i==2 and (arm=="timeless"or arm=="block")then wanted.imprints[2]={id=arm,level=5}end
      assert(json(q)==json(wanted),"Changed paid unit "..x.id.." "..json(q))
      r.paid[i]=q
   end
   local i=0
   local function watch(set)
      local f=A.afterDamage
      set(A,"afterDamage",function(field,x,e,n,o,...)
         if field==b and x and x.isShadowMinion and e and e.isBoss and n and n>0 then
            addCount(r.attacks,(b.timeStopT or 0)>0 and "stopped"or"moving")
            r.firstSwing=r.firstSwing or i;r.lastSwing=i
         end
         return f(field,x,e,n,o,...)
      end)
   end
   s.tick=function(dt)
      i=i+1
      if i%480==0 then love.event.pump()end
      if (b.timeStopT or 0)>0 then r.preStop=r.preStop+1 end
      tick(dt)
      if (b.timeStopT or 0)>0 then
         r.firstStop=r.firstStop or i
         r.lastStop=i
      end
   end
   substituted(watch,function()r.gate=seeded(8101,late.drive,s,1000,54000,false)end)
   return r
end
suites={counterplay=function()
   local cache=marks()
   local out={}
   -- The first recruitment after launch has a different trait sequence.
   -- Keep that W999 record outside all measured W1000 conditions.
   local warm=Journey.profile("blast","full",function(create)return scenario(create,cache,"warm")end)
   local arms=copy(case.arms);arms[#arms+1]="heart"
   for _,arm in ipairs(arms)do
      status("counterplay "..arm)
      local ok,r=xpcall(function()
         return Journey.profile("blast","full",function(create)return scenario(create,cache,arm)end)
      end,debug.traceback)
      if not ok then status(tostring(r));error(r)end
      out[#out+1]=r
   end
   return {warm=warm,trials=out}
end}
end
