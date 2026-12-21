-- Trigger skill callbacks and pair them with no-kill, no-ally or unequipped controls.
do
local names={"spell_echo","shadow_harvest","ruin_tremor","victory_signal","predatory_instinct","opportunity_strikes","combat_experience","chain_casting","crossfire_flare","reapers_hourglass","necklace_of_unity"}
local methods={spell_echo="arm replay record release charge scale scaleHeal",shadow_harvest="onKill",ruin_tremor="onKill stomp",victory_signal="activate onKill",
               chain_casting="begin recordDamage onDeath",combat_experience="basicDamage",
               opportunity_strikes="basicDamage",predatory_instinct="select choose",reapers_hourglass="refund",
               crossfire_flare="select commit onDeath",necklace_of_unity="modifyDamage engaged bonus"}
local function fact(v,idx)
 if type(v)=="number"and (v~=v or math.abs(v)==math.huge)then return "nonfinite" end
 if type(v)~="table"then
    if type(v)=="string"and #v<54 then return v end
    return argLabel(v,idx)
 end
 if idx[v]then return idx[v]end
 local r={}
 for k,x in pairs(v)do
    if type(k)=="string"and #k<40 and k:match("^[_%a][_%a%d]*$")then
       r[k]=type(x)=="number"and (x~=x or math.abs(x)==math.huge)and "nonfinite"or type(x)=="string"and #x<48 and x or argLabel(x,idx)
    end
 end
 return next(r)and r or "list"..#v
end
local function details(v,idx,names)
 local t={}
 for k in names:gmatch("%S+")do if v[k]~=nil then t[k]=fact(v[k],idx)end end
 return t
