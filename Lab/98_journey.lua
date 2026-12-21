-- Continue the private startup test to the first core setup, Merc Contract
-- grant request, callback registrations and stone setup. No game session
-- is started. Replace every factory and external side effect with a stub.
local Journey={}
do
function Journey.startup(profile)
 local up=profile[2]
 local case={selected={}}
 local core={}
 local st={clearPending=nothing,initializeRun=function()case.openedStones=true end}
 local blank={getState=function()return {}end,reset=nothing,clearDeferred=nothing,resetAllProgress=nothing}
 local init={beginCampaign=nothing,noteStart=nothing,battle_speed={restore=nothing,noteStart=nothing}}
 local h={
   rawget=rawget,type=type,tonumber=tonumber,tostring=tostring,math=math,ipairs=ipairs,pairs=pairs,
   pcall=pcall,string=string,table=table,assert=assert,love={math=love.math,timer={getTime=zeroCost}},
   stage=1,currentStage=1,CurrentStage=1,difficulty=3,GameEditionMode="full",Tutorial={isUnderway=never,isRunning=never},
   clearSessionNumberEffects=nothing,stopSlotMachineSounds=nothing,resetAbsorbGlowAnim=nothing,ui={shopOverlay={hiddenY=123},assets={},pauseOverlay={}},
   CoreSelectFlow=blank,shopOverlayState={},shopOverlay={hiddenY=123},stopHolyRaySound=nothing,
   WinPity=blank,GradeFloor=blank,waveTimer={},pendingBattle={},unitSpawnBannerState={},scrollIntroAnim={},
   suddenDeathAlertState={},gameOverButtons={},jungsuAnim={},pauseOverlayState={},virtual={W=1280,H=720},loadedAssets={},
   Render2={resetDpsWindow=nothing},resetSymbolOddsAttentionBaseline=nothing,
   battlefield={stage=1,difficulty=3,mode="spin",wave={id=0}}
 }
 h._G=h
 local en={restartIsEndless=function(...)case.restart=true;return true end,
  beginRun=function(b,s)case.endless=true end}
 local mods={["src.game.stone"]=st,["src.game.cores"]=core,["src.game.endless"]=en,["src.game.run_report"]=init,["src.game.combat"]=init}
 h.require=function(k)return assert(mods[k],k)end
 local flag={active=false,spins=0,won=false}
 local function link(v,has)
   if v==module("ui.upgrade")then return up end
   if v==C then return {economy=copy(C.economy)}end
   if v==S then return {new=function()return {initGrid=nothing}end}end
   if v==B then return {new=function()return {wave={id=0},rosterUnits={},rosterSymbols={},baseHP=5+up.getBaseHPBonus()}end}end
   if v==Q then return blank end
   if has and (has("getStartGoldBonus")or has("getCoreFreeRerollBonus")or has("getStartingMercContractCount")or has("coreSelectionsMade")or has("getFirstCoreSpinReqDelta")or has("Tutorial isUnderway math floor"))then return privateHandler(v,h,link)end
   if has then return nothing end
   if type(v)=="number"then return 0 end
   if type(v)=="table"and v.spins~=nil and v.won~=nil then return flag end
   if type(v)=="table"then return blank end
 end
 h.setCoreChoiceState=privateHandler(_G.setCoreChoiceState,h,link)
 core.getById=function(id)case.requested=id;return K.getById(id)end
 core.endPickups=nothing
 core.reset=nothing
 core.select=function(def,idx)case.selected[#case.selected+1]={id=def.id,kind=type(idx),order=idx}end
 local run=privateHandler(_G.restartGameSession,h,link)
 run({targetPhase="spin",skipIntro=true,endless=true})
 case.start=take(h,"coins jungsu spinsInWave spinsLeft freeSpinCredits paidSpinsInWave spinCost spinCostStep spinCount coreSelectionsMade coreFreeRerollsRemaining")
 case.shop=take(h.ui,"_coreSelectRerollCost _itemRerollCost jungsuBalance _freeRerollPending")
 case.t=take(h.scrollIntroAnim,"spinCountdown countdownModalPending countdownModalTriggered")
 -- Only the initial field constructor above supplies the HP value.
 case.wave=take(h.battlefield,"mode stage difficulty gameOver")
 case.firstWave=copy(flag)
 case.version=h.battlefield.awakeningVersion
 return case
end
suites.run_initial=function()
 local profile={detachedProfile()}
 local out={}
 for _,mode in ipairs({"base","first","merc","both","full"})do
   profile[6](mode=="full")
   if mode=="merc"or mode=="both"then profile[1].startingmerccontract.maxed=true end
   if mode=="first"or mode=="both"then profile[1].firstcorespin.maxed=true end
   out[mode]=Journey.startup(profile)
 end
 return out
end
end

-- Scope the synthetic unlock profile, draw counters and item/trait queries
-- to this experiment. Every nested guard unwinds on a caught error.
do
function Journey.profile(machine,mode,study)
 local p={detachedProfile()}
 return withSession(machine,function(reset,env,start,price,nudge)
    p[6](mode=="full")
    p[3].package.loaded["src.game.machines"].assist=function()return machine end
    local up=p[2]
    local info=p[4]()
    local boot=Journey.startup(p)
    local baseline=copy(C.unitGrades.probabilities)
    local current=C.unitGrades.probabilities
    local sample=C.unitGrades._origProbs
    local g=L.grade
    local gs,gr=copy(g.getState()),copy(g.getResearch())
    local function clock()return env._studyClock or 0 end
    local function attach(set)
       for k,fn in pairs(up)do
          if type(fn)=="function"and k~="applyUpgradeEffects"then set(module("ui.upgrade"),k,fn)end
       end
       set(module("ui.upgrade"),"getBattleSpeedMultiplier",function()return 1 end)
       set(K,"favoriteSet",privateHandler(K.favoriteSet,env,error))
       set(love.timer,"getTime",clock)
       C.unitGrades.probabilities=copy(info.probabilities.odds)
       if sample then C.unitGrades._origProbs=copy(info.probabilities.odds)end
       g.setResearch(copy(info.probabilities.research))
    end
    local function build(opts)
       local ids={}
       for i,d in ipairs(boot.selected)do ids[i]=d.id end
       g.reset()
       local k=opts.from or 1
       local slot,b,ui=reset(ids,boot.start.coins,k,true)
       env._studyClock=0
       env.love.timer.getTime=clock
       for key,v in pairs(boot.start)do env[key]=v end
       for key,v in pairs(boot.shop)do ui[key]=v end
       ui._itemPurchasedKeys={};ui._pickupCores={}
       for i,x in ipairs(opts.boost or {})do ui._pickupCores[i]=K.getById(x).key end
       ui.jungsuBalanceTarget=env.jungsu
       ui.coreCountDisplay={max=8}
       b.area=area();b.sandboxMode=false;b.gameOver=false
       E.beginRun(b,1)
       assert(E.isActive(b))
       b.endless.seed=opts.map or 42
       b.awakeningVersion=boot.version
       local s={info=info,env=env,slot=slot,b=b,ui=ui,up=up,start=start,price=price,nudge=nudge,
                boot=boot,machine=machine,mode=mode,track={promoted=0}}
       if opts.quests then
          s.stone=stoneFixture.setup(p,env,mode=="full")
          env.__slotQuestContext=privateHandler(_G.__slotQuestContext,env,error)
       end
       s.drain,s.update,s.blink=payoutDriver(env,slot,b,ui,s.stone,up)
       local main=dependencyOf(love.update,"spawnWinningLineUnits jackpotPrismStep winSeq")
       local follow=dependencyOf(main,"startDoubleLedgerCascade resolveWitchTorchReroll")
       s.continue=privateHandler(follow,env,error)
       local render=env.Render2
       s.enter=admission(env,b,info.getMaxInterestBonus)
       env.Render2=render
       env.CoreSelectFlow=setmetatable({hasPending=env.CoreSelectFlow.hasPending},{__index=function()return never end})
       env.addHPPopup=nothing;env.pendingBattle={deferStart=false,active=false}
       env.scrollIntroAnim=copy(boot.t);ui.scrollIntroAnim=env.scrollIntroAnim
       env.scrollIntroAnim.slideState="done"
       local prev=env.require
       s.receipts=setRound(env,b,{winBonus=info.getWinGoldBonus,refund=info.getComebackGoldBonus})
       env.require=prev
       env.WinPity=L.pity
       env.noteWinPitySpinEnd=privateHandler(_G.noteWinPitySpinEnd,env,error)
       local timer=assert(rawget(_G,"waveTimer"))
       env.waveTimer={state="countdown",t=0,dur=timer.dur,fadeDur=timer.fadeDur,countdown=timer.dur,fadeT=0,appearT=0}
       b.waveTimer=env.waveTimer;ui.waveTimer=env.waveTimer
       ui.battle={readyIcon={cooldown=_G.ui.battle.readyIcon.cooldown}}
       ui.battlefieldSections=take(_G.ui.battlefieldSections or {},"postStartLockBufferSec")
       s.request=privateHandler(_G.__slotRequestManualBattleStart,env,error)
       env.Tutorial=setmetatable(env.Tutorial,{__index=function()return never end})
       env.Tutorial.onBattleStarted=nothing
       env.GameEditionMode="full"
       env._G=env
       ui._nudgeEnabled=info.getNudgeEnabled
       s.promote=promotionEngine(env,b,ui,s.track)
       local req=env.require
       local awards=req("src.game.achievements")
       local dispatch={["src.game.achievements"]=setmetatable(awards,{__index=function()return nothing end}),
                       ["src.ui.upgrade"]=up,["src.game.power"]=P,["src.data.skill"]=D,["src.data.randomoption"]=R}
       env.require=function(key)return dispatch[key]or req(key)end
       function s.tick(dt)
          env._studyClock=env._studyClock+dt
          b:update(dt)
       end
       if opts.quests then
          local previous=env.require
          local reqK=setmetatable({takePickups=function()return {}end},{__index=K})
          env.require=function(key)if key=="src.game.cores"then return reqK end;return previous(key)end
          s.stone.initializeRun(ui,b,{initial=k==1,endless=true,machine=machine})
          env.require=previous
       end
       return s
    end
    local function apply()
       local onWin=Q.onSlotWin
       local original=getfenv(onWin)
       setfenv(onWin,env)
       local ok,result=pcall(stoneFixture.context,env,function()return study(build,info,boot)end)
       setfenv(onWin,original)
       if not ok then error(result)end
       return result
    end
    local ok,result=pcall(substituted,attach,apply)
    g.importState(gs);g.setResearch(gr)
    C.unitGrades.probabilities=current;C.unitGrades._origProbs=sample
    assert(json(C.unitGrades.probabilities)==json(baseline),"Original grades changed")
    if not ok then error(result)end
    return result
 end)
end
end

-- The modal handlers run on a local panel using the same gameplay state.
-- Copy back only decisions, resources and the countdown. Synthetic layout
-- callbacks return an abstract option, with no application input.
do
local function owned()
 local ids={}
 for i,c in ipairs(K.exportState())do ids[i]=c.id end
 return ids
end
Journey.owned=owned
local function keys(t)
 local ids={}
 for i,d in ipairs(t or {})do ids[i]=d.id end
 return ids
end
function Journey.panel(s,task,shop)
 local env,b,ui,up=s.env,s.b,s.ui,s.up
 assert(b.mode=="spin"and not b.gameOver,"Panel during battle")
 local h={}
 for k,v in pairs(env)do h[k]=v end
 h.love=copy(env.love)
 local panel={scrollIntroAnim=env.scrollIntroAnim,battlefield=b,slot=env.slot}
 local reset=function()return env.slot,b,panel end
 h.ui=panel
 local spec={shop=shop,quests=s.stone~=nil,count=env.coreSelectionsMade,free=env.coreFreeRerollsRemaining,cash=env.jungsu,wave=b.wave.id+1,
       guarantee=up.getFirstCoreUncommonGuarantee(),discount=up.getShopDiscountEnabled(),
       rate=up.getItemRefundRate(),disc=up.getShopFirstRerollDiscount(),plus=up.getItemInventoryAdd()}
 return decision(reset,h,spec,function(t,b,p,idle,press)
   p._coreSelect={active=false}
   p._coreSelectRerollCost=ui._coreSelectRerollCost
   p._coreSelectOffersCache=ui._coreSelectOffersCache
   p._itemPurchased=ui._itemPurchased;p._itemPurchasedKeys=ui._itemPurchasedKeys
   if shop then
     p._itemOffers=ui._itemOffers or {};p._itemShopPurchased=ui._itemShopPurchased or {}
     p._itemOfferCycleId=ui._itemOfferCycleId
     p._itemRerollCost=ui._itemRerollCost or 1
     p._freeRerollPending=ui._freeRerollPending
   end
   p.coins=env.coins
   t.scrollIntroAnim=env.scrollIntroAnim;p.scrollIntroAnim=t.scrollIntroAnim
   local result=task(t,b,p,idle,press)
   assert(not t.CoreSelectFlow.hasPending(p),"Hand unresolved")
   ui._coreSelectRerollCost=p._coreSelectRerollCost
   ui._coreSelectOffersCache=p._coreSelectOffersCache
   ui._itemPurchased=p._itemPurchased;ui._itemPurchasedKeys=p._itemPurchasedKeys
   if shop then
     for _,k in ipairs({"_itemOffers","_itemRerollCost","_itemShopPurchased","_freeRerollPending","_itemOfferCycleId"})do ui[k]=p[k]end
   end
   env.coreSelectionsMade=t.coreSelectionsMade
   env.coreFreeRerollsRemaining=t.coreFreeRerollsRemaining
   env.jungsu=t.jungsu;ui.jungsuBalance=t.jungsu;ui.jungsuBalanceTarget=t.jungsu
   return result
 end)
end
local function window(s,opts)
 return Journey.panel(s,function(t,b,p,idle,press)
   local r={before=owned(),order=t.coreSelectionsMade+1,tries={},cost=0,free=0,wait=t.scrollIntroAnim.spinCountdown,
            initial=t.jungsu,retries=t.coreFreeRerollsRemaining,wave=b.wave.id+1}
   local function bind(v,has)
     if v==module("ui.upgrade")then return s.up end
     if has then return privateHandler(v,t,bind)end
     if type(v)=="number"then return 0 end
     if type(v)=="boolean"then return false end
     if type(v)=="table"then return {}end
   end
   local opener=dependencyOf(_G.resumeDeferredCoreSelect,"offer coreSelectionsMade")
   local begin=privateHandler(opener,t,bind)
   t.hasFirstCoreUncommonGuarantee=privateHandler(_G.hasFirstCoreUncommonGuarantee,t,bind)
   t.RuntimeDiagnostics={note=nothing}
   t.canOpenCoreSelectionCountdownModal=function()return true end
   t.spinBtnPressed=false;p._coreMsg={}
   local button,pos
   p.hitTestCoreSelectButtons=function()return button end
   p.hitTestCoreSelectChoice=function()return pos end
   idle.hitTestCoreSelectButtons=p.hitTestCoreSelectButtons
   idle.hitTestCoreSelectChoice=p.hitTestCoreSelectChoice
   local function action(key,position)
     button=key;pos=position
     press(550,420,1)
   end
   if opts.firstHand and r.order==8 then
      -- The granted W39 control explicitly supplies a named legal hand.
      -- Exercise replacement even when random offers would have been skipped.
      assert(opts.control and b.wave.id==38)
      local mod=t.require("src.game.cores")
      local original=mod.offer
      mod.offer=function(n,j)
         assert(n==3 and j==8 and not r.fixture)
         r.fixture=true
         local drawn={}
         for i,k in ipairs(opts.firstHand)do drawn[i]=copy(assert(K.getById(k)))end
         return drawn
      end
      local ok,err=pcall(begin,{force=true,fromCountdown=true})
      mod.offer=original
      assert(ok,err)
      assert(r.fixture)
   else
      begin({force=true,fromCountdown=true})
   end
   local function priority(key)
     for i,id in ipairs(opts.targets or {})do if id==key then return 100-i end end
     for i,id in ipairs(opts.other or {})do if id==key then return 30-i end end
     return 0
   end
   local old
   for _,id in ipairs(r.before)do if not old or priority(id)<priority(old)then old=id end end
   for j=1,12 do
      local h=p._coreSelect
      assert(h.active and h.fromCountdown,"Missing core hand")
      local cards=keys(h.offers)
      assert(#cards==3,"Changed core hand size")
      local top=1
      for i,key in ipairs(cards)do if priority(key)>priority(cards[top])then top=i end end
      local best=cards[top]
      local worth=priority(best)
      local price=h.rerollCost
      r.tries[j]={cards=cards,price=price}
      if j<12 and worth<90 and (price==0 or price<=math.min((opts.redraw or 0)-r.cost,t.jungsu))then
         action("reroll")
         r.cost=r.cost+price;r.free=r.free+(price==0 and 1 or 0)
      else
         if #r.before==8 and worth<=priority(old)or worth==0 then
            r.skip=true
            action("skip")
         else
            if #r.before==8 then
               r.replaced=old
               action("back")
               assert(p._deferredCoreSelect,"No deferred hand")
               p._coreSelect={active=true,mode="detail",offers={[2]=copy(K.getById(old))}}
               action("discard");action("discard")
               t.resumeDeferredCoreSelect()
               assert(json(keys(p._coreSelect.offers))==json(cards),"Deferred cards changed")
            end
            action(nil,top)
            r.grant=best
         end
         break
      end
   end
   r.after=owned()
   r.next=t.scrollIntroAnim.spinCountdown;r.remaining=t.coreFreeRerollsRemaining;r.final=t.jungsu
   assert(r.order==t.coreSelectionsMade,"Uncounted selection")
   assert(r.grant and K.isOwned(K.getById(r.grant)) or r.skip,"Missing core")
   return r
 end)
end
function Journey.resolveCores(s,opts,rows)
 local h=s.env.scrollIntroAnim
 for i=1,4 do
   if not h.countdownModalPending then return end
   assert(not s.env.__slotCanStartBattleNow(),"Admitted with a pending selection")
   rows[#rows+1]=window(s,opts)
 end
 assert(not h.countdownModalPending,"Too many core hands")
end
end

do
suites.entry_guard=function()
 local out={}
 local function each(mode)
   return Journey.profile("nudge",mode,function(build,info,boot)
      local result={}
      for _,kind in ipairs({"bodies","heavy","promote","awakening","class","imprint","coin","pending","terminal","door"})do
         local t={};result[kind]=t
         local cases=(kind=="bodies" or kind=="heavy")and 11 or 1
         for n=1,cases do
            local s=build({})
            local b,ui,env=s.b,s.ui,s.env
            for j=1,n do
               local r=kind=="awakening"and 3 or 1
               local opt={grade="prism",rankOverride=r}
               if r==3 then
                  local cls=module("data.awakening").units.W09
                  opt.subclass=cls.key;opt.subclassKey=cls.key
               end
               b:spawn("W",1,opt)
               local meta=b.rosterSpawnMeta[j]
               meta.randomOption=nil;meta.randomOptions={}
            end
            for k=1,10 do s.tick(1/60)end
            local u=b.rosterUnits[1]
            if kind=="heavy"then u.randomOptions={{id="32"}}end
            if kind=="promote"then u.needsClassSelect=true;u.classSelectTargetRank=2;u.pendingRank=2 end
            if kind=="awakening"then u.absorbLV=30 end
            if kind=="class"then b.classSelect={ru=u}end
            if kind=="imprint"then b.imprintModal={victim=u}end
            if kind=="coin"then env.coinPopups={{active=true,t=0,dur=2}}end
            if kind=="pending"then env.scrollIntroAnim.countdownModalPending=true end
            if kind=="terminal"then b.gameOver=true;b.baseHP=0 end
            if kind=="door"then b.endless.doorDepth=1 end
            local row={bodies=#b.rosterUnits,cost=b:getOwnedUnitCount(),eligible=A.eligible(u),
                available=A.available(b,u),wait=env.BattleStartGuard.awakeningWaits(b),room=info.getMaxUnitBonus+5,
                prepare=env.__slotCanPrepareBattlefieldNow(),can=env.__slotCanStartBattleNow()}
            local orig=b.beginBattle
            b.beginBattle=function(self,...)
               row.request=true
               return orig(self,...)
            end
            row.returned=s.enter(area())
            row.active=b.mode=="battle"
            row.request=row.request==true;row.actors=#b.allies
            t[n]=row
         end
      end
      return result
   end)
 end
 for _,mode in ipairs({"base","full"})do out[mode]=each(mode)end
 return out
end
end

-- Use a real frame update before testing either action. Neither the low
-- level battle method nor a standalone slot knows this threshold alone.
do
suites.overflow=function()
 local out={}
 for _,mode in ipairs({"base","full"})do
    out[mode]=Journey.profile("nudge",mode,function(build,info,boot)
       local rows={}
       for _,action in ipairs({"manual","spin","restored"})do
         for _,heavy in ipairs({false,true})do
           for n=3,10 do
              local s=build({})
              local b,ui,env=s.b,s.ui,s.env
              local r={n=n,heavy=heavy,action=action,limit=5+info.getMaxUnitBonus}
              rows[#rows+1]=r
              for j=1,n do
                 b:spawn("W",1,{grade="normal"})
                 local meta=b.rosterSpawnMeta[j]
                 meta.randomOption=nil;meta.randomOptions={}
              end
              for k=1,10 do s.tick(1/60)end
              if heavy then b.rosterUnits[1].randomOptions={{id="32"}}end
              for k=1,4 do s.update(.1)end
              r.cost=b:getOwnedUnitCount()
              r.blink=s.blink.active
              r.can=env.__slotCanStartBattleNow()
              r.cash=env.coins
              if action=="manual"then
                 s.request(true)
                 r.phase=env.waveTimer.state
                 r.armed=env.waveTimer.manualStart
                 r.deferred=env.pendingBattle.deferStart
                 r.enter=s.enter(area())
                 r.bodies=#b.allies
              else
                 if action=="restored"then
                    -- Change only the roster under the same warning state.
                    -- Here the test explicitly clears surplus bodies.
                    while b:getOwnedUnitCount()>r.limit do
                       table.remove(b.rosterUnits)
                       table.remove(b.rosterSymbols)
                       table.remove(b.rosterSpawnMeta)
                    end
                    r.beforeRefresh=s.blink.active
                    s.update(1/60)
                    r.afterRefresh=s.blink.active
                    r.newCost=b:getOwnedUnitCount()
                 end
                 r.answer=s.start(false)
                 r.after=env.coins
                 if r.answer then for _=1,35 do s.slot:update(.1)end end
              end
           end
         end
       end
       return rows
    end)
 end
 return out
end
end

-- Roster identities are local integers. The same object is followed across
-- absorption, promotion, combat and the next preparation phase.
do
local function identity(s,u)
 if not s.identities then s.identities={};s.serial=0 end
 if not s.identities[u]then
    s.serial=s.serial+1;s.identities[u]=s.serial
 end
 return s.identities[u]
end
local function describe(s,u)
 if u.isShadowMinion then
    return {id=identity(s,u),follower=true,kind=u.kind,tier=u.shadowTier,
            boss=u.isBossFollower,leaves=u.followerLeavesAtWave,
            stats=take(u.stats,"atk hp aspd distance"),base=take(u.shadowBaseStats or {},"atk hp aspd")}
 end
 local row={id=identity(s,u),symbol=u.sym,grade=u.grade,rank=u.rank,level=u.absorbLV,traits={},imprints={},
    owner=A.identity(u),awakened=A.stage(u),chosen=copy((u.awakening or {}).selected or {})}
 for i,imp in ipairs(u.imprints or {})do row.imprints[i]={id=imp.id,level=imp.level}end
 for i,card in ipairs(u.randomOptions or {})do row.traits[i]={id=card.id,value=(card.variant or {}).value}end
 return row
end
Journey.identity=identity
Journey.describe=describe
function Journey.roster(s)
 local result={}
 for i,u in ipairs(s.b.rosterUnits)do result[i]=describe(s,u)end
 return result
end
local function chooseClass(s,m,opts)
 if s.promoteChoice then return s.promoteChoice(m)end
 if m.targetRank==2 then
    local first=opts.branch or 1
    if not m.options[first].locked then return first end
 end
 local preference=opts.traits or {"22","30","21","07","19","09","06","28","15","10","16"}
 local weight={}
 for i,k in ipairs(preference)do weight[k]=#preference+1-i end
 weight["32"]=weight["32"]or -1
 local best,score=nil,-10
 for j,o in ipairs(m.options)do
   local key=(o.randomOption or {}).id
   local w=weight[key]or 0
   if not o.locked and w>score then best,score=j,w end
 end
 return assert(best,"No available class")
end
local function choices(s,opts,steps)
 local b=s.b
 for round=1,12 do
    if b.classSelect then
       local m=b.classSelect
       local u=assert(m.ru)
       local idx=chooseClass(s,m,opts)
       local card=copy(m.options[idx]);card.choiceIndex=idx
       local row={kind="promotion",before=describe(s,u),pos=idx,rank=m.targetRank,choices={},
          blocked=not s.env.__slotCanStartBattleNow()}
       for i,c in ipairs(m.options)do
          row.choices[i]={class=c.id,trait=(c.randomOption or {}).id,locked=not not c.locked}
       end
       s.promote(b,card)
       assert(m.applied,"Choice did not apply")
       b.classSelect=nil
       row.after=describe(s,u)
       steps[#steps+1]=row
       s.tick(1/60)
    else
       local wait,unit
       for _,u in ipairs(b.rosterUnits)do
          if u.needsClassSelect then wait=true;break end
          if not u.isShadowMinion and A.available(b,u)and not unit then unit=u end
       end
       if wait then s.tick(1/60)
       elseif unit then
          local hand=assert(A.offer(unit,love.math.random))
          local row={kind="awakening",before=describe(s,unit),choices=copy(hand),pos=1,
             blocked=s.env.BattleStartGuard.awakeningWaits(b)}
          if s.awakenChoice then row.pos=s.awakenChoice(unit,hand)end
          assert(A.choose(unit,hand[row.pos]),"Failed awakening")
          row.after=describe(s,unit)
          steps[#steps+1]=row
       else return end
    end
 end
 error("Unresolved choices")
end
Journey.choices=choices
local function preferred(imp,order)
 for i,k in ipairs(order or {})do if k==imp then return #order+1-i end end
 return 0
end
local function request(u,v,imprints)
 local current=u.imprints or {}
 local key=UIImp.getImprintFromUnit(v).id
 local replace,low
 for i,held in ipairs(current)do
    if held.id==key then return nil end
    local p=preferred(held.id,imprints)
    if not replace or p<low then replace,low=i,p end
 end
 if #current<C.imprint.slots[u.grade]then return nil end
 if replace and preferred(key,imprints)>low then return "replace",replace end
 return "convert"
end
-- Resolve who actually armed Bloodline Seal before attributing a paid
-- preparation to a body kept from the preceding wave.
function Journey.seal()
 for _,core in ipairs(K.exportState())do
    if core.id=="15"then
       return {used=core._bloodlineUsedWave,symbol=core._bloodlinePendingSym}
    end
 end
end
function Journey.consume(s,opts,a,v,steps)
 local b,env=s.b,s.env
 assert(a~=v and b.mode=="spin"and not b.gameOver)
 local n=#b.rosterUnits
 local row={kind="intake",phase=s.phase,before=describe(s,a),victim=describe(s,v),cash=env.coins,essence=env.jungsu}
 -- Avoid a tie in the native hit test on a crowded test battlefield.
 local pos={}
 for i,x in ipairs(b.rosterUnits)do
    pos[x]={x.x,x.y}
    if s.rect then
       local x1,x2,y1,y2=b:getRosterClamp()
       x.x=x2-(i%5)*7;x.y=y2-math.floor(i/5)*7
    else x.x=600+7*i;x.y=315 end
 end
 if s.rect then
    local x1,_,y1=b:getRosterClamp()
    a.x=x1+10;a.y=y1+10
 else a.x=130;a.y=220 end
 local op,slot=request(a,v,opts.imprints)
 row.sealBefore=Journey.seal()
 local t=resolveVictim(b,a,v,op,slot)
 row.sealAfter=Journey.seal()
 row.slot=slot;row.request=op
 row.tag=t.pending.id
 row.fromDonorLevel=t.bonusFromVictimLevel;row.fromDonorImprints=t.bonusFromVictimImprints
 row.action=t.action.kind;row.preview=t.totalAbsorbLvGain;row.bonus=t.convertBonus
 row.extra=t.bonusFromRandomOptions
 row.gold=env.coins-row.cash;row.gain=env.jungsu-row.essence
 b.absorbMode=false
 assert(#b.rosterUnits==n-1 and not b.imprintModal,"Transfer refused")
 for _,x in ipairs(b.rosterUnits)do
    assert(x~=v and pos[x])
    x.x=pos[x][1];x.y=pos[x][2]
 end
 row.after=describe(s,a)
 steps[#steps+1]=row
 s.tick(1/60)
 choices(s,opts,steps)
end
end

do
local function mercenary(s,rec,variant)
 local b,ui,env=s.b,s.ui,s.env
 local w=b.wave.id+1
 local function describe()
    local t=K.getMercContractState(w) or {available=false,remainingUses=0,missing=true}
    local r=take(t,"missing used uses remainingUses available ordinary echo cost")
    r.cash=env.coins;r.bodies=#b.rosterSymbols;r.cores=Journey.owned()
    if t.candidates then
      r.candidates={}
      for j,c in ipairs(t.candidates)do
         r.candidates[j]={sym=c.sym,id=c.id,trait=(c.randomOption or {}).id}
      end
    end
    return r
 end
 rec.pre=describe()
 local function bind(v,has)
   if has and has("battlefield wave")then return privateHandler(v,env,bind)end
   if type(v)=="table"then return {playButtonClickSound=nothing}end
   error("Unmapped Merc dependency")
 end
 local handler=privateHandler(_G.handleManualCoreInventoryRightClick,env,bind)
 local req=env.require
 env.require=function(k)
    if k=="src.ui.widgets"then return {core_inventory_hit={contains=function()return true end}}end
    return req(k)
 end
 local instance=(K.getMercContractState(w)or{}).instance
 ui._equippedCoreRects={{inst=instance}}
 rec.allowed=instance and env.isManualCoreUsable(instance,K)or false
 if rec.allowed then
   env.playButtonClickSound=nothing
   rec.open=handler(0,0,2)
 end
 rec.after=describe()
 local m=b.classSelect
 if m then
    local pos=variant
    if type(variant)=="string"then
       pos=1
       for j,o in ipairs(m.options)do if o.sym==variant then pos=j;break end end
    end
    rec.choice=pos
    local card=m.options[pos]
    assert(#m.options==3 and card.mercCandidate and m.onMercContractSelect)
    m.onMercContractSelect(card.mercCandidate)
    b.classSelect=nil
    rec.post=describe()
    for _=1,6 do s.tick(1/60)end
    rec.member=Journey.describe(s,b.rosterUnits[#b.rosterUnits])
    assert(rec.post.bodies==rec.pre.bodies+1 and rec.member.symbol==card.sym)
 end
 env.require=req
 return rec
end
Journey.hire=mercenary
suites.hire=function()
 local rows={}
 for _,mode in ipairs({"base","full"})do
    rows[mode]=Journey.profile("nudge",mode,function(build)
       local r={}
       for _,cash in ipairs({0,199,200,201,600})do
          for pos=1,3 do
             local s=build({})
             if mode=="base"then K.select(copy(K.getById("10")),s.b)end
             s.env.coins=cash
             local row={start=cash,pos=pos,attempts={}}
             r[#r+1]=row
             for _,wave in ipairs({1,1,2,2,3,3,4})do
               s.b.wave.id=wave-1
               row.attempts[#row.attempts+1]=mercenary(s,{wave=wave},pos)
             end
          end
       end
       return r
    end)
 end
 return rows
end
end

do
local function carry(build,kind)
 local s=build({})
 local env,b,slot=s.env,s.b,s.slot
 local opts={}
 local r={kind=kind,steps={}}
 local mixed=kind=="jokerFirst"or kind=="jokerOnly"
 local function run()
    for _,id in ipairs({"07","15"})do K.select(copy(K.getById(id)),b)end
    r.cores=Journey.owned()
    assert(K.setX2Armed(true,spinFixture(slot,s.ui,1,1)))
    plannedBoard(s.start,slot,mixed and "WJJJJJJJJ"or "WWWWWWWWW")
    r.line=s.drain()
    for i=1,5 do s.tick(1/60)end
    s.update(1/60)
    r.paid=env.coins
    r.units=Journey.roster(s)
    r.limit=s.info.getMaxUnitBonus+5
    r.blink=s.blink.active
    r.attempt=s.start(false)
    assert(not r.attempt)
    r.uncharged=env.coins
    r.initialSlots=b:getOwnedUnitCount()
    local a,v,joker
    for j,u in ipairs(b.rosterUnits)do
       if not a and r.line.members[j].forcedStep then a=u end
       if u.sym=="W" and not r.line.members[j].forcedStep then v=u end
       if u.sym=="Joker"then joker=u end
    end
    assert(a and v and (not mixed or joker))
    r.recipient=Journey.identity(s,a);r.donor=Journey.identity(s,v)
    local function shrink(n)
       while b:getOwnedUnitCount()>n do
          local donor
          for _,x in ipairs(b.rosterUnits)do
             if x~=a and x~=v and x~=joker and not x.held then
                if x.grade~="prism"then donor=x;break end
             end
          end
          assert(donor)
          Journey.consume(s,opts,a,donor,r.steps)
       end
       s.update(1/60)
    end
    if kind~="retain"then shrink(r.limit)end
    r.intakes=#r.units-#b.rosterUnits
    r.boundary=#r.steps
    r.before=env.coins
    if joker then r.joker=Journey.identity(s,joker)end
    r.field=Journey.roster(s)
    r.battleSlots=b:getOwnedUnitCount()
    r.battleBlink=s.blink.active
    s.request(true)
    r.ready=env.waveTimer.manualStart
    r.entered=s.enter(area())
    r.cash=env.coins
    r.team=#b.allies
    local finish=b.onWaveEnd
    b.onWaveEnd=function(evt)
      r.endEvent=take(evt,"duration waveId allyDeaths victory")
      finish(evt)
    end
    for tick=1,7000 do
       s.tick(1/60)
       if b.gameOver or b.mode~="battle"then r.ticks=tick;break end
    end
    assert(r.ticks and not b.gameOver)
    r.win=env.coins
    r.nextRoster=Journey.roster(s)
    s.update(1/60)
    r.nextBlink=s.blink.active
    if r.nextBlink then
       r.nextAttempt=s.start(false)
       assert(not r.nextAttempt)
       r.afterDenial=env.coins
    end
    if joker then Journey.consume(s,opts,a,joker,r.steps)end
    if kind~="jokerOnly"then Journey.consume(s,opts,a,v,r.steps)end
    shrink(r.limit)
    r.readySlots=b:getOwnedUnitCount()
    r.readyRoster=Journey.roster(s)
    r.balance=env.coins
    r.follow=s.start(false)
    if r.follow then
       r.price=r.balance-env.coins
       r.mods=modifierSummary(slot._coreSpinMods)
       for _=1,35 do slot:update(.1)end
       r.result=s.drain()
    end
 end
 run()
 return r
end
suites.carry=function()
 return Journey.profile("nudge","full",function(build)
    local out={}
    for _,mode in ipairs({"prepare","retain","jokerFirst","jokerOnly"})do
       out[mode]=seeded(314,carry,build,mode)
    end
    return out
 end)
end
end

do
suites.chain=function()
 return Journey.profile("nudge","full",function(build)
   local cases={}
   local function one(grade)
     local row={steps={}}
     cases[grade]=row
     local function go()
       local sym=grade=="special" and "Joker" or "W"
       local s=build({})
       local b=s.b
       local function spawn(name,g)
          b:spawn(name,1,{grade=g})
          for t=1,6 do s.tick(1/60)end
          return assert(b.rosterUnits[#b.rosterUnits])
       end
       local a=spawn(sym,grade)
       local opts={imprints={"brace"}}
       for n=1,65 do
         row.n=n
         local who=({"A","S","M","D","H","W","Joker","A","W","W","W","W","W","W"})[n]or "A"
         local g=who=="Joker"and "special"or n<15 and "normal"or grades[(n%5)+1]
         local v=spawn(who,g)
         Journey.consume(s,opts,a,v,row.steps)
         if A.stage(a)==3 then break end
       end
       row.last=Journey.describe(s,a)
       row.admit=s.enter(area())
       row.team=#b.allies
     end
     go()
     return row
   end
   for _,g in ipairs(grades)do seeded(314,one,g)end
   return cases
 end)
end
end

do
function Journey.reveal(s,rec,completed)
 local slot,env=s.slot,s.env
 for i=1,12 do
   if env.spinCount>completed then
      assert(not slot.spin.active and slot.result.checked,"Incomplete spin")
      return
   end
   if slot.result.winSeq and slot.result.winSeq.active then error("Payout before spin finalization")end
   s.update(1/60)
   if slot._luckyNail then
      local t=slot._luckyNail
      local c=t.selected or t.candidates[1]
      local r={start=t.phase}
      rec.nail=r
      if t.phase~="spinning"then
         assert(slot:selectLuckyNailCandidate(c),"Nail candidate declined")
      end
      if type(c)=="table"then r.option=take(c,"symbol lineId rerollCol")end
      for _=1,25 do slot:update(1/60)end
      r.stopped=slot:requestLuckyNailStop()
   end
   if slot._copycapPending then
      rec.copy=slot:releaseCopycapMorph()
   end
   for j=1,50 do slot:update(.1)end
   rec.respins=i
 end
 error("Incomplete repeat "..tostring(slot._copycapPending).." "..tostring(slot.spin.active))
end
end

do
-- Dispatch the pending lines with the installed action handler.
function Journey.cascade(s,rows)
 local slot=s.slot
 if not slot._doubleLedgerCascadePending then return end
 local p=slot._doubleLedgerCascadePending
 local lines=p.lineIds or p.lineId
 s.continue()
 assert(slot._doubleLedgerCascade,"Cascade did not start")
 for j=1,240 do
    slot:update(1/60)
    if not slot._doubleLedgerCascade then break end
 end
 assert(not slot._doubleLedgerCascade and not slot._doubleLedgerCascadePending,"Unfinished cascade")
 local e=s.drain()
 e.phase="ledger";e.lines=copy(lines)
 rows[#rows+1]=e
end
end

do
suites.reveal=function()
 return Journey.profile("nudge","full",function(build)
   local rows={}
   for _,core in ipairs({"06","01","02","03","09","17","24"})do
     for _,code in ipairs({"WWAAMWHDW","WAWASMWHD","WAWMWASWD","WASMDHAWM","WWWAMDHAS"})do
       local r={id=core,code=code}
       rows[#rows+1]=r
       local function go()
         local s=build({})
         local slot=s.slot
         K.select(copy(K.getById(core)),s.b)
         if core=="09"then s.env.spinsInWave=2 end
         local orig=slot.startSpin
         slot.startSpin=function(self,...)
            forceGrid(self._coreSpinMods,code)
            return orig(self,...)
         end
         assert(s.start(false))
         slot.startSpin=orig
         for _=1,35 do slot:update(.1)end
         r.before=take(s.env,"spinsInWave paidSpinsInWave coins spinCount")
         r.can=s.env.__slotCanStartBattleNow()
         r.pre=gridString(slot.grid)
         Journey.reveal(s,r,0)
         r.after=take(s.env,"spinsInWave paidSpinsInWave coins spinCount")
         r.result=s.drain()
         r.extra={}
         Journey.cascade(s,r.extra)
         for _=1,8 do s.tick(1/60)end
         s.update(1/60)
         r.admit=s.env.__slotCanStartBattleNow()
         r.final=gridString(slot.grid)
       end
       go()
     end
   end
   return rows
 end)
end
end
