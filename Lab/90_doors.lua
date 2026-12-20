do
-- Use the actual countdown opener with fixed abstract hands. Only the deal
-- payload is supplied, so a second window can be recognized independently.
local function doorOpener(env,ui,log)
 local source=dependencyOf(_G.resumeDeferredCoreSelect,"offer coreSelectionsMade")
 local function bind(v,has)
    if v==module("ui.upgrade") then return {getFirstCoreUncommonGuarantee=zeroCost,getStartingMercContractCount=zeroCost,
                                           getFirstCoreSpinReqDelta=zeroCost}end
    if has then return privateHandler(v,env,bind)end
    if type(v)=="number"then return 0 end
    if type(v)=="boolean"then return false end
    if type(v)=="table"then return {}end
 end
 local begin=privateHandler(source,env,bind)
 local req=env.require
 local co=setmetatable({},{__index=K})
 env.require=function(k)
    if k=="src.game.cores"then return co end
    return req(k)
 end
 local n=0
 co.offer=function(size,order,bonus,options)
    n=n+1
    log[n]={order=order,size=size,bonus=bonus}
    return {copy(K.getById(n==1 and "15"or n==2 and "07"or"11")),copy(K.getById("04")),copy(K.getById("05"))}
 end
 env.hasFirstCoreUncommonGuarantee=privateHandler(_G.hasFirstCoreUncommonGuarantee,env,bind)
 env.RuntimeDiagnostics={note=nothing}
 env.canOpenCoreSelectionCountdownModal=function()return true end
 env.Tutorial={isUnderway=never,isRunning=never}
 env.spinBtnPressed=false
 ui._coreSelect={active=false};ui.scrollIntroAnim=env.scrollIntroAnim;ui._coreMsg={}
 local function open()
    begin({force=true,fromCountdown=true})
    local h=ui._coreSelect
    assert(h.active and h.fromCountdown,"Missing bonus hand")
    log[n].price=h.rerollCost
    log[n].paid=h._paidRerollCost
    log[n].free=h._usesUpgradeFreeReroll
 end
 return open