end
local function run(mode,level,variant)
 local s,rank,grade,index="A",3,"normal",1
 if mode=="shield"or mode=="ruin"then s="W";grade="legendary";index=2;rank=mode=="shield"and 2 or 3
 elseif mode=="signal"or mode=="wings"then s="H";grade="rare";index=2;rank=mode=="signal"and 2 or 3
 elseif mode=="echo"or mode=="mirror"then s="M";grade="prism";index=1;rank=mode=="echo"and 2 or 3
 elseif mode=="unity"or mode=="strike"or mode=="pick"then rank=1 end
 local b,ui=field(1)
 local function create(sym,g,n,j,trait)
    local args={grade=g,rankOverride=n}
    if n>=2 then
       local c=G.getPromotionOptions(spawnForm(sym,g,1),2)[j]
       if n==3 then c=G.getPromotionOptions(spawnForm(sym,g,2,c),3)[1]end
       args.subclass=c.id;args.subclassKey=c.id;args.subclassName=c.name
    end
    b:spawn(sym,1,args)
    local m=b.rosterSpawnMeta[#b.rosterSymbols]
    local tr=trait and R.rollForId(trait,function()return ({.05,.45,.73,.86,.98})[variant or 1]end)
    m.randomOption=tr;m.randomOptions=tr and {tr}or{}
 end
 local function wear(k)
    if level==0 then return end
    local d=copy(I.getById(k));d.level=level;ui._itemPurchased[#ui._itemPurchased+1]=d
 end
 local tr=({strike="27",pick="25",timer="30",chain="30"})[mode]
 create(s,grade,rank,index,level>0 and tr or nil)
 if mode=="timer"or mode=="refund"then wear("28")end
 if mode=="flare"or mode=="unity"then
    if mode=="flare"then wear("57")else wear("44")end
    create("S","normal",1,1)
    create("W","normal",1,1)
    create("M","normal",1,1)
 elseif s=="M"and level>0 then
    create("A","normal",2,1)
    create("S","normal",2,1)
 elseif s=="H"then create("A","normal",1,1)end
 assert(b:beginBattle(area(),{}))
 local a=b.allies[1]
 local t={actor=s,rank=rank,grade=grade,branch=index,level=level,variant=variant,calls={},counts={},stats={},ev={},hits={},skill=idOf(a.primarySkillDef)}
 local enemies={}
 local idx={[b]="b",[ui]="ui",[b.allies]="allies",[b.enemies]="enemies"}
 for j,x in ipairs(b.allies)do
    idx[x]="a"..j;if x.skill then idx[x.skill]="s"..j end
 end
 for i=2,7 do assert(b:sandboxSpawnEnemy("Goblin",{}))end
 for i=1,25 do b:update(1/60)end
 local weak=({timer=4,chain=4,refund=4,flare=4,unity=0,echo=0,mirror=0,strike=0,pick=0})[mode]or 5
 if level==0 and (s=="W"or s=="H")then weak=0 end
 t.weak=weak
 for j,e in ipairs(b.enemies)do
    idx[e]="e"..j;enemies[j]=e
    e.hp=j<=weak and 1 or mode=="pick"and (80000-5000*j) or 90000
    e.maxhp=100000;e._baseMaxHP=100000
 end
 local tick=0
 local function snap()
    local d={tick=tick,scene=details(b,idx,"_waveTimeAcc _crossfireFlare _victorySignal"),info={}}
    for j,v in ipairs(b.allies)do
       d.info[j]={unit=details(v,idx,"_victorySignal _victorySignalT _victoryASPD _spellEcho _battleSkillDamageDealt _reapersHourglassReady"),
          skill=details(v.skill or{},idx,"cd cdT _chainCast _chainResetCredit victoryCharge harvestCooldown aspdBonus tremorHits"),meter=take(v,"dmg hp maxhp _battleKills _battleDamageDealt _battleSkillDamageDealt atkPeriod distance")}
    end
    t.stats[#t.stats+1]=d
 end
 local function attach(set)
    for _,name in ipairs(names)do
       local obj=U[name]or Z[name]
       for key in methods[name]:gmatch("%S+")do
          local fn=obj[key]
          local label=name.."/"..key
          local count=0
          local focus=name=="spell_echo"and s=="M"or name=="predatory_instinct"and tr=="25"or name=="opportunity_strikes"and tr=="27"or name=="combat_experience"and tr=="27"or
                      name=="chain_casting"and tr=="30"or name=="reapers_hourglass"and(mode=="timer"or mode=="refund")or name=="crossfire_flare"and mode=="flare"or
                      name=="necklace_of_unity"and mode=="unity"or name=="shadow_harvest"and mode=="shield"or name=="ruin_tremor"and mode=="ruin"or name=="victory_signal"and s=="H"
          if focus then
             set(obj,key,function(...)
                count=count+1
                t.counts[label]=count
                local c={tick=tick,key=label}
                if count<=12 or name=="crossfire_flare"and key=="commit"then
                   c.args={}
                   for i=1,select("#",...)do c.args[i]=fact(select(i,...),idx)end
                   t.calls[#t.calls+1]=c
                end
                local function collect(...)
                   if c.args then
                      c.out={};for i=1,select("#",...)do c.out[i]=fact(select(i,...),idx)end
                   end
                   return ...
                end
                return collect(fn(...))
             end)
          end
       end
    end
    local hit=A.afterDamage
    set(A,"afterDamage",function(f,u,e,n,opt,...)
       if #t.hits<100 then t.hits[#t.hits+1]={tick=tick,source=idx[u],target=idx[e],n=n,options=fact(opt,idx)}end
       return hit(f,u,e,n,opt,...)
    end)
 end
 local ready=({timer=true,chain=true,refund=true,flare=true})[mode]or s=="M"
 if tr and level>0 then t.trait=tr;t.value=a.randomOption and a.randomOption.variant.value end
 if ready and a.skill then a.skill.cdT=a.skill.cd-.02;a.skill.active=false;a.skill.ready=false end
 snap()
 substituted(attach,function()
    local kills=0
    for i=1,800 do
       tick=i
       for j,u in ipairs(b.allies)do
          u.x=j==1 and 400 or (s=="H"and 135 or 391+j)
          u.y=240
          if j>1 and s=="M"and i==95 then u.skill.cdT=u.skill.cd-.03 end
       end
       for j,e in ipairs(enemies)do
          e.x=(s=="M"or s=="H"or s=="W"or mode=="flare"or mode=="unity")and ((mode=="flare"or mode=="unity")and 412 or 419)+j*2 or 440+j*8
          e.y=240;e.dmg=1;e.stunT=2
       end
       local cd=a.skill and a.skill.cdT
       b:update(1/60)
       if (a._battleKills or 0)~=kills or (cd and a.skill and (a.skill.cdT or 0)>cd+.15)then
          kills=a._battleKills or 0
          t.ev[#t.ev+1]={tick=i,kills=kills,prior=cd,after=a.skill and a.skill.cdT}
          if #t.stats<8 then snap()end
       end
       if i==100 or i==270 or i==570 then snap() end
       if b.mode~="battle"then break end
    end
    snap()
 end)
 return t
end
suites.contact_triggers=function()
 local out={}
 for _,mode in ipairs({"echo","mirror","shield","ruin","wings","signal","timer","refund","chain","flare","unity","strike","pick"})do
    for lv=0,({timer=2,refund=2,flare=3,unity=2})[mode]or 1 do
       local label=mode.."/"..lv
       for vi=1,(lv>0 and(mode=="chain"or mode=="timer"))and 5 or 1 do
          local key=vi==1 and label or label.."/"..vi
          out[key]=seeded(379,run,mode,lv,vi)
       end
    end
 end
 return out
end
end
