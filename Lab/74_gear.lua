-- Compare the actual board operation and the skill-specific Bloom query
-- across both branches of every form. All positions are on the test field.
do
local W=Z.wooden_watchtower
local Bloom=Z.branching_bloom
local function setup(s,g,rank,j)
 local m
 if rank>1 then
    m=G.getPromotionOptions(spawnForm(s,g,1),2)[j]
    if rank==3 then m=G.getPromotionOptions(spawnForm(s,g,2,m),3)[1]end
 end
 return m
end
local function tower(sym,grade,rank,branch,mode)
 local b,ui=field(1)
 local item=copy(I.getById("29"))
 item.level=mode=="gear"and 2 or 1
 if mode~="absent"then ui._itemPurchased[1]=item end
 local c=setup(sym,grade,rank,branch)
 local args={grade=grade,rankOverride=rank}
 if c then args.subclass=c.id;args.subclassKey=c.id;args.subclassName=c.name end
 b.area=area()
 b:spawn(sym,1,args)
 b:spawn("A",1,{grade="normal"})
 for i=1,2 do
   local m=b.rosterSpawnMeta[i]
   m.randomOption=nil;m.randomOptions={};m.rankOverride=i==1 and rank or 1
 end
 for i=1,15 do b:update(1/60)end
 local a,friend=unpack(b.rosterUnits)
 local row={mode=mode,level=mode=="absent"and 0 or item.level,eligible=not not W.eligible(a)}
 row.can=not not W.canBoard(b,a)
 local t=W.rect(b)
 row.preparedRange=a.stats and a.stats.distance
 if t then
    -- The unit's actual position matters, even when coordinates are passed.
    a.x=t.cx;a.y=t.centerY-45
    if mode=="outside"then a.x=420;a.y=305 end
    row.x=a.x;row.y=a.y
    row.overlap=not not W.overlaps(b,a)
    row.seated=not not W.board(b,a,a.x,a.y)
    row.second=not not W.canBoard(b,friend)
    if mode=="remove"then row.removed=not not W.unboard(b,a)end
    row.occupied=not not a._watchtowerSeated
 end
 assert(b:beginBattle(area(),{}))
 local u,p
 for _,x in ipairs(b.allies)do if x.rosterIndex==1 then u=x else p=x end end
 local function state()
    local v=take(u,"distance hp maxhp dmg")
    v.mounted=not not W.mounted(u)
    if u._watchtower then v.tower=take(u._watchtower,"hp range destroyed")end
    return v
 end
 local mob={alive=true,side="enemy",x=490,y=218,hp=40}
 local function valid()
    local ids={}
    for _,x in ipairs(W.targets(mob,b.allies,function(a)return a.alive end,b))do
       ids[#ids+1]=x.rosterIndex
    end
    return ids
 end
 row.start=state()
 row.first=valid()
 p.alive=false;p.hp=0
 row.alone=valid()
 p.hp=p.maxhp;p.alive=true
 if W.mounted(u)then
    row.small=W.absorb(u,10,mob,{})
    row.middle=state()
    row.large=W.absorb(u,1000,mob,{})
 end
 row.finish=state()
 row.final=valid()
 return row
end

local function bloom(s,g,rank,j,lv)
 local b,a=fixture(s,g,rank,setup(s,g,rank,j),lv==0 and{}or{{"52",lv}})
 local r={level=lv,skill=idOf(a.primarySkillDef),flags={}}
 r.ratio=Bloom.ratio(b,a)or 0
 r.initialRange=a.distance
 for t=1,15 do b:update(1/60)end
 r.activeRange=a.distance
 if lv==1 and r.ratio>0 then
    for _,flag in ipairs({"isSummon","isClone","isShadowMinion","isFireSpirit","isFlameSpirit",
                         "isHusk","isUndyingSoul","_itemOwner","isGuardianGolem"})do
       local old=a[flag];a[flag]=true
       r.flags[flag]=Bloom.ratio(b,a)or 0
       a[flag]=old
    end
 end
 return r
end
suites.gear_forms=function()
 local out={}
 local function add(sym,grade,rank,j)
    local suffix=rank==1 and "1"or rank==2 and "2."..j or "3."..j..".1"
    local k=table.concat({sym,grade,suffix},"/")
    local v={tower={},bloom={}};out[k]=v
    for _,mode in ipairs({"default","gear","outside","remove","absent"})do
       if mode=="default"or mode=="gear"or v.tower.default.eligible then
          v.tower[mode]=seeded(153,tower,sym,grade,rank,j,mode)
       end
    end
    for lv=0,3 do v.bloom[lv+1]=seeded(153,bloom,sym,grade,rank,j,lv)end
 end
 for _,s in ipairs(symbols)do
    for _,g in ipairs(s=="Joker"and{"special"}or{"normal","advanced","rare","legendary","prism"})do
       add(s,g,1,0)
       for j=1,2 do for rank=2,3 do add(s,g,rank,j)end end
    end
 end
 return out
end
end

-- Compare credited item damage with individual HP losses. Short fixed windows.
do
local function trigger(sym,grade,rank,branch,lv,n,layout)
 local m=G.getPromotionOptions(spawnForm(sym,grade,1),2)[branch]
 local c=rank==2 and m or G.getPromotionOptions(spawnForm(sym,grade,2,m),3)[1]
 local b,a=fixture(sym,grade,rank,c,lv==0 and{}or{{"52",lv}})
 for i=2,n do assert(b:sandboxSpawnEnemy("Goblin",{}))end
 local ids={[b]="b",[a]="u"}
 local r={n=n,lv=lv,skill=idOf(a.primarySkillDef),layout=layout,hits={},extra={}}
 local tick=0
 local function install(watch)
    watch(A,"afterDamage",function(bf,who,target,amount,opt)
       if who==a then
          r.hits[#r.hits+1]={t=tick,i=ids[target],amount=amount,options=take(opt,"basicAttack battleSkillDamage skillDamage _branchingBloomHit indirect")}
       end
    end)
    watch(Z.branching_bloom,"extra",function(bf,u,index,base,e,n)
       if u==a then
          r.extra[#r.extra+1]={at=tick,id=ids[e],limit=base,index=index,raw=n}
       end
    end)
 end
 for i=1,25 do b:update(1/60)end
 r.ratio=Z.branching_bloom.ratio(b,a)or 0
 if sym=="W"and grade=="prism"then a.skill.flashCharge=100 end
 r.attack=a.dmg;r.targets=a.skill and a.skill.maxTargets
 a.skill.cdT=a.skill.cd-.02;a.skill.active=false;a.skill.ready=false
 observed(install,function()
    r.hp={};r.meter={};for i=1,160 do
       tick=i
       a.x=350;a.y=240
       for j,e in ipairs(b.enemies)do
          ids[e]=j;e.x=layout=="close"and(360+3*j)or(392+7*j);e.y=240
          e.hp=30000;e.maxhp=40000;e._baseMaxHP=40000;e.dmg=1;e.stunT=10
       end
       local before=a._battleItemDamageDealt
       b:update(1/60)
       if a._battleItemDamageDealt~=before then
          r.meter[#r.meter+1]={at=i,from=before,to=a._battleItemDamageDealt}
       end
       for j,e in ipairs(b.enemies)do
          if e.hp<30000 then r.hp[#r.hp+1]={at=i,id=ids[e]or j,loss=30000-e.hp}end
       end
    end
 end)
 return r
end
suites.bloom_hits=function()
 local out={}
 for _,spec in ipairs({{"A","normal",2,1},{"A","normal",3,1},{"A","normal",2,2},{"D","normal",3,2},{"A","advanced",2,2},{"W","prism",3,1},{"M","normal",2,1},{"S","prism",3,1},{"W","normal",3,2}})do
   for _,n in ipairs({2,7})do
    for lv=0,3 do
       for _,layout in ipairs({"close","far"})do
          local r=seeded(163,trigger,spec[1],spec[2],spec[3],spec[4],lv,n,layout)
          out[table.concat({r.skill,layout,n,lv},"/")]=r
       end
    end
   end
 end
 return out
end
end
