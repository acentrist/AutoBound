-- Deterministic opening estimates. These are ranking weights, not a second
-- combat engine. Only a settled battle can establish victory and base loss.
do
local B,T=Expedition.book,Expedition.transfer
local V={}
Expedition.vanguard=V
local min,max=math.min,math.max
local function has(s,part)return s:find(part,1,true)~=nil end
local function gear(c,id)return c.gear[id]or 0 end
local function scale(c,id,first,each)
   local n=gear(c,id)
   return n>0 and first+(n-1)*each or 0
end
local function effect(u,id)
   local n=T.mark(u,id)
   if n>0 then return B.imprints[id][n]end
end
local function singleSkill(p,skill)
   local cat=skill.category
   local cd=skill.cooldown or 0
   local dur=skill.duration or 0
   local multiple=skill.dmgMul or 0
   if type(multiple)=="table"then multiple=multiple[1]end
   local splash=min(p.targets,skill.maxTargets or 1)
   if cd>0 then
      local casts=1/max(1,cd*p.cooldown)
      p.damage=p.damage+p.attack*multiple*casts*(1+0.55*(splash-1))
      if skill.damageReduction then p.wall=p.wall*(1+skill.damageReduction*min(1,dur*casts))end
      if has(cat,"heal")then
         p.sustain=p.sustain+(skill.healFrac or .04)*min(3,splash)*min(4,12*casts)
      end
      if has(cat,"disrupt")or has(cat,"freeze")or has(cat,"bind")or has(cat,"taunt")then
         p.control=p.control+min(.24,(skill.stunDur or min(1.25,dur>0 and dur or .6))*casts*.7)
      end
      if has(cat,"defense")and not skill.damageReduction then p.wall=p.wall*1.08 end
      if has(cat,"support")then p.sustain=p.sustain+.05 end
      if has(cat,"summon")then p.damage=p.damage+.2*p.attack end
   elseif has(cat,"revive")then
      p.sustain=p.sustain+.20
   elseif has(cat,"attack")then
      p.damage=p.damage+.18*p.attack
   end
end

-- Estimate partial uptime over the early fight. These weights are for
-- ordering legal offers. Quantities come from the installed level tables.
local function conditional(p,u,c,damage,hp)
   local near=p.ranged and .25 or .65
   local more=p.targets-1
   local k=effect(u,"fortify")
   if k then p.wall=p.wall/(1-k.damageReduction)end
   k=effect(u,"chain")
   if k and more>0 then p.damage=p.damage+damage*k.chance*k.bounceDamageFrac*min(k.bounces,more)end
   k=effect(u,"pierce")
   if k then p.damage=p.damage+damage*k.pierceDamageFrac*min(more,k.maxPierceTargets)*.52 end
   k=effect(u,"chill")
   if k then p.control=p.control+(c.boss and k.bossSlowFrac or k.slowFrac)*min(1,p.rate*k.dur)end
   k=effect(u,"colossus_descent")
   if k then
      p.wall=p.wall+hp*k.hpFrac*.36
      p.damage=p.damage+damage*k.atkFrac*.55
      p.control=p.control+k.stun/k.skillEvery
   end
   k=effect(u,"enlarge")
   if k then
      local giant=near*min(1,k.chance*k.duration)
      p.damage=p.damage*(1+k.atkBoost*giant);p.wall=p.wall*(1+k.hpBoost*giant)
   end
   k=effect(u,"meteor")
   if k then
      local r=p.rate*k.chance
      p.damage=p.damage+p.attack*r*k.damageMult*(1+more*.5)/(1+r*k.icd)
   end
   k=effect(u,"overdrive")
   if k and more>0 then p.damage=p.damage+p.attack*k.killDamageBoost*.12 end
   k=effect(u,"ruin")
   if k then p.damage=p.damage+p.attack*k.dotRatio*(c.boss and .6 or p.targets)end
   k=effect(u,"self_destruct")
   if k then
      p.damage=p.damage+hp*k.hpDamageFrac*near/12
      p.control=p.control+k.stunDur*near/12
   end
   k=effect(u,"shrink")
   if k then p.control=p.control+k.atkReduction*min(1,k.chance*p.rate*k.duration)end
   k=effect(u,"soul_split")
   if k then p.damage=p.damage+damage*k.duration/k.icd*.25 end
   k=effect(u,"undying_soul")
   if k then p.wall=p.wall+hp*k.atkFrac end
   k=effect(u,"overlord")
   if k and more>0 then p.sustain=p.sustain+.05*k.maxFollowers*k.pwrMul end
   k=effect(u,"execute")
   if k and not c.boss then p.damage=p.damage/(1-.7*k.threshold)end
   k=effect(u,"amplify")
   if k and more>0 then p.damage=p.damage+max(0,p.damage-damage)*(k.skillRangeMult-1)*.25 end
