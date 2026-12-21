-- Supply a guaranteed success or a guaranteed failure to the original
-- eligibility routine. The routine still decides if a roll is allowed.
do
local function clockTrial(c,arm)
 local b,l=late.scene({{"W09","timeless"},{"W09","timeless"},{"A03"}},1000,c)
 local e=late.single(b)
 for _,x in ipairs(l)do x.hp=1e21;x.maxhp=x.hp;x._baseMaxHP=x.hp end
 local r={arm=arm,enemy=late.enemies(e),starts={},ends={},samples={},granted=0,
          blocked=0,globalBlocks=0,personalBlocks=0,rolls=0,draws=0}
 b._waveTimeAcc=59
 local tick=0
 local function hook(set)
    local f=Z.timeless.roll
    set(Z.timeless,"roll",function(field,x,m,p)
       local now=b._waveTimeAcc
       local current=(b.timeStopT or 0)>0
       local globally=(b._timelessLockUntil or 0)>now
       local personal=(x._timelessICD or 0)>now
       local draws=drawCountNow()
       local yes=f(field,x,m,arm=="off"and 0 or 1)
       local cost=drawCountNow()-draws
       r.rolls=r.rolls+1;r.draws=r.draws+cost
       r.chance=p
       if current or globally or personal then
          r.blocked=r.blocked+1
          if not current and globally then r.globalBlocks=r.globalBlocks+1 end
          if not current and not globally and personal then r.personalBlocks=r.personalBlocks+1 end
          if yes then r.granted=r.granted+1 end
       end
       if yes then
          r.starts[#r.starts+1]={t=tick,clock=now,i=x.rosterIndex}
       end
       return yes
    end)
    local ended=Z.timeless.ended
    set(Z.timeless,"ended",function(field,...)
       local function record(...)
          if b==field then
             local src=r.starts[#r.starts]
             if src then
                r.ends[#r.ends+1]={t=tick,clock=b._waveTimeAcc,global=b._timelessLockUntil,
                                   i=src.i,personal=l[src.i]._timelessICD}
             end
          end
          return ...
       end
       return record(ended(field,...))
    end)
 end
 substituted(hook,function()
    for i=1,1100 do
       tick=i
       if i==12 then e.stunT=1.3;e.blindT=1.3;e.chill={dur=2,slowFrac=.225}end
       for j,x in ipairs(l)do x.x=440-(j-1)*.8;x.y=240+j end
       e.x=455;e.y=242
       b:update(1/60)
       if i==12 or i==120 or i==200 or i==340 or i==390 or i==535 or i==1100 then
          r.samples[#r.samples+1]={t=i,clock=b._waveTimeAcc,stop=b.timeStopT or 0,stun=e.stunT or 0,
             blind=e.blindT or 0,chill=e.chill and e.chill.dur or 0,mul=Z.overtime.damageMul(b),
             meter=l[1]._battleDamageDealt,hp=e.hp,cd=l[3].skill.cdT}
       end
    end
 end)
 return r
end
late.register("clocks",function(c)
 return {off=seeded(911,clockTrial,c,"off"),on=seeded(911,clockTrial,c,"on"),
    overtime=take(Z.overtime,"FROM_WAVE START RAMP MAX_MUL HEAL"),lock=Z.timeless.LOCKOUT}
end)
end
