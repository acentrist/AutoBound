-- All 31 signatures obtainable from rank-one donors. Exclude the two
-- unbound definitions from roster tests. Test an empty hand in every arm.
do
local q=Scaling
local function trial(c,key,mode,w)
   w=w or ((mode=="ordinary"or mode=="large")and 1 or 1000)
   local b=q.roster({"A09"})
   if key~="empty"then b.rosterUnits[1].imprints={copy(assert(c[key]))}end
   local a,e=q.start(b,w)
   local u=a[1]
   if key~="empty"then
      assert(u.imprints[1].id==key and u.imprints[1].level==5,"Wrong mark "..key)
   end
   local t=mode=="late"and 416 or 0
   local base=late.enemies(e)
   b._waveTimeAcc=t
   if w==1 then FX.protect(e,mode=="large"and 1e10 or 1e8)end
   FX.protect(u,1e6)
   local r={key=key,mode=mode,wave=w,time=t,entry=base,scale=E.poisonScale(b)}
   return q.trace(b,e,u,nil,r,520,function()
      u.x=412;u.y=240;u.dmg=1000
      e.x=454;e.y=240;e.stunT=3;e.blindT=3
   end)
end

-- Check Execute on both sides of the threshold. Make sure the threshold
-- comparison is separated from a normal lethal attack.
local function cutoff(c,w,pct,armed)
   local b=q.roster({"A09"})
   if armed then b.rosterUnits[1].imprints={copy(c.execute)}end
   local a,e=q.start(b,w)
   local u=a[1]
   FX.protect(e,1e8);e.hp=e.maxhp*pct/100
   FX.protect(u,1e6)
   b._waveTimeAcc=0
   local r={wave=w,pct=pct,armed=armed,boss=not not e.isBoss}
   return q.trace(b,e,u,nil,r,170,function()
      u.x=412;u.y=240;u.dmg=1000
      e.x=454;e.y=240;e.stunT=3;e.blindT=3
   end)
end

-- A caster at one current HP receives a lethal attack. Vary the two
-- maximum HP values separately so "its max HP" has a measurable meaning.
local function blast(c,w,ownerHp,targetHp,t)
   local b=q.roster({"W09"})
   b.rosterUnits[1].imprints={copy(c.self_destruct)}
   local a,e=q.start(b,w)
   local u=a[1]
   FX.protect(u,ownerHp);u.hp=1
   FX.protect(e,targetHp)
   b._waveTimeAcc=t
   local r={wave=w,ownerHp=ownerHp,time=t,boss=not not e.isBoss}
   q.trace(b,e,u,nil,r,320,function()
      u.x=438;u.y=240;u.dmg=1;u.stunT=2
      e.x=455;e.y=240;e.dmg=100
   end)
   r.ownerFinal=u.hp
   return r
end

function q.marks(emit,c)
   local keys=sortedKeys(c)
   keys[#keys+1]="empty"
   for _,key in ipairs(keys)do
      for _,mode in ipairs({"ordinary","large","gate","late"})do
         emit("mark/"..key.."/"..mode,trial,c,key,mode)
      end
   end
   for _,w in ipairs({1050,1100,1200,1300,1400,1500,1600})do
      for _,key in ipairs({"empty","poison","ruin"})do
         emit("mark/"..key.."/"..w,trial,c,key,"late",w)
      end
   end
   for _,w in ipairs({1,1000})do
      for _,pct in ipairs({17,19})do
         for _,armed in ipairs({true,false})do
            emit("execute/"..w.."/"..pct.."/"..tostring(armed),cutoff,c,w,pct,armed)
         end
      end
      for i,v in ipairs({{1000,1e8},{1000,1e10},{10000,1e8}})do
         emit("blast/"..w.."/"..i,blast,c,w,v[1],v[2],0)
      end
   end
   emit("blast/1000/4",blast,c,1000,1000,1e15,416)
end
end