end
local function evaluate(u,c)
   local f=T.form(u)
   local s=T.stats(u)
   local function pct(k)return T.trait(u,k)*.01 end
   local heavy=T.cost(u)==2
   local attack=s.attack*(1+pct("01")+pct("08")+.5*pct("09")+2*pct("10")+
              (c.boss and pct("21")+pct("05")or c.judgement and pct("20")or 0))
   local rate=s.rate*(1+pct("03"))
   local hp=s.hp*(1+pct("02"))
   if heavy then hp=hp*1.50;attack=attack*1.35 end
   local frenzy=({[18]=10,[22]=12,[26]=14,[29]=16,[32]=18})[T.trait(u,"08")]
   if frenzy then hp=hp/(1+frenzy*.01)end
   if T.trait(u,"15")>0 then hp=hp*1.10;attack=attack*1.10 end
   if T.trait(u,"28")>0 then rate=rate*1.4;attack=attack*.7 end
   if T.trait(u,"29")>0 then
      s.reach=s.reach+40;attack=attack*(s.reach>=100 and 1.15 or .80)
   end
   if T.trait(u,"07")>0 then hp=hp*1.08 end
   if T.trait(u,"06")>0 then rate=rate*(1+.35*pct("06"))end
   local multi=T.trait(u,"26")>0
   if u.symbol=="W"or multi then hp=hp*(1+.06*gear(c,"31"))end
   if u.symbol=="A"or multi then rate=rate*(1+.05*gear(c,"32"))end
   if u.symbol=="A"then rate=rate*(1+scale(c,"38",.14,.18))end
   if u.symbol=="S"or multi then attack=attack*(1+.06*gear(c,"33"))end
   if u.symbol=="M"or multi then attack=attack*(1+.05*gear(c,"34"));rate=rate*(1+.04*gear(c,"34"))end
   if u.symbol=="H"or multi then attack=attack*(1+.04*gear(c,"35"));hp=hp*(1+.04*gear(c,"35"))end
   if u.symbol=="D"or multi then attack=attack*(1+.06*gear(c,"36"))end
   local damage=attack*rate/(1+.08*rate)*(1+scale(c,"01",.06,.03))
   local p={id=u.id,u=u,form=f,reach=s.reach,ranged=s.reach>=100,attack=attack,hp=hp,
      rate=rate,wall=hp,damage=damage,control=0,sustain=0,targets=c.boss and 1 or 3,cooldown=1-pct("22"),
      aura=T.mark(u,"majesty"),cost=T.cost(u)}
   for _,key in ipairs(f.skills)do singleSkill(p,B.skills[key])end
   if f.primary=="guardian_oath"then p.sustain=p.sustain+.25 end
   conditional(p,u,c,damage,hp)
   local k=effect(u,"block")
   if k then p.wall=p.wall/(1-.75*k.blockProb)end
   k=effect(u,"lifesteal")
   if k then p.wall=p.wall+min(hp*.6,damage*k.stealFrac*10)end
   k=effect(u,"revival")
   if k and T.mark(u,"undying_soul")==0 then p.wall=p.wall+hp*k.hpFrac end
   k=effect(u,"brace")
   if k then p.damage=p.damage+damage*(k.nextHitDamageMult-1)*.72 end
   k=effect(u,"volley")
   if k then p.damage=p.damage+damage*k.extraHitFrac/k.every end
   k=effect(u,"relentless")
   if k then p.damage=p.damage+damage*k.aspdPerStack*k.maxStacks*.70 end
   k=effect(u,"transfer")
   if k and not c.boss then p.damage=p.damage+damage*k.spreadFrac*k.spreadTargets*.5 end
   k=effect(u,"shadow_clone")
   if k then p.damage=p.damage+damage*k.atkFrac*.5;p.wall=p.wall+hp*k.hpFrac*.5 end
   for _,id in ipairs({"bash","earthquake","blind","skyward_strike","timeless","fear","knockback"})do
      k=effect(u,id)
      if k then
         local r=(k.chance or .1)*rate
         p.control=p.control+(k.stunDur or k.blindDur or k.airDur or k.duration or .3)*r/(1+r*(k.icd or 0))
         if k.damageMult then p.damage=p.damage+attack*r*k.damageMult/(1+r*(k.icd or 0))end
      end
   end
   k=effect(u,"poison")
   if k then
      local scale=1.036^(-max(c.wave-150,0))
      p.damage=p.damage*(1+(c.boss and 6 or 2.5)*k.maxHPFrac*scale)
   end
   if gear(c,"07")>0 and p.ranged then p.wall=p.wall*1.05 end
   p.personal=math.sqrt(p.damage*p.wall)*(1+min(.4,p.control)*.4+p.sustain*.5)
   return p
