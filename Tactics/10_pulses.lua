-- Separate application from expiration. Force positions and high allied
-- HP, without forcing a success, a stun duration or an enemy timer.
suites={}
do
local function measurePulse(c,w,n,lv,freeze)
 local spec={}
 for i=1,n do
    spec[i]={"A09","earthquake",freeze and i<=3 and "timeless" or nil}
 end
 local inventory={earthquake=c.earthquake,timeless=c.timeless}
 if lv==1 then
    local _,donor=intakeSequence({"A","prism"},{{"W","legendary"}})
    inventory.earthquake=assert(donor.imprints[1])
 end
 local b,l=late.scene(spec,w,inventory,{{"32",3},{"38",2}})
 local a,v=late.single(b,w==581)
 local witness=w==581 and v or a
 local r={wave=w,count=n,level=lv,timeless=freeze,witness=late.enemies(witness),
          remote=witness~=a,imprint=slotInfo(l[1].imprints[1]),pulses={},ticks=3600,
          attempts=0,stopped=0,coverage=0,gap=0,initial=b._waveTimeAcc}
 for _,x in ipairs(l)do
    x.hp=1e23;x.maxhp=x.hp;x._baseMaxHP=x.hp
 end
 local t=0
 local actor
 local function attach(set)
    local onHit=Z.earthquake.onHit
    set(Z.earthquake,"onHit",function(field,x,...)
       if field==b then
          r.attempts=r.attempts+1
          actor=x
       end
       return onHit(field,x,...)
    end)
    local duration=Z.earthquake.stunDuration
    set(Z.earthquake,"stunDuration",function(enemy,baseTime,extra,...)
       local value=duration(enemy,baseTime,extra,...)
       if enemy==witness then
          r.pulses[#r.pulses+1]={tick=t,owner=actor.rosterIndex,clock=b._waveTimeAcc,
               current=enemy.stunT or 0,base=baseTime,extra=extra,duration=value,
               freeze=b.timeStopT or 0}
       end
       return value
    end)
 end
 local function drive()
    for j=1,r.ticks do
       t=j
       a.x=463;a.y=210
       if r.remote then witness.x=854;witness.y=190 end
       for i,x in ipairs(l)do x.x=390;x.y=208+3*i end
       local prior=#r.pulses
       b:update(1/60)
       assert(b.mode=="battle" and witness.hp>0,"Pulse fixture ended early")
       local remaining=witness.stunT or 0
       for k=prior+1,#r.pulses do
          local rec=r.pulses[k]
          rec.ready=l[rec.owner]._earthquakeReadyAt
          rec.after=k<#r.pulses and r.pulses[k+1].current or remaining
       end
       r.peak=math.max(r.peak or 0,remaining)
       if (b.timeStopT or 0)>0 then r.stopped=r.stopped+1 end
       if remaining>0 then r.coverage=r.coverage+1 end
       if #r.pulses>0 and remaining==0 and (b.timeStopT or 0)<=0 then r.gap=r.gap+1 end
    end
 end
 substituted(attach,drive)
 r.final=witness.stunT or 0
 r.elapsed=b._waveTimeAcc-r.initial
 return r
end
late.register("pulses",function(c)
 local out={}
 for _,w in ipairs({581,1000,1005})do
    for _,lv in ipairs({1,5})do
       local k=w.."/"..lv
       out[k]=seeded(217,measurePulse,c,w,1,lv,false)
    end
 end
 out.four=seeded(217,measurePulse,c,581,4,1,false)
 out.frozen=seeded(217,measurePulse,c,581,4,1,true)
 return out
end)
end
