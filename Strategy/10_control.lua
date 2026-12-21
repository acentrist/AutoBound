-- Measure exposure on contact, including hits that still land during a
-- status. An unbounded HP fixture cannot count as a survival result.
do
local function contact(cache,id,w,count)
 local spec={}
 for i=1,count do spec[i]={"W09",id~="plain"and id or nil}end
 local b,allies=late.scene(spec,w,cache)
 local e=late.single(b)
 local r={wave=w,id=id,count=count,enemy=late.enemies(e),on=0,peak=0,refresh=0,added=0,
          ticks=900,checks=0,miss=0,hits=0,during=0,skills=0,casts=0,examples={},first=0}
 for _,x in ipairs(allies)do x.hp=1e21;x.maxhp=x.hp;x._baseMaxHP=x.hp end
 if w<1000 then e.hp=1e15;e.maxhp=e.hp;e._baseMaxHP=e.hp end
 local tick,prior,gap=0,0,0
 local function remaining()
    if id=="blind"then return e.blindT or 0 end
    if id=="fear"then return e.fearT or 0 end
    if id=="timeless"then return b.timeStopT or 0 end
    if id=="chill"then return e.chill and e.chill.dur or 0 end
    return e.stunT or 0
 end
 local function install(set)
    local miss=Z.status_effects.blindMiss
    set(Z.status_effects,"blindMiss",function(x,...)
       local flag=miss(x,...)
       if x==e then
          r.checks=r.checks+1
          if flag then r.miss=r.miss+1 end
       end
       return flag
    end)
    local hurt=A.onHurt
    set(A,"onHurt",function(field,x,v,n,o,...)
       if field==b and v==e then
          r.hits=r.hits+1
          if remaining()>0 then r.during=r.during+1 end
          if o and o.skillBig then r.skills=r.skills+1 end
       end
       return hurt(field,x,v,n,o,...)
    end)
    local cast=A.enemySkillBegin
    set(A,"enemySkillBegin",function(field,x,...)
       if field==b and x==e then r.casts=r.casts+1 end
       return cast(field,x,...)
    end)
 end
 b._waveTimeAcc=59
 local start=b._waveTimeAcc
 substituted(install,function()
    for i=1,r.ticks do
       tick=i
       for j,x in ipairs(allies)do x.x=440-(j-1)*.8;x.y=240+j end
       e.x=455;e.y=242
       local clock=b._waveTimeAcc
       b:update(1/60)
       local val=remaining()
       if val>prior+.001 then
          local deposited=val-math.max(0,prior-(b._waveTimeAcc-clock))
          if #r.examples<6 then
             r.examples[#r.examples+1]={tick=tick,prior=prior,now=val,delta=deposited}
          end
          if prior>0 then
             r.refresh=r.refresh+1
             if val>prior+1 then r.added=r.added+1 end
          end
       end
       if val>0 then
          r.first=r.first==0 and tick or r.first
          r.on=r.on+1;gap=0
          r.peak=math.max(r.peak,val)
       elseif r.first>0 then gap=gap+1 end
       r.gap=math.max(r.gap or 0,gap)
       if e.chill then r.slow=e.chill.slowFrac end
       prior=val
    end
 end)
 r.left=prior;r.elapsed=b._waveTimeAcc-start
 return r
end
late.register("contacts",function(cache)
 local out={}
 for _,id in ipairs({"plain","bash","blind","earthquake","fear","chill","skyward_strike","timeless"})do
    for _,w in ipairs({1,1000})do
       for _,n in ipairs((id=="plain"or id=="bash"or id=="blind"or id=="fear")and{2,8}or{2})do
          local key=w.."/"..n.."/"..id
          out[key]=seeded(911,contact,cache,id,w,n)
       end
    end
 end
 return out
end)

-- Hold each status at entry for the entire finite window. The boss is
-- the only affected enemy. Its own summons may still act.
local function bypass(c,w,mode)
 local b,l=late.scene({{"W09"}},w,c)
 local x=l[1];local e=late.single(b)
 x.maxhp=1e21;x.hp=x.maxhp;x._baseMaxHP=x.hp
 local r={wave=w,mode=mode,enemy=late.enemies(e),casts=0,basic=0,area=0,hits=0,
          summons=0,checks=0,miss=0,other={},ticks=990}
 if mode=="blind"or mode=="both"then e.blindT=60 end
 if mode=="stun"or mode=="both"then e.stunT=60 end
 local tick=0
 local function hook(set)
    local blind=Z.status_effects.blindMiss
    set(Z.status_effects,"blindMiss",function(actor,...)
       local flag=blind(actor,...)
       if actor==e then
          r.checks=r.checks+1
          if flag then r.miss=r.miss+1 end
       end
       return flag
    end)
    local hurt=A.onHurt
    set(A,"onHurt",function(test,u,v,n,o,...)
       if test==b and u==x then
          if v==e then
             r.hits=r.hits+1
             if o and o.basicAttack then r.basic=r.basic+1 end
             if o and o.skillBig and o.area_damage then r.area=r.area+1 end
             if not r.first then r.first={tick=tick,n=n,stun=e.stunT,blind=e.blindT}end
          else
             r.summons=r.summons+1;addCount(r.other,(v or{}).kind or"unknown")
          end
       end
       return hurt(test,u,v,n,o,...)
    end)
    local cast=A.enemySkillBegin
    set(A,"enemySkillBegin",function(test,u,...)
       if test==b and u==e then r.casts=r.casts+1 end
       return cast(test,u,...)
    end)
 end
 substituted(hook,function()
    for i=1,r.ticks do
       tick=i;x.x=440;x.y=240;e.x=451;e.y=240
       b:update(1/60)
    end
 end)
 return r
end
late.register("bypass",function(c)
 local out={}
 for _,w in ipairs({970,980,990,1000})do
    for _,mode in ipairs({"plain","blind","stun","both"})do
       out[w.."/"..mode]=seeded(217,bypass,c,w,mode)
    end
 end
 return out
end)
end
