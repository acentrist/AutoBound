-- Isolate the first eligible W114 paid formation. No later spin, equipment
-- purchase, quest, manual summon or supplied follower is permitted.
do
local case=assert(Expedition.sample)
local function supply(s)
   local b=s.b
   Expedition.fixtureChoices(s,case,true)
   local raw,serial,transfers={},0,0
   local function add(x)
      local i=#b.rosterUnits+1
      b:spawn(x[1],1,{grade=x[2]})
      local meta=assert(b.rosterSpawnMeta[i])
      local trait=Expedition.fixtureOption({id=x[4],value=x[5]})
      meta.randomOption=trait;meta.randomOptions={trait}
      for _=1,6 do s.tick(1/60)end
      local u=assert(b.rosterUnits[i])
      serial=serial+1
      assert(Journey.identity(s,u)==serial and u.absorbLV==1 and u.rank==1,"Spawn identity")
      if x[3]>1 then
         -- Three earlier stone donors were supplied at a promotion threshold.
         -- Only their body LV contributes. None survive to W114.
         assert(serial==827 or serial==1152 or serial==1373,"Unrecognized stone donor")
         u.absorbLV=x[3]
      end
      raw[serial]=u
   end
   local function absorb(entry)
      local a,d=assert(raw[entry[1]]),assert(raw[entry[2]])
      local order,steps={},{}
      if entry[4]=="replace"then
         order[1]=UIImp.getImprintFromUnit(d).id
         for i,m in ipairs(a.imprints)do if i~=entry[5]then order[#order+1]=m.id end end
      end
      Journey.consume(s,{imprints=order},a,d,steps)
      raw[entry[2]]=nil
      local x=steps[1]
      assert(x.victim.id==entry[2]and x.before.id==entry[1]and a.absorbLV==entry[3]and
             x.request==entry[4]and x.slot==entry[5],"Intake drift at "..entry[2])
      transfers=transfers+1
   end
   for w,row in ipairs(case.waves)do
      for _,x in ipairs(row.grants)do add(x)end
      for _,x in ipairs(row.transfers)do absorb(x)end
      assert(b:getOwnedUnitCount()<=8,"Historical capacity W"..w)
      if w%20==0 then love.event.pump()end
   end
   assert(not raw[827]and not raw[1152]and not raw[1373])
   local target=case.before
   b.wave.id=case.first-1;b.endless.wave=case.first
   b.baseHP=target.hp;b._earlyBaseShieldUsed=target.shield
   s.env.coins=target.coins;s.env.jungsu=target.essence
   K.importState({})
   for _,id in ipairs(target.held)do K.select(copy(assert(K.getById(id))),b)end
   for i,slot in ipairs(target.gear)do
      local item=copy(assert(I.getById(slot.id)))
      item.level=slot.level;s.ui._itemPurchased[i]=item
   end
   for _,p in ipairs(target.positions)do raw[p.id].x,raw[p.id].y=p.x,p.y end
   local v,t=Expedition.view(s,8)
   local a=assert(Expedition.policy.handoff(t),"Missing handoff")
   local opening={actors=Journey.roster(s),gear=Journey.inventory(s.ui),held=Journey.owned(),
                  state=Journey.snapshot(s),grants=serial,intakes=transfers,receiver=a.receiver,victim=a.victim}
   assert(#opening.actors==#target.actors,"Changed W114 roster size")
   for i,u in ipairs(opening.actors)do
      assert(json(u)==json(target.actors[i]),"Changed W114 unit "..u.id.." "..json(u))
   end
   return opening
end

local function trial(spec)
   return Journey.profile("blast","full",function(build)
      local s
      local start=seeded(1171,function()
         s=build({map=case.map})
         return supply(s)
      end)
      local b=s.b
      local result={arm=spec.arm,label=spec.label,before=start,rows={}}
      result.intervention=seeded(1172,function()
         local steps={}
         if spec.arm=="absorb"then
            local _,t,raw=Expedition.view(s,8)
            local a=assert(Expedition.policy.handoff(t))
            s.phase="transfer"
            Journey.consume(s,{imprints=a.imprints},raw[a.receiver],raw[a.victim],steps)
            assert(#steps==1 and not b.imprintModal)
         end
         return {steps=steps}
      end)
      result.after=Journey.roster(s)
      local driver=Expedition.new(nil,1,{})
      driver.s=s
      local tick,finish,hp=s.tick,b.onWaveEnd,b.baseHP
      local function observe(phase)
         if hp==b.baseHP then return end
         local changes=driver.wave.hpChanges
         changes[#changes+1]={phase=phase,tick=driver.tick,before=hp,after=b.baseHP}
         hp=b.baseHP
      end
      b.onWaveEnd=function(event)
         observe("settlement")
         finish(event)
         observe("reward")
      end
      s.tick=function(dt)
         tick(dt)
         if driver.wave then
            driver:update()
            observe("battle")
         end
      end
      local function wave(w)
         assert(b.wave.id==w-1 and not b.endless.doorDepth and not b.sandboxMode,"Continuity")
         local n=0
         for _,u in ipairs(b.rosterUnits)do
            if u.isShadowMinion then
               u.x=390;u.y=({210,176,242,195})[1+n%4];n=n+1
            else
               local id=Journey.identity(s,u)
               for _,p in ipairs(case.before.positions)do if p.id==id then u.x=p.x;u.y=p.y end end
            end
         end
         local r={wave=w,hpChanges={},held=Journey.owned()}
         driver.wave=r;driver.tick=0
         driver:track(function()Journey.battle(s,{battleLimit=Expedition.battleLimit},r)end)
         observe("end")
         if not b.gameOver then
            Journey.transition(s.up,s.ui,true,w,nil,I.offer)
            if b.endless.doorDepth then Journey.door(s,{door={"gold","essence","core","fate"}},r)end
         end
         observe("close")
         r.final=Journey.snapshot(s)
         r.finalRoster=Journey.roster(s)
         driver.wave=nil
         return r
      end
      for w=case.first,case.last do
         status(("relaycase %d %s W%d"):format(spec.label,spec.arm,w))
         local r=seeded(spec.label*1000+w,wave,w)
         result.rows[#result.rows+1]=r
         if b.gameOver then break end
      end
      return result
   end)
end

suites={relaycase=function()
   local results={}
   for i,x in ipairs(case.cases)do
      local ok,r=xpcall(function()return trial(x)end,debug.traceback)
      if not ok then status(tostring(r));error(r)end
      results[i]=r
   end
   return results
end}
end
