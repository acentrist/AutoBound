-- Map the first rarity roll and the within-tier draw independently.
do
local function offerFixture(task)
 local prev,lovePrev=math.random,love.math.random
 local original=getfenv(K.favoriteSet)
 local env={ui={_pickupCores={}},ipairs=ipairs,rawget=rawget}
 env._G=env
 local sequence,roll,integers
 local function sample(min,max)
    if min==nil then
       roll=roll+1
       return sequence[roll] or 0
    end
    local top=max or min
    if not integers[roll]then integers[roll]=top end
    return top
 end
 local function deal(count,index,point,options,guarantee)
    sequence=point;roll=0;integers={}
    math.random=sample;love.math.random=sample
    local result=K.offer(count,index,guarantee or 0,options or {})
    math.random=prev;love.math.random=lovePrev
    return result,roll,integers
 end
 local function favorites(ids)
    local list={}
    for i,id in ipairs(ids)do list[i]=K.getById(id).key end
    env.ui._pickupCores=list
 end
 setfenv(K.favoriteSet,env)
 local ok,r=pcall(task,deal,favorites)
 math.random=prev;love.math.random=lovePrev
 setfenv(K.favoriteSet,original)
 if not ok then error(r)end
 return r
end
local function bandTest(deal,index,l)
  local t={positions={},sizes={},steps={}}
  local prev
  for i=1,1000 do
    local point=(i-.5)/1000
    local c,_,ints=deal(l and 2 or 1,index,l and {.99999,.5,point,.5}or {point,.5})
    local def=c[#c]
    if l then assert(c[1].rarity=="L")end
    local tier=def.rarity
    if prev~=tier then table.insert(t.steps,{i=i,tier=tier});prev=tier end
    addCount(t.positions,tier)
    t.sizes[tier]=ints[l and 3 or 1]or 1
  end
  return t
end
local function coreBands(set,deal,favorites)
 local out={bands={},locked={},pool={}}
 set({});favorites({})
 for _,idx in ipairs({0,1,2,3,4,5,6,7,8,9,10,15,21,41,100,1000})do
   out.bands[tostring(idx)]=bandTest(deal,idx,false)
   if idx>1 then out.locked[tostring(idx)]=bandTest(deal,idx,true)end
 end
 local tierPoint={C=.01,U=.41,R=.81,L=.99}
 local function pool(held,boost,opts)
   local row={held=held,boost=boost,options=opts,tiers={}}
   set(held)
   favorites(boost)
   for tier,p in pairs(tierPoint)do
     local group={first={},others={},last={}}
     row.tiers[tier]=group
     local _,_,ints=deal(1,8,{p,.75,.5},opts)
     local n=ints[1]or 1
     group.n=n
     for i=1,10*n do
       local x=(i-.5)/(10*n)
       local sel,num=deal(1,8,{p,x,0},opts)
       addCount(group.first,sel[1].id.."/"..num)
       local next=deal(1,8,{p,x,.9999},opts)
       addCount(group.last,next[1].id)
       local third=deal(1,8,{p,.9999,x},opts)
       addCount(group.others,third[1].id)
     end
   end
   return row
 end
 out.pool.base=pool({},{})
 out.pool.pair=pool({},{"04","07"})
 out.pool.trap=pool({},{"22"})
 out.pool.both=pool({},{"22","23"})
 out.pool.mixed=pool({},{"15","27"})
 out.pool.merc=pool({},{},{MercContract=true})
 out.pool.held=pool({"04"},{"04","12"})
 out.pool.legend=pool({"22"},{"23"})
 out.pool.ready=pool({"04","07","12","19","15","22","27"},{"14","27"})
 return out
end
suites.core_guarantees=function()
 return machineTrials(function(machine,set)
   return offerFixture(function(deal,favorites)
     set({});favorites({})
     local out={}
     for i=1,3 do
        for f=0,2 do
          local r={complete={},ranges={}}
          out[i.."/"..f]=r
          for _,q in ipairs({{0,0,0,0,0,0},{.999,0,0,0,0,0},{0,0,.999,0,0,0},{0,0,0,0,.999,0},{0,0,0,0,0,0,.999,0},{.99,.99,.99,.99,.99,.99}})do
             local t,n,ints=deal(3,i,q,{},f)
             local row={rolls=n,ints=ints,r={},ids={}}
             for j,c in ipairs(t)do row.r[j]=c.rarity;row.ids[j]=c.id end
             table.insert(r.complete,row)
          end
          for _,axis in ipairs({1,3,5,7,9})do
             local hist={}
             for j=1,1000 do
                local v={[axis]=(j-.5)/1000}
                local t,n=deal(3,i,v,{},f)
                addCount(hist,t[1].rarity..t[2].rarity..t[3].rarity.."/"..n)
             end
             r.ranges[tostring(axis)]=hist
          end
        end
     end
     return out
   end)
 end)
end
suites.core_bands=function()
 return machineTrials(function(machine,set)
   return offerFixture(function(deal,favorites)return coreBands(set,deal,favorites)end)
 end)
end
local function laterChoices(deal,set,favorites,machine)
 local out={}
 local function run(name,held,boost,head,tier,slot)
    set(held);favorites(boost)
    local r={held=held,boost=boost,head=head,tier=tier,slot=slot,cards={},draws={}}
    out[name]=r
    for i=1,1000 do
       local x=(i-.5)/1000
       local input=copy(head)
       input[#input+1]=tier
       input[#input+1]=x
       input[#input+1]=.999
       local t,n=deal(slot,8,input)
       local k=t[slot] and (t[slot].id.."/"..n)or "none"
       addCount(r.draws,k)
       if i==1 then for j,c in ipairs(t)do r.cards[j]=c.id end end
    end
 end
 run("second_one",{},{"04"},{.01,0},.01,2)
 run("second_two",{},{"04","07"},{.01,0},.01,2)
 run("second_other",{},{"04","07"},{.01,.99,0},.01,2)
 run("third_two",{},{"04","07"},{.01,0,.01,0},.01,3)
 run("third_one",{},{"04","07"},{.01,0,.01,.99,0},.01,3)
 run("far",{},{"04","07"},{.4,.5,.4,.5},.01,3)
 run("reverse",{},{"07","04"},{},.01,1)
 run("empty",{"22","23",machine=="nudge"and "40"or "48"},{},{},.9999,1)
 run("heldThree",{"22","23",machine=="nudge"and "40"or "48","04"},{},{},.9999,1)
 return out
end
suites.core_later=function()
  return machineTrials(function(machine,set)
    return offerFixture(function(deal,favorites)return laterChoices(deal,set,favorites,machine)end)
  end)
end
-- Compare desired-set counts against independent three-card requests.
suites.core_counts=function()
  return machineTrials(function(machine,set)
    return offerFixture(function(deal,favorites)
      local out={}
      local function sample(name,order,guarantee,target,boost,held)
        local r={order=order,guarantee=guarantee,wanted=target,boost=boost,held=held or {},
                 counts={},trials=8000,selected={},tiers={{},{},{}}}
        out[name]=r
        set(r.held)
        favorites(boost)
        local keys={}
        for _,id in ipairs(target)do keys[id]=true end
        for i=1,r.trials do
          local t=K.offer(3,order,guarantee,{MercContract=false})
          local n=0
          local seen={}
          for j,c in ipairs(t)do
             assert(not seen[c.id] and #t==3)
             seen[c.id]=true
             addCount(r.selected,c.id)
             addCount(r.tiers[j],c.rarity)
             if keys[c.id]then n=n+1 end
          end
          addCount(r.counts,tostring(n))
        end
      end
      sample("base",1,0,{"15"},{})
      sample("first",1,2,{"15"},{"15"})
      sample("earlyPair",1,2,{"15","27"},{"15","27"})
      sample("second",2,2,{"22","15"},{"22","15"})
      sample("common",1,0,{"04","07"},{"04","07"})
      sample("late",8,0,{"22"},{"22"})
      sample("echo",8,2,{"22"},{"22"},{"04","07","12","15","19","27","14"})
      sample("competing",8,0,{"15"},{"15","27"})
      sample("held",4,2,{"14","15","27"},{"15","27"},{"04","07","15"})
      sample("mixed",8,2,{"15","27","19","22","07"},{"15","19"})
      return out
    end)
  end)
end
local function gateSituation(set,deal,favorites,policy)
 local defaults=module("ui.upgrade")._unlockNodeFor
 local calls={}
 local function accepts(key,id)
    local unlocked=not (defaults[key] or {})[id]
    if key=="core" and policy~="base" then
       unlocked=policy:find(K.getById(id).rarity,1,true)~=nil
    end
    calls[key.."/"..tostring(id)]=unlocked
    return unlocked
 end
 local up=module("ui.upgrade")
 local original=up.isContentUnlocked
 local env=getfenv(K.favoriteCandidates)
 local function seen(state)
    local fake={}
    fake.seen=function()return state end
    local context=setmetatable({require=function(k)
       if k=="src.game.discovery" then return fake end
       return require(k)
    end},{__index=env})
    setfenv(K.favoriteCandidates,context)
    local ids={}
    for _,c in ipairs(K.favoriteCandidates())do ids[#ids+1]=c.id end
    return ids
 end
 local function run()
    set({});favorites({})
    local tally={calls=calls,dist={},afterL={},first={},sizes={}}
    up.isContentUnlocked=accepts
    tally.seen=seen(true)
    tally.unseen=seen(false)
    setfenv(K.favoriteCandidates,env)
    for i=1,1000 do
       local p=(i-.5)/1000
       local t,_,bag=deal(1,8,{p,0})
       addCount(tally.dist,t[1]and t[1].rarity or "none")
       if t[1]then tally.sizes[t[1].rarity]=bag[1]or 1 end
       local first=deal(1,1,{p,0},nil,1)
       addCount(tally.first,first[1]and first[1].rarity or "none")
       local after=deal(2,8,{.99,0,p,0})
       if after[1] and after[1].rarity=="L"then addCount(tally.afterL,after[2]and after[2].rarity or "none")end
    end
    return tally
 end
 local ok,t=pcall(run)
 up.isContentUnlocked=original
 setfenv(K.favoriteCandidates,env)
 if not ok then error(t)end
 return t
end
suites.core_eligibility=function()
 return machineTrials(function(machine,set)
    return offerFixture(function(deal,favorites)
       local out={}
       for _,policy in ipairs({"CURL","base","CUR","CUL","CRL","URL","CU","CR","CL","UR","UL","RL","C","U","R","L","none"})do
          out[policy]=gateSituation(set,deal,favorites,policy)
       end
       return out
    end)
 end)
end
end

do
local function offerWindow(reset,env,spec)
 local _,_,ui=reset(spec.held or {},500,spec.wave)
 local openSource=dependencyOf(_G.resumeDeferredCoreSelect,"offer coreSelectionsMade")
 local step=dependencyOf(_G.setCoreChoiceState,"coreSelectionsMade")
 local d={config=spec}
 local up=module("ui.upgrade")
 local function bind(v,has)
    if v==up then return {
      getFirstCoreUncommonGuarantee=function()return spec.guarantee or 0 end,
      getStartingMercContractCount=function()return spec.merc or 0 end,
      getFirstCoreSpinReqDelta=function()return -(spec.early or 0) end
    }end
    if has then
       return privateHandler(v,env,bind)
    end
    if type(v)=="number"then return 0 end
    if type(v)=="boolean"then return false end
    if type(v)=="table"then return {}end
 end
 local begin=privateHandler(openSource,env,bind)
 local nextOffer=privateHandler(step,env,bind)
 local skip=privateHandler(dependencyOf(_G.skipPendingCoreSelection,"spinCountdown"),env,bind)
 local req=env.require
 local virtual=setmetatable({},{__index=K})
 env.require=function(p)
   if p=="src.game.cores"then return virtual end
   return req(p)
 end
 env.hasFirstCoreUncommonGuarantee=privateHandler(_G.hasFirstCoreUncommonGuarantee,env,bind)
 env.RuntimeDiagnostics={note=nothing}
 env.canOpenCoreSelectionCountdownModal=function()return true end
 env.coreSelectionsMade=spec.count or 0
 env.coreFreeRerollsRemaining=spec.free or 0
 env.CoreSelectFlow=module("ui.flow").core_select
 env.Tutorial={isUnderway=never}
 env.scrollIntroAnim={slideState="done",spinCountdown=0}
 env.countupAnim={}
 env.spinBtnPressed=false
 ui._coreSelect={active=false}; ui._coreSelectRerollCost=spec.cost
 ui.scrollIntroAnim=env.scrollIntroAnim;ui._coreMsg={}
 virtual.offer=function(n,j,a,b)
   d.args={n=n,index=j,guarantee=copy(a),options=copy(b)}
   return K.offer(n,j,a,b)
 end
 begin({force=true})
 d.modal=take(ui._coreSelect,"active rerollCost _paidRerollCost _usesUpgradeFreeReroll fromCountdown")
 d.count=env.coreSelectionsMade;d.cache=take(ui._coreSelectOffersCache or {},"order waveId")
 d.next=nextOffer()
 d.order={}
 for _,v in ipairs(ui._coreSelect.offers or {})do table.insert(d.order,v.id)end
 ui._coreSelect.active=false
 skip()
 d.after=take(env.scrollIntroAnim,"spinCountdown countdownModalPending countdownModalTriggered")
 d.changed=env.coreSelectionsMade
 return d
end
suites.core_windows=function()
 return withSession("nudge",function(reset,env)
   local out={}
   for i=0,13 do
     local t={}
     out[tostring(i)]=t
     for j=0,3 do
       local spec={wave=j==0 and 2 or 41,count=i,free=j==1 and 0 or j,merc=j==1 and 0 or 1,guarantee=j,
                   early=j==2 and 1 or 0, cost=j==3 and 9 or 1}
       if j==3 then spec.held={"04","07"} end
       t[#t+1]=offerWindow(reset,env,spec)
     end
   end
   return out
 end)
end
end
