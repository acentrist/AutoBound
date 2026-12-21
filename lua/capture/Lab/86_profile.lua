-- Only selected rule queries and the initial resource assignments run.
-- External module calls use local records, then a sentinel ends initialization.
local detachedProfile,detachedStones
do
-- No player unlocks are read. The captured information is the set of node
-- names and results of getters for freshly constructed all-off/on profiles.
detachedProfile=function()
 local up=module("ui.upgrade")
 local keys={}
 local env={rawget=rawget,type=type,tonumber=tonumber,tostring=tostring,math=math,ipairs=ipairs,pairs=pairs,
    pcall=pcall,string=string,table=table,assert=assert,
    GameEditionMode="full",Tutorial={isUnderway=never,isRunning=never}}
 env._G=env
 local proxy={_unlockNodeFor=copy(up._unlockNodeFor)}
 env.package={loaded={["src.game.machines"]={assist=function()return "nudge" end},["src.ui.upgrade"]=proxy}}
 local constants={slot={},unitGrades={probabilities={}}}
 local research
 env.require=function(k)
   assert(k=="src.game.luck","Unknown research dependency")
   return {grade={setResearch=function(t)research=copy(t)end}}
 end
 local function link(v,has)
   if has then return privateHandler(v,env,link)end
   if v==up then return proxy end
   if v==C then return constants end
   if type(v)=="table"then
      assert(v.maxunit and v.startgold,"Unknown upgrade dependency")
      for k in pairs(v)do
         if type(k)=="string"and not keys[k]then keys[k]={maxed=false}end
      end
      return keys
   end
   return v
 end
 local requests="getMaxUnitBonus getFirstCoreSpinReqDelta getStartGoldBonus getStartEssenceBonus getStartingMercContractCount getItemInventoryAdd getFirstCoreUncommonGuarantee getCoreFreeRerollBonus getCoreFavoriteSlots getLastSpinDiscount getWinGoldBonus getMaxInterestBonus getItemResearchTier getSpinLuckForceWinProb getSpinLuckSuppressDelta getItemRefundRate getStoneStandSlots getPrepTimeBonusSec getBaseHPBonus isPrismOpen getPromotionTraitChoiceUnlocked isUnlockNodeOwned isContentUnlocked getComebackGoldBonus getComebackGuaranteedSpinEnabled getEarlyBaseShieldEnabled getFactionSynergyUnlocked getGateRecoveryEnabled getNudgeEnabled getBlastMissDiscountEnabled getNudgeMissDiscountEnabled getQuestRerollEnabled getShopDiscountEnabled getShopFirstRerollDiscount getShopPinCount getMercContractExtraUses getAwakeningUnlocked applyUpgradeEffects isOwned"
 for k in requests:gmatch("%S+")do
   local ok,r=pcall(privateHandler,up[k],env,link)
   if not ok then error(k.." "..tostring(r))end
   proxy[k]=r
 end
 local init=dependencyOf(_G.restartGameSession,"getStartGoldBonus")
 local gold=privateHandler(init,env,link)
 local function set(value)
   for _,v in pairs(keys)do v.maxed=value end
 end
 local function chances()
   research=nil;constants.slot={};constants.unitGrades.probabilities={}
   proxy.applyUpgradeEffects()
   return {odds=copy(constants.unitGrades.probabilities),slot=copy(constants.slot),research=research,prism=proxy.isPrismOpen()}
 end
 local function info()
   local r={startingGold=gold(),probabilities=chances()}
   for k,v in pairs(proxy)do
     if type(v)=="function"and (k:match("^get")or k=="isPrismOpen")then
        r[k]=v();assert(r[k]~=nil,k)
     end
   end
   return r
 end
 return keys,proxy,env,info,chances,set
end
local function initial(profile,env)
  local marker={}
  local function stop()error(marker)end
  local inactive={reset=nothing,clearPending=nothing,endPickups=nothing,clearDeferred=nothing,resetAllProgress=nothing}
  local hooks={
    stopSlotMachineSounds=nothing,resetAbsorbGlowAnim=nothing,ui={shopOverlay={hiddenY=123}},
    require=function(k)assert(k=="src.game.stone"or k=="src.game.cores",k);return inactive end,
    setCoreChoiceState=stop,CoreSelectFlow=inactive,shopOverlayState={},shopOverlay={hiddenY=123},
    WinPity=inactive,GradeFloor=inactive,waveTimer={},pendingBattle={},unitSpawnBannerState={},
    suddenDeathAlertState={},gameOverButtons={},jungsuAnim={}
  }
  for k,v in pairs(env)do if k~="_G"and not hooks[k]then hooks[k]=v end end
  hooks._G=hooks
  local function link(v,has)
     if v==module("ui.upgrade")then return profile end
     if v==C then return {economy=copy(C.economy)}end
     if has and (has("getStartGoldBonus")or has("getCoreFreeRerollBonus"))then return privateHandler(v,hooks,link)end
     if has then return stop end
     if v==Q then return inactive end
     if type(v)=="table"then return {reset=stop}end
     if type(v)=="number"then return 0 end
  end
  local launch=privateHandler(_G.restartGameSession,hooks,link)
  local ok,err=pcall(launch,{targetPhase="spin",skipIntro=true})
  local answer=take(hooks,"coins jungsu spinsInWave spinsLeft freeSpinCredits paidSpinsInWave spinCost spinCostStep spinCount coreSelectionsMade coreFreeRerollsRemaining")
  answer.shop=take(hooks.ui,"_coreSelectRerollCost _itemRerollCost jungsuBalance _freeRerollPending")
  answer.stopped=err==marker
  assert(answer.stopped,"Unexpected initialization boundary "..tostring(err))
  return answer
