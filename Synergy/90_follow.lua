-- Supplied W999 last hit and W1000 contact. A named faction needs
-- distinct unit types. A duplicate provides the same number of bodies.
do
local arms={
   {id="reference",owners={"A03","A03"}},
   {id="grudge",owners={"A07","W07"},group="abyss"},
   {id="finish1",owners={"D02","D02"},group="outlaw"},
   {id="finish",owners={"D02","H02"},group="outlaw"},
   {id="finish6",owners={"D02","H02","S02","W02","S06","A05"},group="outlaw"},
   {id="speed_one",owners={"A02","A02"},group="tribe"},
   {id="speed_two",owners={"A02","H04"},group="tribe"},
   {id="heart_one",owners={"A06","A06"},group="engineer",heart=true},
   {id="heart_two",owners={"A06","D04"},group="engineer",heart=true},
   {id="marks_out",owners={"A04","D05"},support=false},
   {id="marks",owners={"A04","D05"},support=true},
   {id="marks_heart",owners={"A04","D05"},support=true,heart=true},
}
local function test(c,arm)
   local spec={{"W09","overlord","execute"}}
   for _,owner in ipairs(arm.owners)do spec[#spec+1]={owner}end
   local b,list,ui=late.scene(spec,999,c)
   local prey=late.single(b)
   prey.hp=1
   for i=1,320 do
      late.station(b,list[1],prey)
      b:update(1/60)
      if b.mode~="battle"then break end
   end
   assert(#b.rosterUnits==#spec+1 and b.rosterUnits[#spec+1].isShadowMinion,"Missing recruit")
   -- A public label alone cannot align the recruit's optional random trait.
   -- Retain the observed gift and unmodified base stats. Strip the extra
   -- trait before deployment in *every* arm of this contact experiment.
   local former=late.stats(b).followers[1]
   local recruit=b.rosterUnits[#spec+1]
   recruit.randomOption=nil
   recruit.randomOptions={}
   if arm.support~=nil then
      local u=b.rosterUnits[3]
      u.absorbLV=30
      eachChoice("D05",function(k,a)if k=="D15"then u.awakening=copy(a.awakening)end end)
      assert(A.has(u,"D15") and A.stage(u)==1)
   end
   if arm.heart then
      local item=copy(I.getById("48"))
      item.level=item.maxLevel
      ui._itemPurchased[1]=item
   end
   b.wave.id=999;b.endless.wave=1000
   assert(b:beginBattle(area(),{}))
   late.warm(b,1000)
   local boss=late.single(b)
   local sources,ally={},nil
   local r={wave=1000,id=arm.id,owners={},gear=Journey.inventory(ui),thresholds={},hits={},other={},
            target=late.enemies(boss),factions=F.countUniqueTypes(b.allies),group=arm.group,casts={}}
   for _,x in ipairs(b.allies)do
      if x.isShadowMinion then ally=x
      elseif x.rosterIndex then
         sources[x.rosterIndex]=x
         r.owners[x.rosterIndex]=A.identity(x)
      end
      FX.protect(x,1e21)
   end
   assert(ally and boss.isBoss and #sources==#spec)
   r.follower=take(ally,"kind dmg atkPeriod _factionAspdBonus")
   r.recruit=late.stats(b).followers[1]
   r.before=former
   local paid=sources[2]
   r.paid=take(paid,"dmg atkPeriod _factionAspdBonus")
   local z=Z.faction
   if arm.group then r.synergy=copy(b.factionSynergy[arm.group])end
   -- Inspect the same game faction handlers for the paid source and the
   -- recruit. The investigator supplies Grudge once, independent of AI.
   local function sample(pct)
      boss.hp=boss.maxhp*pct/100
      local function probe(x)
         return {grudge=z.abyssGrudgeMul(b,x,boss),finish=z.modifyOutlawDamage(b,boss,100,x)}
      end
      local x={percentage=pct,remaining=z.abyssGrudgeLeft(b,boss),paid=probe(paid),follower=probe(ally),
               unrelated=probe(sources[1])}
      r.thresholds[#r.thresholds+1]=x
   end
   sample(41);sample(40);sample(39);sample(100)
   local i=0
   local function hook(watch)
      watch(A,"afterDamage",function(field,u,y,n,o)
         if field~=b or y~=boss then return end
         local d=FX.event(i,n,o)
         d.overtime=Z.overtime.damageMul(b)
         d.grudge=(z.abyssGrudgeLeft(b,boss)or 0)>0
         d.low=boss.hp<=.4*boss.maxhp
         d.bullet=not not boss.deadlyBulletVulnerability
         if type(boss.deadlyBulletVulnerability)=="number"then d.bullet=boss.deadlyBulletVulnerability>0 end
         d.seal=(boss._condemningSealT or 0)>0
         if u==ally then
            d.finish=z.modifyOutlawDamage(b,boss,100,u)
            d.effects=FX.relevant(boss)
            d.follower=FX.relevant(ally)
         end
         if u==ally then r.hits[#r.hits+1]=d
         elseif u==paid then r.other[#r.other+1]=d end
      end)
      watch(A,"skillBegin",function(u)
         if u==sources[2]or u==sources[3]then r.casts[#r.casts+1]={owner=A.identity(u),tick=i}end
      end)
   end
   observed(hook,function()
      for j=1,1350 do
         i=j
         if i==400 and arm.group=="abyss"then
            z.markAbyssGrudge(b,paid,boss,{})
            sample(100)
         end
         if i==651 and arm.group=="outlaw"then boss.hp=boss.maxhp*.39 end
         for _,x in ipairs(b.allies)do
            local active=arm.support and (x==sources[2]or x==sources[3]) or
               (arm.group=="abyss"or arm.group=="outlaw")and x==paid
            x.x=x==ally and 435 or active and 428 or 64
            x.y=240
            if i==120 and arm.support and active and x.skill then x.skill.cdT=x.skill.cd;x.skill.ready=true end
         end
         boss.x=455;boss.y=240;boss.blindT=5;boss.stunT=5
         b:update(1/60)
         if b.mode~="battle"then break end
      end
   end)
   r.ticks=i
   return r
end
late.flags.getFactionSynergyUnlocked=true
late.register("synergy",function(c)
   local result={}
   for _,arm in ipairs(arms)do
      love.event.pump()
      status("synergy "..arm.id)
      local ok,r=pcall(seeded,2417,test,c,arm)
      result[arm.id]=ok and r or {error=tostring(r)}
   end
   return result
end)
end
