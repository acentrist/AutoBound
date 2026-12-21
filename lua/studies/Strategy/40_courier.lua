-- Keep bodies in the same lane within Stage 1 bounds. Real skill clocks
-- and deliveries run for 2,100 ticks. Only the phase arm offsets timers.
do
local function courier(n,pattern)
 local ids=module("data.awakening").units
 local role="W01"
 local def=assert(ids[role])
 local list={{def.sym,def.grade,3,def.key}}
 for i=1,n do list[#list+1]={"Joker","special",3,ids.J02.key}end
 local b,ui=lineup(list)
 for i,x in ipairs(b.rosterUnits)do
    x.x=320;x.y=210+2*i
    if pattern=="fast"then
       local opt=assert(R.rollForId("22",function()return .99 end))
       x.randomOptions={opt};x.randomOption=opt
       b.rosterSpawnMeta[i].randomOptions={opt}
       b.rosterSpawnMeta[i].randomOption=opt
    end
 end
 b.wave.id=99;b.endless.wave=100;b.sandboxMode=false
 local rect=StageField.configure(b,ui)
 assert(b:beginBattle(rect,{}))
 local units={}
 for _,x in ipairs(b.allies)do units[x.rosterIndex]=x end
 local r={n=n,pattern=pattern,role=role,peers={},profile={},launch={},deliver={},protected=0,active={}}
 local u=units[1]
 local ferret=U.ferret_courier
 for j,x in ipairs(units)do
    r.profile[j]={id=A.identity(x),skill=idOf(x.primarySkillDef),cd=x.skill.cd,cdT=x.skill.cdT,period=x.atkPeriod}
    x.maxhp=1e16;x._baseMaxHP=x.maxhp;x.hp=x.maxhp
 end
 for i=1,85 do
    for _,e in ipairs(b.enemies)do e.x=581 end
    b:update(1/60)
 end
 r.field=StageField.snapshot(b)
 local e=assert(b.enemies[1])
 b.enemies={e}
 e.maxhp=1e18;e._baseMaxHP=e.maxhp;e.hp=e.maxhp
 if pattern=="phase"then
    for i=2,#units do
       local sk=units[i].skill
       sk.cdT=sk.cd*(i-2)/n
    end
 end
 for j,x in ipairs(units)do x.x=372-(j-1)*12;x.y=210 end
 if n>0 then
    for j,x in ipairs(units)do
       r.peers[j]={valid=not not ferret.isValidTarget(units[2],x),left=ferret.remainingCooldown(units[2],x)}
    end
 end
 local tick=0
 local function hook(set)
    local send=A.courier
    set(A,"courier",function(bf,pet,...)
       if bf==b and pet.ferretMaxDeliveries then
          local t={tick=tick,limit=pet.ferretMaxDeliveries,shift=pet.ferretCooldownReduction,who={}}
          for j,v in ipairs(pet.ferretCourierTargets or{})do t.who[j]=v.rosterIndex end
          r.launch[#r.launch+1]=t
       end
       return send(bf,pet,...)
    end)
    local apply=ferret.apply
    set(ferret,"apply",function(x,n,...)
       local s=x.skill
       local q={tick=tick,i=x.rosterIndex,n=n,cd=s.cd,prior=s.cdT}
       r.deliver[#r.deliver+1]=q
       local function finish(...)
          q.next=s.cdT;q.ready=s.ready
          return ...
       end
       return finish(apply(x,n,...))
    end)
 end
 local was=false
 substituted(hook,function()
    for i=1,2100 do
       tick=i
       for j,x in ipairs(units)do x.x=372-(j-1)*12;x.y=210 end
       e.x=390;e.y=210
       b:update(1/60)
       local sk=u.skill
       if sk.active then r.protected=r.protected+1 end
       if (not not sk.active)~=was then
          was=not not sk.active
          r.active[#r.active+1]={t=i,on=was,cd=sk.cdT}
       end
       if b.mode~="battle"then break end
    end
 end)
 r.t=tick;r.at=take(u.skill,"cd cdT kind")
 return r
end
late.register("courier",function()
 local out={}
 for _,arg in ipairs({{0,"clean"},{1,"clean"},{7,"clean"},{7,"phase"},{7,"fast"}})do
    out[arg[2]..arg[1]]=seeded(217,courier,unpack(arg))
 end
 return out
end)
end
