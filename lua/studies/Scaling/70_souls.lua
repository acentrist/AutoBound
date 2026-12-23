-- Follow the soul separately from the gatekeeper. Multiple sources can
-- touch a second target even when the archer keeps shooting the first.
do
local q=Scaling
local function contact(c,mode,w,t,split)
   local b,ui=q.roster({"A09","D10","W09"})
   local recruit=q.recruit(b,c,w)
   local marks={"earthquake","relentless","transfer","volley"}
   if split then marks[5]="soul_split"end
   for i,key in ipairs(marks)do b.rosterUnits[1].imprints[i]=copy(c[key])end
   if mode=="scope"then
      local item=copy(I.getById("15"))
      item.level=item.maxLevel
      ui._itemPurchased[1]=item
   end
   local a,e=q.start(b,w)
   local u,x=a[1],mode=="resonance"and a[2]or mode=="follower"and a[4]or nil
   assert(e.isBoss and e.hp==e.maxhp and #u.imprints==#marks)
   if mode=="follower"then assert(x.isShadowMinion)end
   if mode=="resonance"then assert(A.identity(x)=="D10")end
   for _,v in ipairs(b.allies)do FX.protect(v,1e28)end
   b._waveTimeAcc=t
   local r={owner="A09",mode=mode,time=t,wave=w,split=split,marks=marks,
            atk=w==1000 and 1000 or 70000,recruit=recruit,startBoss=late.enemies(e),
            sideInputs={},sideHits={},soulContacts={},soulTicks=0}
   if x then r.partnerAttack=mode=="follower"and x.dmg or r.atk end
   local function step(i)
      for _,z in ipairs(b.allies)do z.x=55;z.y=240 end
      u.x=380;u.dmg=r.atk
      if x and i>=65 then
         x.x=434
         if mode=="resonance"then
            x.dmg=r.partnerAttack
            if i==65 then q.ready(x)end
         end
      end
      e.x=455;e.y=240;e.stunT=3;e.blindT=3
   end
   return q.trace(b,e,u,x,r,840,step,function(i)
      for _,y in ipairs(b.enemies)do
         if y.isSoulSplit then
            r.soulTicks=r.soulTicks+1
            if not r.firstSoul then
               r.firstSoul={tick=i,x=y.x,y=y.y,hp=y.hp,maxhp=y.maxhp,boss=not not y.isBoss}
            end
         end
      end
   end)
end

function q.souls(emit,c)
   for _,mode in ipairs({"solo","scope","resonance","follower"})do
      for _,pair in ipairs({{1000,0},{1000,416},{1400,416},{1600,416}})do
         local w,t=pair[1],pair[2]
         for _,active in ipairs({false,true})do
            local key="soul/"..mode.."/"..w.."/"..t.."/"..tostring(active)
            emit(key,contact,c,mode,w,t,active)
         end
      end
   end
end
end