end
local function drive(env,b,ui,idle,press,run,cfg)
 local open=doorOpener(env,ui,run.requests)
 b.endless.doorDepth=cfg.depth
 local offer=assert(E.doorOffer(b,ui))
 local selected
 for i,card in ipairs(offer.doors)do
   if card.reward==cfg.reward then selected=assert(E.chooseDoor(b,i));break end
 end
 run.choice=assert(selected)
 local prev=env.require
 env.require=function(k)if k=="src.game.endless"then return E end;return prev(k)end
 run.gold={}
 env.addCoinPopup=function(n)run.gold[#run.gold+1]=n end
 local function bind(v)
   if v==Q then return {onEssenceChange=function(n)run.received=n end}end
   error("Unexpected door dependency")
 end
 env.__slotGrantBonusCoreChoice=privateHandler(_G.__slotGrantBonusCoreChoice,env,bind)
 local reward=privateHandler(_G.__slotEndlessDoorReward,env,bind)
 local t=env.scrollIntroAnim
 t.spinCountdown=cfg.wait;t.countdownModalPending=cfg.wait==0;t.countdownModalTriggered=false
 ui._coreSelect={active=false}
 local function state(label)
    local x={action=label,n=env.coreSelectionsMade,left=env.coreFreeRerollsRemaining,
             price=ui._coreSelectRerollCost,gold=env.coins,essence=env.jungsu,
             goldTarget=ui.coinsBalanceTarget,essenceTarget=ui.jungsuBalanceTarget,
             t=copy(take(t,"spinCountdown countdownModalPending countdownModalTriggered coreBonus")),
             transition=take(env.countupAnim,"active current target"),held=#K.exportState()}
    run.steps[#run.steps+1]=x
 end
 state("before")
 run.granted=reward(selected)
 state("reward")
 if cfg.reward=="core"then
   for j=1,E.doorPicks(cfg.depth)+(cfg.wait==0 and 1 or 0)do
     local button=cfg.action=="skip" and "skip" or nil
     ui.hitTestCoreSelectButtons=function()return button end
     ui.hitTestCoreSelectChoice=function()if not button then return 1 end end
     idle.hitTestCoreSelectButtons=ui.hitTestCoreSelectButtons;idle.hitTestCoreSelectChoice=ui.hitTestCoreSelectChoice
     open()
     press(550,420,1)
     state("done"..j)
   end
 end
 return run
end
suites.door_rewards=function()
 return withSession("nudge",function(reset,env)
    local rows={}
    for _,d in ipairs({1,2,4,5,7,10,11,50,97})do
       for _,reward in ipairs({"gold","essence","core"})do
         for _,n in ipairs(reward=="core"and{0,1,11}or{11})do
           for _,action in ipairs(reward=="core"and{"select","skip"}or{"grant"})do
              local cfg={reward=reward,wave=31+10*d,depth=d,cash=11,free=1,count=4,wait=n,action=action}
              rows[#rows+1]=decision(reset,env,cfg,drive)
           end
         end
       end
    end
    return rows
 end)
end
end

-- A synthetic three-card quest panel spans the C, B and A slots.
-- n unfinished, y complete, f failed, b purchased, o occupied, - absent.
do
local function initFate(ui,b,case)
  ui._stoneInitialized=true;ui._stoneQuestSeen={};ui._ownedStones={0,0,0}
  ui._stoneQuests={};ui._boughtStone=nil
  Q.bind(ui,b)
  local ctx=Q.context(ui,b,{initial=false,endless=true,machine="nudge"})
  for i,k in ipairs({"OriginStone","MileStone","BlessingStone"})do
    local id=({"C19","B02","A02"})[i]
    local mode=case:sub(i,i)
    if mode~="-"then
       local q=assert(Q.get(id))
       ui._stoneQuests[k]=id
       ui._stoneQuestSeen[id]=true
       Q.assign(q,ctx)
       if mode=="y"then q:setProgress(q.target)
       elseif mode=="f"then q.failed=true
       elseif mode=="b"then ui._boughtStone={index=i,key=k}
       elseif mode=="o"then ui._ownedStones[i]=1 end
    end
  end
end
local function mark(ui)
 local x={hand=copy(E.fateCards(ui)),ready=T.readyCount(ui),quests={}}
 for k,id in pairs(ui._stoneQuests)do
   x.quests[id]=take(Q.get(id),"target current completed failed")
 end
 return x
end
suites.door_fate=function()
 return withSession("nudge",function(reset,env)
   local out={}
   for depth=1,97 do
     for _,case in ipairs({"---","nnn","yyy","nyy","yny","yyn","nbn","nnb","ffn","nfn","non","nno","nnf"})do
       local s,b,ui=reset({},0,31+depth*10)
       initFate(ui,b,case)
       local row={d=depth,case=case,before=mark(ui),roles={},hosts={}}
       out[#out+1]=row
       b.endless.doorDepth=depth
       local offer=E.doorOffer(b,ui)
       local alt
       for i,c in ipairs(offer.doors)do row.roles[i]=c.reward;row.hosts[i]=c.body.."|"..c.gear;if c.reward=="fate"then alt=i end end
       if alt then
          local selected=E.chooseDoor(b,alt)
          row.selected=copy(selected)
          local prev=env.require
          env.require=function(k)if k=="src.game.endless"then return E end;return prev(k)end
          local reward=privateHandler(_G.__slotEndlessDoorReward,env,function(v)assert(v==Q);return Q end)
          row.ok=reward(selected);row.duplicate=E.chooseDoor(b,alt)~=nil
          row.after=mark(ui)
       end
     end
   end
   return out
 end)
end
-- Compare paired seeds at the same depth using fresh fields on every draw.
suites.door_seeds=function()
 return withQuests(function()
   local out={}
   for depth=1,97 do
     local w=31+depth*10
     local r={d=depth,n=128,empty={},live={},same={},moved={},shown={},absent={}}
     out[depth]=r
     local b,ui=field(w)
     Q.bind(nil,nil);Q.importState({})
     initFate(ui,b,"nnn")
     for seed=1,r.n do
        local function sample(active)
          local a,panel=field(w)
          a.endless.doorDepth=depth
          a.endless.seed=seed
          local doors=assert(E.doorOffer(a,active and ui or panel)).doors
          local roles={}
          local effect={}
          for i,x in ipairs(doors)do roles[i]=x.reward;effect[i]=x.body.."|"..x.gear end
          return table.concat(roles,"/"),table.concat(effect,"/"),roles
        end
        local base,first,a=sample(false)
        local dealt,after,v=sample(true)
        addCount(r.empty,base)
        addCount(r.live,dealt)
        addCount(r.same,first==after and "hosts" or "changed")
        for j=1,3 do addCount(r.shown,v[j]);addCount(r.moved,a[j].."/"..v[j])end
        for _,key in ipairs({"gold","core","fate","essence"})do
           if not dealt:find(key,1,true)then addCount(r.absent,key)end
        end
     end
   end
   return out
 end)
end
end
do
-- Intercept the local best query. Never consult player scores.
suites.wave_scores=function()
 local records={}
 local rules={MEDALS=copy(E.MEDALS)}
 local hook={type=type,math=math,tonumber=tonumber,ipairs=ipairs,pairs=pairs}
 local function bind(v)
   assert(v==E)
   return rules
 end
 local medal=privateHandler(E.medalOf,hook,bind)
 for _,w in ipairs({1,2,30,49,50,69,70,89,90,109,110,111,1000})do
    local req={}
    local r={wave=w,lines={},calls=req};records[#records+1]=r
    rules.best=function(input)req[#req+1]={kind=type(input),id=input};return {wave=w,pct=90}end
    r.medal=medal(1)
    for _,pct in ipairs({0,.5,1,50,90,99,100})do
       r.lines[#r.lines+1]={pct=pct,score=E.score({wave=w,pct=pct})}
    end
 end
 return records
end
end