end

-- Cache by immutable observed unit inside this decision only.
function V.actor(u,c)
   local key=c.cache[u]
   if key then return key end
   key=evaluate(u,c);c.cache[u]=key
   return key
end

function V.context(wave,equipment,pressure,classes)
   local c={wave=wave,boss=wave%10==0,judgement=wave%10==5,pressure=pressure or false,
            gear={},cache={},classes=classes or {}}
   for _,i in ipairs(equipment or {})do c.gear[i.id]=i.level end
   return c
end

local function preferred(key)
   return key=="W/prism/2.1"or key=="A/prism/2.1"or key=="A/advanced/2.1"
end
function V.lookahead(u,c)
   local p=V.actor(u,c)
   if p.prospect then return p.prospect end
   local best=p.personal
   for i,key in ipairs(p.form.children)do
      if i>1 and preferred(p.form.children[1])then break end
      local x=T.copy(u)
      x.level=max(u.level,B.forms[key].minimum)
      local d=x.level-u.level
      local value=V.lookahead(T.promoted(x,key),c)
      best=max(best,p.personal+(value-p.personal)*math.exp(-d/13))
   end
   p.prospect=best
   return best
end

-- Materialize at most one tentative receiver. Members are always visited
-- in stable ID order and all faction totals have a fixed summation order.
local names={}
for name in pairs(B.factions)do names[#names+1]=name end
table.sort(names)
function V.power(c,list,source,donor,after)
   local alive,health,damage,control,aura,sustain,wall,highest,leader=0,0,0,0,0,0,0,0,0
   local counts,fronts={},0
   local guard
   for _,unit in ipairs(list)do
      if unit~=donor then
         local u=source==unit and after or unit
         local p=V.actor(u,c)
         alive=alive+1
         damage=damage+p.damage
         highest=max(highest,p.damage)
         control=control+p.control
         aura=max(aura,p.aura)
         sustain=sustain+p.sustain
         leader=max(leader,p.personal)
         health=health+p.wall*(p.ranged and .45 or .70)
         if not p.ranged then
            fronts=fronts+1
            if not guard or p.wall>guard.wall then guard=p end
            wall=max(wall,p.wall)
         end
         local g=p.form.faction
         if g then counts[g]=(counts[g]or 0)+1 end
      end
   end
   if alive==0 then return 0 end
   local shelter=.3*wall+health
   if gear(c,"51")>0 then shelter=shelter+max(75,wall*scale(c,"51",.35,.15))end
   shelter=shelter+wall*scale(c,"06",.10,.05)
   shelter=shelter*(1+scale(c,"02",.08,.04))+.60*scale(c,"03",.20,.08)*wall
   if alive<=3 then shelter=shelter*(1+scale(c,"16",.20,.10))end
   if fronts==0 and gear(c,"51")==0 then shelter=shelter*.78 end
   if gear(c,"25")>0 then damage=damage+.24*highest end
   local bonus=1
   for _,id in ipairs(names)do
      local n=counts[id]
      if n then
         local f=B.factions[id]
         local tier=0
         for i,t in ipairs(f.thresholds)do if n>=t then tier=i end end
         if tier>0 then
            local val=f.values[tier]
            if id=="engineer"then bonus=bonus+(next(c.gear)and .04 or 0)
            else bonus=bonus+val*.003*min(1,n/3)end
         end
      end
   end
   local mark=aura>0 and B.imprints.majesty[aura]
   if mark then bonus=bonus/math.sqrt((1-mark.atkDebuff)*(1-mark.hpDebuff))end
   local effective=.78*damage+.22*highest
   local team=math.sqrt(shelter*effective)*bonus*(1+min(.52,control*.26)+min(.32,sustain*.35))
   return team+.23*leader,guard
end

function V.chooseClass(u,c,choices,field)
   local f=T.form(u)
   local line,anchor={},0
   for _,ally in ipairs(field or {u})do
      if not ally.follower then
         if ally.id==u.id then
            line[#line+1]=u
         else
            line[#line+1]=ally
            local p=V.actor(ally,c)
            if not p.ranged then anchor=max(anchor,p.wall)end
         end
      end
   end
   local best,top
   for i,opt in ipairs(choices)do
      if not opt.locked then
         local key
         if u.rank==2 then key=f.children[1]
         elseif opt.class then key=assert(B.classes[opt.class],"Unknown class offer")
         else key=f.children[i]end
         local k=assert(B.forms[key],"New promotion branch")
         assert(k.parent==f.code)
         local trained=T.copy(u)
         trained.level=max(trained.level,k.minimum)
         local nextUnit=T.promoted(trained,key)
         local p=V.actor(nextUnit,c)
         local finish=nextUnit
         if k.rank==2 then
            local endKey=k.children[1]
            local qualified=T.copy(nextUnit)
            qualified.level=max(qualified.level,B.forms[endKey].minimum)
            finish=T.promoted(qualified,endKey)
         end
         local final=V.actor(finish,c)
         local n=.48*V.power(c,line,u,nil,nextUnit)+.52*V.power(c,line,u,nil,finish)
         if not final.ranged then
            n=n+max(0,final.wall-anchor)*(c.pressure and .18 or .105)+.16*final.wall*final.sustain
         elseif anchor>final.wall then n=n+.04*p.damage end
         -- Preserve the measured late recruitment and control endpoints.
         if preferred(k.code)then n=n+100000 end
         if opt.trait then
            local trait=({["22"]=10,["07"]=8,["15"]=9,["21"]=7,["06"]=5,["10"]=8,
                          ["16"]=5,["09"]=6,["01"]=4,["02"]=5,["32"]=-2})[opt.trait]
            n=n+(trait or 0)
         end
         if not best or n>top then best=i;top=n end
      end
   end
   return assert(best,"No available class")
end

-- Project the same branch we would take with both classes open, ignoring
-- as yet unrevealed traits. An actual offer always supersedes this estimate.
function V.project(x,c,roster,donor)
   while true do
      local f=T.form(x)
      local key=f.children[1]
      if not key or x.level<B.forms[key].minimum then return x end
      if #f.children>1 then
         local field={}
         for _,u in ipairs(roster)do if u~=donor then field[#field+1]=u end end
         key=f.children[V.chooseClass(x,c,{{},{}},field)]
      end
      x=T.promoted(x,key)
   end
end
end
