-- Matched conditional triggers. No effect is inferred from a zero meter.
do
local function optFor(id,var)
 if var==0 then return end
 local opts
 for _,d in pairs(R.catalog)do if id==d.id then opts=d.variants;break end end
 local s=0
 for j,t in ipairs(opts)do
    local p=t.chance or 1
    if j==var then return assert(R.rollForId(id,function()return s+p*.5 end))end
    s=s+p
 end
 error("variant")
end
local function trial(id,lv,w,mode)
 local option=optFor(id,lv)
 local b,ui=field(w)
 local sym=(id=="19" or id=="25")and"A"or"W"
 b:spawn(sym,1,{grade="normal"})
 b.rosterSpawnMeta[1].randomOption=option
 b.rosterSpawnMeta[1].randomOptions=option and {option}or{}
 local count=0
 if id=="11"then
    count=mode=="many"and 3 or mode=="one"and 1 or 0
    for i=1,count do
       b:spawn("S",1,{grade="normal"})
       b.rosterSpawnMeta[i+1].randomOption=nil;b.rosterSpawnMeta[i+1].randomOptions={}
    end
 end
 assert(b:beginBattle(area(),{}))
 local u
 for _,v in ipairs(b.allies)do if v.rosterIndex==1 then u=v end end
 assert(u)
 local r={id=id,lv=lv,w=w,mode=mode,option=option and option.variant.value,
      sudden=b.suddenDeathWave,starting=take(u,"sym dmg hp maxhp distance _baseDmg"),calls={},hits={},group={}}
 local function initial()
    for j=1,(w%10==5 and 376 or 40) do
       u.hp=u.maxhp
       for _,e in ipairs(b.enemies)do e.x=900 end
       b:update(1/60)
    end
    b.enemies={}
    local enemies={}
    for i=1,3 do
       assert(b:sandboxSpawnEnemy("Goblin",{}))
       local e=b.enemies[#b.enemies]
       enemies[i]=e
    end
    return enemies
 end
 local list=initial()
 local function opponent(v)
   for i,e in ipairs(list)do if v==e then return i end end
   return 0
 end
 local t=0
 local function hook(watch)
    watch(A,"afterDamage",function(_,who,e,n,o)
       if who==u then
          r.hits[#r.hits+1]={tick=t,index=opponent(e),n=n,basic=not not o.basicAttack,dmg=who.dmg}
       end
    end)
    for name,keys in pairs({opportunity_strikes={"basicDamage","hasDebuff"},predatory_instinct={"choose","select"},
              combat_experience={"basicDamage","onDeath"}})do
       for _,key in ipairs(keys)do
          watch(Z[name],key,function(...)
             local line=name.."."..key
             if not r.calls[line] then
                local actors={[u]="unit",[b]="field",[list[1]]="e1",[list[2]]="e2",[list[3]]="e3"}
                r.calls[line]=parameters(actors,...)
             end
          end)
       end
    end
 end
 local function simulate()
    for j=1,360 do
       t=j;u.x=225;u.y=205
       u.hp=u.maxhp
       for _,v in ipairs(b.allies)do
          if v~=u then
             v.x=255;v.y=205;v.stunT=1
             if j<90 then v.hp=1 end
          end
       end
       for i,e in ipairs(list)do
          if sym=="A"then
             e.x=({250,mode=="distant"and 330 or 150,315})[i]
             if mode=="edge"then e.x=({250,65,315})[i]end
          else e.x=245+40*(i-1)end
          e.y=205;e.maxhp=5000;e.hp=5000-i*100;e._baseMaxHP=5000
          if i==3 and mode=="low"then e.hp=150 end
          if id=="11"and j<90 then e.dmg=150;e._baseDmg=150;e.x=260+i*3
          else e.stunT=1 end
          if mode=="debuff"then e.stunT=1;e.blind={dur=2,source=u}end
          if mode=="clean"then e.stunT=nil;e.dmg=1;e._baseDmg=1 end
          if mode=="slow"then e.chill={dur=1,slowFrac=.5}end
       end
       b:update(1/60)
       if j%60==0 then r.group[#r.group+1]={living=#b.allies,atk=u.dmg,dead=b._waveAllyDeaths}end
       if b.mode~="battle"or b.gameOver then break end
    end
 end
 observed(hook,simulate)
 r.ticks=t;r.finish=take(u,"dmg hp _battleDamageDealt _battleTaken _battleKills")
 return r
end
suites.trait_trigger=function()
 local out={}
 local ids={["11"]={"zero","one","many"},["19"]={"close","distant","edge"},["20"]={"close"},
            ["21"]={"close"},["25"]={"close","low"},["27"]={"clean","stun","debuff","slow"}}
 for _,id in ipairs(sortedKeys(ids))do
    for _,mode in ipairs(ids[id])do
       for _,w in ipairs((id=="20"or id=="21")and {1,5,10,15,20,30,31,35,40,45,100}or{1})do
          for lv=0,(id=="25"and 1 or 5)do
             local key=table.concat({id,w,mode,lv},"/")
             out[key]=seeded(317,trial,id,lv,w,mode)
          end
       end
    end
 end
 return out
end
end

-- Record six isolated contacts with a ranged enemy and a melee control.
do
local function setgear(id,lv)
 return lv>0 and {{id,lv}} or {}
end
local function dust(lv,role,kind)
 local b,a=fixture(role,"normal",1,nil,setgear("07",lv))
 assert(b:sandboxSpawnEnemy(kind,{}))
 combatSetup(b,a,2)
 local e
 for _,v in ipairs(b.enemies)do if v.kind==kind then e=v;break end end
 assert(e)
 b.enemies={e}
 e.maxhp=1e6;e._baseMaxHP=e.maxhp;e.hp=e.maxhp
 a.hp=5000;a.maxhp=5000
 local v={id="07",lv=lv,s=role,kind=kind,base=Z.dust_cloak.baseRange(a),events={},hits={}}
 local tick=0
 local function install(set)
    local blocks=Z.dust_cloak.blocks
    local idx={[b]="b",[a]="a",[e]="e"}
    set(Z.dust_cloak,"blocks",function(...)
       local r={when=tick,args=parameters(idx,...)}
       v.events[#v.events+1]=r
       local function store(...)
          r.out=parameters(idx,...)
          return ...
       end
       return store(blocks(...))
    end)
 end
 substituted(install,function()
    for i=1,1500 do
       tick=i
       a.x=420;a.y=270;a.dmg=10
       e.x=kind=="Orc Axe Raider"and 500 or 440;e.y=270;e.dmg=40
       for n=2,#b.enemies do b.enemies[n].x=945 end
       local hp=a.hp
       b:update(1/60)
       if hp~=a.hp then v.hits[#v.hits+1]={tick=i,loss=hp-a.hp}end
       if #v.events>=6 or #v.hits>=6 then break end
    end
 end)
 v.actor=take(a,"hp maxhp _dustCloakBlocks _dustCloakBlocksLeft _battleTaken _battleTakenShield")
 return v
end
suites.cloak=function()
 local out={}
 for lv=0,4 do
    for _,sym in ipairs({"A","M","W","H","D","S"})do
       for _,enemy in ipairs({"Goblin","Orc Axe Raider"})do
          out[lv.."/"..sym.."/"..enemy]=seeded(811,dust,lv,sym,enemy)
       end
    end
 end
 return out
end
end