end
suites.research_profiles=function()
 local keys,proxy,env,info,chances,set=detachedProfile()
 local out={base=info(),only={},allExcept={},names=sortedKeys(keys),gates={},tiers={}}
 out.base.start=initial(proxy,env)
 local function diff(t,base)
   local d={}
   for k,v in pairs(t)do if json(v)~=json(base[k])then d[k]=v end end
   return d
 end
 set(true)
 out.full=info()
 out.full.start=initial(proxy,env)
 out.machine={}
 for _,name in ipairs({"blast","nudge"})do
    env.package.loaded["src.game.machines"].assist=function()return name end
    out.machine[name]=proxy.getNudgeEnabled()
 end
 for _,name in ipairs(out.names)do
    set(false);keys[name].maxed=true
    out.only[name]=diff(info(),out.base)
    set(true);keys[name].maxed=false
    out.allExcept[name]=diff(info(),out.full)
 end
 for _,group in ipairs({"trait","core","faction","item","machine"})do
   local x={};out.gates[group]=x
   local indices={}
   for id in pairs(proxy._unlockNodeFor[group])do indices[id]=true end
   if group=="trait"then for _,entry in ipairs(R.catalog)do indices[entry.id]=true end end
   for id in pairs(indices)do
      local r={}
      set(false);r.off=proxy.isUnlockNodeOwned(group,id);r.base=proxy.isContentUnlocked(group,id)
      set(true);r.on=proxy.isUnlockNodeOwned(group,id);r.full=proxy.isContentUnlocked(group,id)
      x[id]=r
   end
 end
 for a=0,3 do for r=0,3 do for l=0,3 do for p=0,3 do
   set(false)
   for tag,n in pairs({slotadvanced=a,slotrare=r,slotlegend=l,slotprism=p})do
     for i=1,n do keys[tag..(i==1 and ""or tostring(i))].maxed=true end
   end
   local id=a.."/"..r.."/"..l.."/"..p
   out.tiers[id]=chances()
 end end end end
 return out
end

detachedStones=function(up,env)
 local stone=setmetatable({},{__index=T})
 local trait=setmetatable({},{__index=R})
 local function bind(v,has)
   if v==T then return stone end
   if v==R then return trait end
   if has then return privateHandler(v,env,bind)end
   return v
 end
 for key in ("isPrismOpen isUnlocked isSystemUnlocked isPrismLocked lockedGrade effectiveProbs poolForGrade makePack standOffer standPrice standPriceTable"):gmatch("%S+")do
    stone[key]=privateHandler(assert(T[key],key),env,bind)
 end
 for key in ("isUnlocked isContextEligible rollForId"):gmatch("%S+")do trait[key]=privateHandler(R[key],env,bind)end
 env.require=function(k)
    if k=="src.game.combat"then return Z end
    if k=="src.ui.upgrade"then return up end
    if k=="src.data.skill"then return D end
    error(k)
 end
 env.love={math=love.math}
 env.battlefield={sandboxMode=false}
 return stone,trait
end
suites.unlock_effects=function()
 local keys,up,env,info,chances,set=detachedProfile()
 local st,trait=detachedStones(up,env)
 local data={}
 for _,mode in ipairs({"off","access","rare","prism","both","all","sandbox"})do
   set(mode=="all")
   keys.slotrare.maxed=mode=="rare" or mode=="both" or mode=="all"
   keys.slotprism.maxed=mode=="prism" or mode=="both" or mode=="all"
   keys.fatestone.maxed=mode~="off"and mode~="sandbox"
   env.battlefield.sandboxMode=mode=="sandbox"
   local row={open=st.isPrismOpen(),shop=st.isSystemUnlocked(),locked=st.lockedGrade("prism"),
              stones={},traits={},pools={}}
   data[mode]=row
   for _,d in ipairs(T.getAll())do
      row.stones[d.id]={id=d.id,locked=st.isPrismLocked(d.probs),available=st.isUnlocked(d),
                        result=st.effectiveProbs(d.probs),pack=st.makePack(d.key)}
   end
   for _,grade in ipairs({"C","B","A","S"})do
     local pool=st.poolForGrade(grade)
     local ids={}
     for i,d in ipairs(pool)do ids[#ids+1]=type(d)=="table"and d.id or d end
     row.pools[grade]=ids
   end
   for _,entry in ipairs(R.catalog)do
      local id=entry.id
      local ok=trait.isUnlocked(entry)
      row.traits[id]={unlocked=ok,roll=trait.rollForId(id,function()return .02 end)~=nil}
   end
 end
 return data
end
end
