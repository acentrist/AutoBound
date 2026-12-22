-- Does an actual Overlord recruit benefit from a damage-taken debuff?
-- Supply one W999 last hit, then measure the unit's own swings on W1000.
do
function FX.follow(c,owner,mode,item)
   local b,l,ui=late.scene({{"W09","overlord","execute"},{owner}},999,c)
   local e=late.single(b)
   e.hp=1
   for i=1,320 do
      late.station(b,l[1],e)
      b:update(1/60)
      if b.mode~="battle"then break end
   end
   assert(#b.rosterUnits==3 and b.rosterUnits[3].isShadowMinion,"No W999 recruit")
   -- D15 is an awakening, never an imprint. Use a legal first choice
   -- at the first threshold, and apply it in both matched arms.
   if owner=="D05"or owner=="D06"then
      local u=b.rosterUnits[2]
      u.absorbLV=30
      eachChoice(owner,function(key,a)
         if key=="D15"then u.awakening=copy(a.awakening)end
      end)
      assert(A.has(u,"D15") and A.stage(u)==1,"Missing Seal Assault")
   end
   if item and item~="none"then
      local gear=copy(assert(I.getById(item)))
      gear.level=gear.maxLevel;ui._itemPurchased[1]=gear
   end
   b.wave.id=999;b.endless.wave=1000
   assert(b:beginBattle(area(),{}))
   late.warm(b,1000)
   local boss=late.single(b)
   local source,follower
   for _,x in ipairs(b.allies)do
      if x.isShadowMinion then follower=x elseif x.rosterIndex==2 then source=x end
      FX.protect(x,1e21)
   end
   assert(follower and source and boss.isBoss,"Expected support, recruit and gatekeeper")
   local r={mode=mode,owner=owner,kind=follower.kind,attack=follower.dmg,period=follower.atkPeriod,
      target=late.enemies(boss),wave=1000,hits={},inputs={},starts={},states={},extras={}}
   if A.has(source,"D15")then r.seal=A.level(source,"D15");r.bonus=A.value(source,"D15")end
   r.item=item;r.gear=Journey.inventory(ui)
   local i=0
   local function hook(watch)
      watch(A,"skillBegin",function(x)
         if x==source then r.starts[#r.starts+1]=i end
      end)
      watch(E,"modifyDamageToEnemy",function(field,y,a,n,o)
         if field==b and y==boss and a==follower then r.inputs[#r.inputs+1]=FX.event(i,n,o)end
      end)
      watch(A,"afterDamage",function(field,a,y,n,o)
         if field==b and y==boss then
            local d=FX.event(i,n,o)
            d.attack=follower.dmg;d.mult=Z.overtime.damageMul(b)
            d.active=FX.relevant(boss)
            local dest=a==follower and r.hits or r.extras
            dest[#dest+1]=d
         end
      end)
   end
   observed(hook,function()
      for j=1,1350 do
         i=j
         for _,x in ipairs(b.allies)do
            x.x=x==follower and 435 or x==source and mode=="in"and 426 or 64
            if item and x.rosterIndex==1 then x.x=441 end -- Warrior plus archer in all four item arms.
            x.y=240
         end
         boss.x=455;boss.y=240;boss.blindT=5;boss.stunT=5
         if i==120 and mode=="in"then source.skill.cdT=source.skill.cd;source.skill.ready=true end
         b:update(1/60)
         FX.sample(r,boss,i)
         if b.mode~="battle"then break end
      end
   end)
   r.ticks=i;r.final=boss.hp
   return r
end

-- Test the mushroom's own transfer builder separately from normal poison.
-- Use a synthetic fresh L5 stack, then record the scheduled damage and the
-- real game damage inputs on the nearby enemy. This fixture cannot win.
function FX.mushroom(c,w)
   local b,l=late.scene({{"W09","poison"}},w,c,{{"08",3}})
   local e,v=late.single(b,true)
   local x=l[1]
   local r={wave=w,scale=E.poisonScale(b),kind=e.kind,cap=e.maxhp,recipient=v.kind,
      hits={},schedule={},fraction=c.poison.stats.maxHPFrac}
   local m=Z.cursed_mushroom
   r.ratio,r.radius=m.ratio(b)
   e.x=422;e.y=240;v.x=446;v.y=240
   e.hp=0;e.alive=false;e.dying=true
   e.poison={dur=5,maxHPFrac=r.fraction,stacks=1,timer=0,bountySource=x}
   m.onDeath(b,e)
   for _,d in ipairs(v._cursedMushroomDots or{})do
      for _,t in ipairs(d.ticks)do r.schedule[#r.schedule+1]=take(t,"at damage")end
   end
   b.enemies={v}
   FX.protect(x,1e21)
   local i=0
   local function hook(watch)
      watch(E,"modifyDamageToEnemy",function(field,y,a,n,o)
         if field==b and y==v then r.hits[#r.hits+1]=FX.event(i,n,o) end
      end)
   end
   observed(hook,function()
      for j=1,340 do
         i=j;x.x=80;x.y=240;v.x=850;v.y=240;v.stunT=5
         b:update(1/60)
         if b.mode~="battle"then break end
      end
   end)
   r.ticks=i;r.final=v.hp
   return r
end
end
