-- Isolated supplied battles. Reuse only the observed entrants, recorded
-- promotion traits and gear, never a mutable object from a prior fight.
do
local fixed=assert(Expedition.sample)
local order={"majesty","earthquake","brace","lifesteal","bash","poison","shadow_clone","relentless","volley"}
local function option(x)
   for _,d in ipairs(R.catalog)do
      if d.id==x.id then
         local p=0
         for _,v in ipairs(d.variants)do
            if v.value==x.value then
               local o=assert(R.rollForId(x.id,function()return p+v.chance/2 end))
               assert(o.id==x.id and o.variant.value==x.value,"Unknown trait variant")
               return o
            end
            p=p+v.chance
         end
      end
   end
   error("Missing observed trait "..x.id)
end
local function configure(s,case)
   s.rect=StageField.configure(s.b,s.ui)
   s.phase="fixture"
   s.promoteChoice=function(m)
      local id=Journey.identity(s,m.ru)
      for _,x in ipairs(case.promotions)do
         if x.id==id and m.targetRank==x.rank then
            local o=assert(m.options[x.pos])
            assert(not o.locked)
            o.randomOption=option(x.trait)
            return x.pos
         end
      end
      -- A new promotion gets a real new hand. Use the first legal offer
      -- so no new trait is selected in light of the combat outcome.
      for j,o in ipairs(m.options)do if not o.locked then return j end end
      error("Missing promotion")
   end
   s.awakenChoice=function(u,hand)
      local id=Journey.identity(s,u)
      for _,x in ipairs(case.awakenings)do
         if id==x.id and x.slot==A.stage(u)+1 then
            hand[1]=x.choice
            break
         end
      end
      return 1
   end
end
local function make(s,case,target,arm)
   configure(s,case)
   local b,raw,history=s.b,{},{}
   local function give(x)
      local i=#b.rosterUnits+1
      b:spawn(x.symbol,1,{grade=x.grade})
      local meta=assert(b.rosterSpawnMeta[i])
      local tr=option(x.trait)
      meta.randomOption=tr;meta.randomOptions={tr}
      for _=1,6 do s.tick(1/60)end
      local u=assert(b.rosterUnits[i])
      assert(Journey.identity(s,u)==x.id and u.absorbLV==1)
      raw[x.id]=u
   end
   local function eat(i,j)
      local a,d=assert(raw[i]),assert(raw[j])
      local steps={}
      Journey.consume(s,{imprints=order},a,d,steps)
      raw[j]=nil
      assert(steps[1].victim.id==j and steps[1].before.id==i)
      history[#history+1]={receiver=i,victim=j,level=a.absorbLV}
      return steps[1]
   end
   local split=arm=="partner"or arm=="retire"
   for w=1,target.wave do
      for _,x in ipairs(case.units)do if x.wave==w then give(x)end end
      for _,x in ipairs(case.steps)do
         if x.wave==w then
            if split and w>=11 then
               if x.d~=29 then eat(29,x.d)end
            else
               local got=eat(x.a,x.d)
               assert(got.request==x.op and got.slot==x.slot and got.after.level==x.level,
                      "Control differs after donor "..x.d)
            end
         end
      end
      assert(b:getOwnedUnitCount()<=8,"Fixture would exceed deployment capacity")
   end
   if arm=="promote"then
      if target.wave==9 then eat(6,12)end
      eat(6,7)
   elseif arm=="retire"then eat(29,1)end
   b.wave.id=target.wave-1;b.endless.wave=target.wave
   b.baseHP=target.hp;b._earlyBaseShieldUsed=target.shield
   K.importState({})
   for _,id in ipairs(target.held)do K.select(copy(assert(K.getById(id))),b)end
   for i,slot in ipairs(target.equipment)do
      local item=copy(assert(I.getById(slot.id)))
      item.level=slot.level;s.ui._itemPurchased[i]=item
   end
   for _,p in ipairs(target.roles)do
      if raw[p.id]then raw[p.id].x,raw[p.id].y=p.x,p.y end
   end
   if split then raw[29].x,raw[29].y=394,222 end
   return {history=history}
end

local function trial(case,target,arm,seed)
   return Journey.profile("blast","full",function(build)
      local s
      local prep=seeded(seed,function()
         s=build({map=case.seed})
         return make(s,case,target,arm)
      end)
      local r={wave=target.wave,arm=arm,label=seed,prepared=prep,held=Journey.owned()}
      local driver=Expedition.new(nil,1,{})
      driver.wave=r;driver.tick=0;driver.s=s
      local tick=s.tick
      s.tick=function(dt)
         tick(dt)
         driver:update()
      end
      local function combat()
         driver:track(function()Journey.battle(s,{battleLimit=Expedition.battleLimit},r)end)
         return r
      end
      return seeded(seed,combat)
   end)
end
suites={openingcase=function()
   local result={}
   for _,name in ipairs({"10","20"})do
      local case=fixed.cases[name]
      local arms=name=="10"and {"field","promote"}or {"field","partner","retire"}
      for _,target in ipairs(case.controls)do
         for _,seed in ipairs(fixed.labels)do
            for _,arm in ipairs(arms)do
               status(("openingcase W%d %s %d"):format(target.wave,arm,seed))
               local ok,r=xpcall(function()return trial(case,target,arm,seed)end,debug.traceback)
               if not ok then status(tostring(r));error(r)end
               result[#result+1]=r
               love.event.pump()
            end
         end
      end
   end
   return result
end}
end
