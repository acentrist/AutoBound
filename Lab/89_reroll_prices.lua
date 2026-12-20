-- Use a local handler with a fixed abstract action. All application/UI hooks are substitutes.
do
local function sampleReroll(reset,env,cfg)
 local _,b,ui=reset({},500,cfg.wave)
 local up=module("ui.upgrade")
 local idle=setmetatable({active=false,enabled=false,mode="idle",phase="idle",state="done",t=0},
                           {__index=function(t,k)return never end})
 idle.collection=idle;idle.upgrade=idle;idle.menu=idle;idle.settings=idle;idle.main=idle
 idle.isOpen=never;idle.open=never
 local function bind(v,has)
    if has then
      if has("getStartingMercContractCount")or has("battlefield wave")and debug.getinfo(v,"u").nups==0 then
         return privateHandler(v,env,bind)
      end
      return never
    end
    if v==up then return setmetatable({getStartingMercContractCount=zeroCost,getShopFirstRerollDiscount=function()return cfg.disc or 0 end},
               {__index=function()return never end})end
    if type(v)=="table"then return idle end
    if type(v)=="number"then return 0 end
    if type(v)=="boolean"then return false end
 end
 local virtual=privateHandler(love.mousepressed,env,bind)
 local run={requests={},steps={},seen={},config=cfg}
 local co=setmetatable({},{__index=K})
 co.offer=function(n,j,a,options)
    run.requests[#run.requests+1]={n=n,j=j,rare=copy(a),allow=copy(options)}
    return K.offer(n,j,a,options)
 end
 local it=setmetatable({},{__index=I})
 it.offer=function(n,j,inventory,d,e,f)
    run.requests[#run.requests+1]={n=n,j=j,inv=type(inventory),d=type(d),stage=e,mode=f}
    return I.offer(n,j,inventory,d,e,f)
 end
 local modules={
   ["src.ui.screen"]=idle,["src.ui.effects"]=idle,["src.game.quest"]=idle,["src.ui.tutorial"]=idle,
   ["src.game.item"]=it,["src.game.cores"]=co,["src.game.machines"]=M,["src.game.stone"]=T,
   ["src.ui.flow"]=setmetatable({merc_later=idle,copycap=idle},{__index=function()return idle end}),
   ["src.ui.widgets"]=setmetatable({},{__index=function()return idle end})
 }
 env.require=function(k)return modules[k]or idle end
 for _,name in ipairs({"StartupSplash","Controller","Tutorial","CoreSelectFlow","RuntimeDiagnostics","EditionNotice","Render2"})do env[name]=idle end
 env.toVirtual=function(x,y)return x,y end
 env.upgradeTransition={active=false,state="done"};env.phase="spin";env.menuPlayTransition={active=false}
 env.scrollIntroAnim={slideState="done",spinCountdown=1}
 env._G=env
 env.coreSelectionsMade=cfg.count or 0;env.coreFreeRerollsRemaining=cfg.free or 0
 env.hasFirstCoreUncommonGuarantee=function()return cfg.guarantee or 0 end
 env.love.mouse={getPosition=zeroCost,isDown=never}
 env.love.system={getOS=function()return "Windows"end}
 env.love.keyboard={isDown=never}
 env.lastLayout={};env.frameCount=0;env.jungsu=cfg.cash or 20
 env.canOpenCoreSelectionCountdownModal=never
 env.virtual={W=1280,H=720,w=1280,h=720};env.W=1280;env.H=720
 env.uiLocked=false;env.displayModeTransition={active=false};env.menuSettingsOverlayState={active=false}
 env.jackpotBannerState={active=false};env.countupAnim={active=false};env.itemInfoOverlayState={};env.infoOverlayState={}
 env.slotBgAnim={state="done"};env.coreBgAnim={state="done"};env.shopOverlayState={active=false}
 env.slotBlink={};env.WindowActivityState={};env.battleIntroAnim={active=false}
 env.loadedAssets={};env.addJungsuPopup=nothing;env.stage=1;b.sandboxMode=false;b.gameOver=false;b.mode="spin"
 ui.phase="spin";ui.lastLayout={};ui.loadedAssets={}
 ui.menuSettings={};ui.pauseOverlayState={active=false};ui.monsterHeadAnim={}
 ui._shopMode=cfg.shop or false;ui._itemRerollCost=cfg.price or 1;ui._freeRerollPending=cfg.pending or false
 ui._coreSelect={active=not cfg.shop,rerollCost=cfg.free>0 and 0 or 1,_paidRerollCost=1,
                 _usesUpgradeFreeReroll=cfg.free>0,offers={K.getById("15"),K.getById("04"),K.getById("07")}}
 ui._coreSelectRerollCost=1
 ui.hitTestCoreSelectButtons=function()run.seen.core=true;return "reroll"end
 ui.hitTestItemShopSlots=function()run.seen.shop=true;return {kind="reroll",type="reroll",action="reroll",index=1},"reroll"end
 idle.hitTestCoreSelectButtons=ui.hitTestCoreSelectButtons;idle.hitTestItemShopSlots=ui.hitTestItemShopSlots
 ui.tooltip={};ui.coins=500;ui.jungsuBalance=env.jungsu;ui._itemPurchased={};ui._itemOffers={};ui._itemShopPurchased={}
 local function fallback(t,k)
    if type(k)=="string"and (k:find("^hitTest")or k:find("^handle")or k:find("^is[A-Z]")or k:find("^can[A-Z]"))then return never end
 end
 setmetatable(env,{__index=fallback});setmetatable(ui,{__index=fallback})
 for j=1,8 do
   run.seen={}
   virtual(550,420,1)
   assert(cfg.shop and run.seen.shop or not cfg.shop and run.seen.core,"Missing offer action")
   run.steps[j]={balance=env.jungsu,rerolls=env.coreFreeRerollsRemaining,cost=ui._coreSelectRerollCost,
                 item=ui._itemRerollCost,pending=ui._freeRerollPending,r=take(ui._coreSelect,"rerollCost _paidRerollCost _usesUpgradeFreeReroll")}
 end
 setmetatable(env,nil);setmetatable(ui,nil)
 return run
end
suites.reroll_prices=function()
 return withSession("nudge",function(reset,env)
    local cases={}
    for _,shop in ipairs({false,true})do
      for _,cash in ipairs({0,1,2,3,5,20,100})do
        for i=0,2 do
          local cfg={free=shop and 0 or i,guarantee=2,shop=shop,cash=cash,count=i,wave=i==1 and 2 or 41,
                    disc=shop and i==1 and 1 or 0,pending=shop and i==2}
          cases[#cases+1]=sampleReroll(reset,env,cfg)
        end
      end
    end
    return cases
 end)
end
end

-- Isolate core unlocks and favorite choices for every deal. The eligibility
-- suite substitutes its own gates and discovery answers inside this scope.
do
local function emptyFavorites(task)
  local up=module("ui.upgrade")
  local gate=up.isContentUnlocked
  local original=getfenv(K.favoriteSet)
  local env={ui={_pickupCores={}},ipairs=ipairs,rawget=rawget}
  env._G=env
  return function()
    up.isContentUnlocked=function(kind,id)
      if kind=="core"then return true end
      return gate(kind,id)
    end
    setfenv(K.favoriteSet,env)
    local ok,result=pcall(task)
    setfenv(K.favoriteSet,original)
    up.isContentUnlocked=gate
    if not ok then error(result)end
    return result
  end
end
for _,id in ipairs({"core_bands","core_later","core_guarantees","core_counts","core_eligibility",
                    "core_draws","core_windows","reroll_prices"})do
  suites[id]=emptyFavorites(assert(suites[id]))
end
end
