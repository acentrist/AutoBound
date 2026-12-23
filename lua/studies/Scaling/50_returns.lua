-- Direct hits allowed. Change enemy ATK independently from HP and
-- measure the incoming amount before interpreting a reflected hit.
do
local q=Scaling
local sources={
   {"W09",{"W09","W03","W04"}},
   {"J02",{"J06","J07","J16"}},
   {"H08",{"H22","H23","H01"}},
   {"W01",{}},
   {"S06",{"S18","S19","S08"}},
}
local function probe(owner,choices,active,t,atk,maxhp)
   local queen=owner=="H08"
   local b=q.roster(queen and {owner,"A09"}or{owner})
   if active then b.rosterUnits[1].awakening=q.picks(owner,choices)end
   local a,e=q.start(b,1000)
   local u,m=a[1],a[2]
   q.active(u,owner,active and choices or{})
   FX.protect(e,maxhp)
   for _,v in ipairs(a)do FX.protect(v,1e15)end
   b._waveTimeAcc=t
   local r={owner=owner,choices=active and choices or{},active=active,time=t,enemyAttack=atk,
            ownerAttack=1000,boss=not not e.isBoss}
   local function step(i)
      u.x=queen and 350 or 437;u.y=240;u.dmg=r.ownerAttack
      if m then m.x=441;m.y=240;m.dmg=1 end
      e.x=455;e.y=240;e.dmg=atk
      if i==1 and (active or queen)then q.ready(u)end
      if not active and not queen and u.skill then u.skill.ready=false;u.skill.cdT=0 end
   end
   q.trace(b,e,u,m,r,queen and 490 or 280,step)
   r.ownerFinal=u.hp
   r.partnerFinal=m and m.hp
   return r
end
-- Incoming overtime can exceed an entire paid health bar. If a response
-- uses the damage actually suffered, an invulnerable or dying unit can
-- behave differently from a high-HP dummy. Keep the gatekeeper unmodified.
local function limit(s,w,active,high)
   local owner,keys=s[1],active and s[2]or{}
   local b=q.roster({owner})
   if active then b.rosterUnits[1].awakening=q.picks(owner,keys)end
   local a,e=q.start(b,w)
   local u=a[1]
   q.active(u,owner,keys)
   assert(e.isBoss and e.hp==e.maxhp)
   local hp=high and 1e30 or 1e5
   FX.protect(u,hp)
   b._waveTimeAcc=416
   local r={owner=owner,wave=w,choices=keys,time=416,ownerHp=hp,active=active,
            startBoss=late.enemies(e),ownerAttack=1000,enemyAttack=e.dmg,boss=true}
   q.trace(b,e,u,nil,r,440,function(i)
      u.x=437;u.y=240;u.dmg=1000
      e.x=455;e.y=240
      if owner=="W01"then
         if active and i==1 then q.ready(u)end
         if not active then u.skill.ready=false;u.skill.cdT=0 end
      end
   end)
   r.ownerFinal=u.hp
   return r
end
function q.returns(emit)
   for _,s in ipairs(sources)do
      if s[1]=="W01"or s[1]=="W09"or s[1]=="J02"then
         for _,w in ipairs({1000,1400,1420,1430,1600})do
            for _,high in ipairs({false,true})do
               for _,active in ipairs({false,true})do
                  local id="limit/"..s[1].."/"..w.."/"..(high and "high"or"finite").."/"..tostring(active)
                  emit(id,limit,s,w,active,high)
               end
            end
         end
      end
      for i,k in ipairs({{0,10000,1e9},{0,10000,1e11},{0,1000000,1e9},{416,10000,1e25}})do
         for _,active in ipairs({false,true})do
            local id="return/"..s[1].."/"..i.."/"..tostring(active)
            emit(id,probe,s[1],s[2],active,k[1],k[2],k[3])
         end
      end
   end
end
end
