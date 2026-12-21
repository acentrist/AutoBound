-- Trait candidates at spawn, both promotions, and class selection.
-- The donor path uses synthetic donor levels. The stone path forces
-- a rank target independently of the probability of receiving a pack.
do
suites.trait_weights=function()
 local tier=dependencyOf(R.rollForSpawnExcluding,"rarity common floor")
 local spawn=dependencyOf(R.rollForSpawn,"rarity common floor")
 local out={}
 local function subset(mask)
   local picked={}
   local sizes={common=0,rare=0,legend=0}
   for _,d in ipairs(R.catalog)do
      local k=d.rarity
      if mask:find(k,1,true)and sizes[k]<({common=4,rare=3,legend=2})[k] then
         sizes[k]=sizes[k]+1
         picked[#picked+1]=d
      end
   end
   return picked
 end
 for _,mask in ipairs({"common rare legend","common rare","common legend","rare legend","common","rare","legend"})do
    local pool=subset(mask)
    for i=1,3 do
       local selectTier=i==1 and spawn or tier
       local rank=i>1 and i or nil
       local row={rank=i,mask=mask,ids={},shares={},within={},counts={},bins=10000}
       out[i.."/"..mask]=row
       for j,d in ipairs(pool)do row.ids[j]=d.id end
       local first={}
       for j=1,row.bins do
          local function random()return (j-.5)/row.bins end
          local choice=selectTier(pool,random,rank)
          assert(type(choice)=="table"and choice.rarity,"Unrecognized tier draw")
          addCount(row.shares,choice.rarity)
          if not first[choice.rarity]then first[choice.rarity]=j end
       end
       for k,p in pairs(first)do
          local counts={};row.within[k]=counts
          for j=1,120 do
             local n=0
             local function random()n=n+1;if n==1 then return (p-.5)/row.bins end;return (j-.5)/120 end
             local choice=selectTier(pool,random,rank)
             addCount(counts,choice.id)
             addCount(row.counts,n)
          end
       end
    end
 end
 return out
end
end

do
-- Re-run a query on the exact arguments observed at the roster boundary.
-- Copy only the selector. Expose the IDs that reach the rarity draw, then
-- discard the artificial pick. This costs no draws on the scenario RNG.
local function optionPool(fn,env)
 local seen
 local function bind(v,has)
    if has and has("rarity common floor")then
       return function(entries)
          seen={}
          for i,t in ipairs(entries)do seen[i]=t.id end
          return entries[1]
       end
    end
    return v
 end
 local inner=privateHandler(fn,env,bind)
 return function(...)
    seen=nil
    inner(...)
    return assert(seen,"No rarity pool")
 end
end
local function traitOnlyList(u)
 local ids={}
 for i,d in ipairs(u.randomOptions or{})do ids[i]=d.id end
 return ids
end
local function enabledTraits(set,profile,on)
 profile[6](on)
 local source=module("ui.upgrade")
 for name in ("getMaxUnitBonus getPromotionTraitChoiceUnlocked isUnlockNodeOwned isPrismOpen getFactionSynergyUnlocked"):gmatch("%S+")do
    set(source,name,profile[2][name])
 end
end
local function traitCapture(reset,env,profile,pools,sym,grade,branch,final,mode,source)
 local _,b,ui=reset({},550,41)
 b.sandboxMode=false;b.area=area()
 local prefix=sym.."/"..grade.."/"
 local feeding=false
 local row={source=source,inputs={},base=prefix.."1",branch=branch,final=final,mode=mode,draws={},promotions={},promoted=0}
 local orig=env.require
 local deps={["src.game.awakening"]=A,["src.ui.upgrade"]=profile[2],["src.data.skill"]=D,["src.data.randomoption"]=R,["src.game.power"]=P}
 env.require=function(k)return deps[k]or orig(k)end
 local act=promotionEngine(env,b,ui,row)
 local function store(code,record)
    if not pools[code]then pools[code]=record
    else assert(json(pools[code])==json(record),"Inconsistent pool "..code)end
 end
 local function hooks(set)
    enabledTraits(set,profile,mode=="full")
    local spawn,roll=R.rollForSpawn,R.rollForSpawnExcluding
    local intro,offer=optionPool(spawn,env),optionPool(roll,env)
    local function probe(skip,t,g,rank,active,basic,attack,ranged,bounty,ctx)
       local pick=not skip
       local code=prefix.."1"
       local pool
       local flags={active=not not active,basic=not not basic,attack=not not attack,
                    ranged=not not ranged,bounty=not not bounty}
       local function draw()return .25 end
       local x={}
       local actual
       if pick then
          pool=intro(draw,g,rank,active,basic,attack,ranged,bounty,ctx)
          store(code,{ids=pool,flags=flags})
          actual=spawn(t,g,rank,active,basic,attack,ranged,bounty,ctx)
       else
          local u,opt=ctx.unit,ctx.choice
          code=rank==2 and prefix.."2."..#row.draws or prefix.."3."..branch..".1"
          local function eval(ids)return offer(ids,draw,g,rank,active,basic,attack,ranged,bounty,ctx)end
          pool=eval(copy(skip))
          local first,list=u.randomOption,u.randomOptions
          u.randomOption=nil;u.randomOptions={}
          local fresh=eval({})
          u.randomOption=first;u.randomOptions=list
          local q={ids=fresh,flags=flags,choice=opt.id,heal=D.hasHealSkillForUnit(opt)}
          q.test={active=D.hasActiveSkillForUnit(opt),basic=R.canBasicAttack(opt),
                  attack=D.hasAttackSkillForUnit(opt),ranged=R.canRangedBasicAttack(opt,u),bounty=R.canEarnBounty(opt)}
          store(code,q)
          x.held=traitOnlyList(u)
          x.skip=sortedKeys(skip)
          actual=roll(skip,t,g,rank,active,basic,attack,ranged,bounty,ctx)
       end
       x.code=code;x.pool=pool;x.id=actual.id;x.variant=copy(actual.variant)
       row.draws[#row.draws+1]=x
       return actual
    end
    set(R,"rollForSpawn",function(...)
       if feeding then return spawn(...)end
       return probe(nil,...)
    end)
    set(R,"rollForSpawnExcluding",probe)
 end
 return substituted(hooks,function()
    b:spawn(sym,1,{grade=grade,stoneRankTarget=source=="stone"and 3 or nil})
    local function feed(rank)
       feeding=true
       b:spawn("A",1,{grade="normal",rankOverride=1})
       local meta=assert(b.rosterSpawnMeta[2])
       meta.randomOption=nil;meta.randomOptions={}
       b:update(1/60)
       local a,v=b.rosterUnits[1],assert(b.rosterUnits[2])
       local aim=C.evolution.rankThresholds[grade][rank]
       v.absorbLV=(aim-a.absorbLV-1)*3
       a.x=155;a.y=265
       local r={donor=v.absorbLV,prior=a.absorbLV}
       local rec=resolveVictim(b,a,v)
       r.action=rec.action.kind;r.actual=a.absorbLV;r.pending=a.pendingRank
       r.n=#b.rosterUnits
       row.inputs[#row.inputs+1]=r
       b.absorbMode=false
       feeding=false
    end
    for tick=1,45 do
       b:update(1/60)
       if source=="donor"and (tick==2 or tick==22)then feed(tick==2 and 2 or 3)end
       local m=b.classSelect
       if m and m.ru and m.targetRank then
          local pos=m.targetRank==2 and branch or final
          local offer={}
          for j,opt in ipairs(m.options)do offer[j]={id=opt.id,trait=opt.randomOption.id,locked=not not opt.locked}end
          local r={rank=m.targetRank,at=tick,choices=offer,pos=pos,prior=traitOnlyList(m.ru)}
          row.promotions[#row.promotions+1]=r
          local chosen=copy(m.options[pos]);chosen.choiceIndex=pos
          act(b,chosen)
          r.applied=m.applied
          r.after=traitOnlyList(m.ru)
          r.choice=m.ru.subclassKey
          b.classSelect=nil
       end
    end
    local u=assert(b.rosterUnits[1])
    row.endState=take(u,"sym grade rank absorbLV subclassKey")
    row.endState.traits=traitOnlyList(u)
    row.endState.owner=A.identity(u)
    return row
 end)
end
suites.trait_deals=function()
 local profile={detachedProfile()}
 return withSession("nudge",function(reset,env)
    local out={paths={},pools={base={},full={}}}
    for _,sym in ipairs(symbols)do
       for _,grade in ipairs(sym=="Joker"and {"special"}or C.unitGrades.order)do
          for _,mode in ipairs({"base","full"})do
             for _,source in ipairs({"stone","donor"})do
             for branch=1,2 do
                for pick=1,(mode=="full"and 3 or 1)do
                   local key=table.concat({sym,grade,mode,branch,pick,source},"/")
                   local r=seeded(5700+branch*31+pick,traitCapture,reset,env,profile,out.pools[mode],sym,grade,branch,pick,mode,source)
                   out.paths[key]=r
                end
                end
             end
          end
       end
    end
    return out
 end)
end

suites.trait_controls=function()
 local profile={detachedProfile()}
 return withSession("nudge",function(reset,env)
   local s,b,ui=reset({},550,41)
   b.area=area();b.sandboxMode=false
   local out={variants={},capacity={},requires={},isolated={},conflicts={}}
   return substituted(function(set)enabledTraits(set,profile,true)end,function()
      local function r01()return .01 end
      local ids,defs={},{}
      for _,d in ipairs(R.catalog)do
         local row={values={},missed=0,bins=1000};out.variants[d.id]=row
         defs[d.id]=d
         ids[d.id]=true
         local labels={}
         for i,v in ipairs(d.variants)do
            labels[v.value or "-"]=i
            row.values[i]=0
         end
         for j=1,row.bins do
            local v=R.rollForId(d.id,function()return (j-.5)/row.bins end)
            if not v then row.missed=row.missed+1
            else
               assert(v.id==d.id)
               local index=assert(labels[v.variant.value or "-"])
               row.values[index]=row.values[index]+1
            end
         end
      end
      local u={sym="A",grade="rare",rank=1,randomOptions={}}
      b.rosterUnits={u}
      local opt=G.getPromotionOptions(u,2)[1]
      local ctx={battlefield=b,unit=u,choice=opt}
      local offer=optionPool(R.rollForSpawnExcluding,env)
      for i=0,5 do
         out.requires[i+1]=offer({},r01,"rare",2,i~=1,i~=2,i~=3,i~=4,i~=5,ctx)
      end
      for _,id in ipairs(sortedKeys(ids))do
         local block=copy(ids);block[id]=nil
         local promotion=R.rollForSpawnExcluding(block,r01,"rare",2,true,true,true,true,true,ctx)
         local spawn=R.rollForSpawnExcluding(block,r01,"rare",nil,true,true,true,true,true,ctx)
         out.isolated[id]={spawn=spawn and spawn.id or false,promotion=promotion and promotion.id or false}
      end
      for bonus=0,3 do
         substituted(function(set)
            set(module("ui.upgrade"),"getMaxUnitBonus",function()return bonus end)
         end,function()
            b.rosterUnits={u}
            for bodies=1,10 do
               if bodies>1 then b.rosterUnits[bodies]={sym="W",grade="advanced",randomOptions={}}end
               local available=offer({},r01,"rare",2,true,true,true,true,true,ctx)
               local heavy=false
               for _,id in ipairs(available)do if id=="32"then heavy=true end end
               out.capacity[#out.capacity+1]={bodies=bodies,bonus=bonus,slots=b:getOwnedUnitCount(),
                  acquire=Z.heavyweight.canAcquire(b,u),offered=heavy,
                  pick=Z.heavyweight.choiceAllowed(b,u,{randomOption={id="32"}})}
            end
         end)
      end
      b.rosterUnits={u}
      -- The unlisted 14 is supplied only to check its declared conflict.
      substituted(function(set)set(R,"isUnlocked",function()return true end)end,function()
         for _,hold in ipairs({"14","32"})do
            local row={};out.conflicts[hold]=row
            local other=hold=="14"and "32"or "14"
            u.randomOptions={}
            row.open=R.isContextEligible(defs[hold],ctx,{})
            row.skip=R.isContextEligible(defs[hold],ctx,{[other]=true})
            u.randomOptions={{id=other}}
            row.held=R.isContextEligible(defs[hold],ctx,{})
         end
      end)
      return out
   end)
 end)
end

-- Independent real random-option calls with one fixed branch. Reuse the
-- two parent contexts after each trial and update only the held options.
local function trialRoll(sym,grade,branch,mode,n)
 local b=field(1)
 b.sandboxMode=false;b.area=area()
 local initial=spawnForm(sym,grade,1)
 local two=G.getPromotionOptions(initial,2)
 local mid=spawnForm(sym,grade,2,two[branch])
 local last=G.getPromotionOptions(mid,3)[1]
 local family=sym.."/"..grade.."/"
 local row={mode=mode,branch=branch,code=family.."3."..branch..".1",n=n,
    first={},selected={},available={},lastOffered={},picked={},all={},allMax={}}
 local function traits(opt,subject)
    return {D.hasActiveSkillForUnit(opt),R.canBasicAttack(opt),D.hasAttackSkillForUnit(opt),
            R.canRangedBasicAttack(opt,subject),R.canEarnBounty(opt),{battlefield=b,unit=subject,choice=opt}}
 end
 local t1,t2=traits(two[1],initial),traits(two[2],initial)
 local t3=traits(last,mid)
 local function draw(t,ref,rank)
    local z=R.rollForSpawnExcluding(ref,love.math.random,grade,rank,unpack(t))
    ref[z.id]=true
    return z
 end
 local highest={}
 for _,d in ipairs(R.catalog)do highest[d.id]=d.variants[#d.variants].value or "-"end
 local function record(d)
    addCount(row.all,d.id)
    if (d.variant.value or "-")==highest[d.id]then addCount(row.allMax,d.id)end
 end
 local final=mode=="full"and 3 or 1
 for j=1,n do
    local a=R.rollForSpawn(love.math.random,grade,nil,nil,true,nil,nil,true)
    initial.randomOption=a;initial.randomOptions={a}
    b.rosterUnits[1]=initial
    local skip={[a.id]=true}
    local p=draw(t1,skip,2)
    local q=draw(t2,skip,2)
    local second=branch==1 and p or q
    mid.randomOptions={a,second};mid.randomOption=a
    b.rosterUnits[1]=mid
    addCount(row.first,a.id);addCount(row.selected,second.id)
    record(a);record(second)
    local exclude={[a.id]=true,[second.id]=true}
    for i=1,final do
       local z=draw(t3,exclude,3)
       if i==1 then addCount(row.picked,z.id)end
       if i==final then addCount(row.lastOffered,z.id)end
       addCount(row.available,z.id)
       record(z)
    end
 end
 return row
end
suites.trait_trials=function()
 local profile={detachedProfile()}
 return withSession("nudge",function(reset,env)
    local out={}
    for _,spec in ipairs({{"W","prism",1},{"W","prism",2},{"A","prism",2},{"D","prism",2},
              {"M","normal",2},{"M","advanced",2},{"Joker","special",2}})do
       for _,mode in ipairs({"base","full"})do
          local sym,grade,branch=unpack(spec)
          local name=table.concat({sym,grade,mode,branch},"/")
          status("Trait trials "..name)
          local s,b,ui=reset({},550,41)
          out[name]=substituted(function(set)enabledTraits(set,profile,mode=="full")end,function()
              return seeded(1193+branch,trialRoll,sym,grade,branch,mode,8000)
          end)
       end
    end
    return out
 end)
end
end
