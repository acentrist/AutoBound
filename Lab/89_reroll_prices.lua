-- Use a local handler with a fixed abstract action. All application/UI hooks are substitutes.
local decision
do
decision=function(reset,env,cfg,driver)
 local _,b,ui=reset(cfg.ids or {},500,cfg.wave)
 local up=module("ui.upgrade")
 local idle=setmetatable({active=false,enabled=false,mode="idle",phase="idle",state="done",t=0},
                           {__index=function(t,k)return never end})
 idle.collection=idle;idle.upgrade=idle;idle.menu=idle;idle.settings=idle;idle.main=idle
 idle.isOpen=never;idle.open=never
 local function bind(v,has)
    if has then
      if has("prices level") or has("coreSelectionsMade") or has("Tutorial isUnderway math floor")
        or has("getShopFirstRerollDiscount")
        or (has("math max floor tonumber") and debug.getinfo(v,"u").nups==1 and
           type(select(2,debug.getupvalue(v,1)))=="function" and
           identifiers(select(2,debug.getupvalue(v,1)))("getShopFirstRerollDiscount"))
        or has("clearDeferred coreBonus") or has("getStartingMercContractCount")
        or has("battlefield wave")and debug.getinfo(v,"u").nups==0 then
         return privateHandler(v,env,bind)
      end
      return never
    end
    if v==Q and cfg.quests then return Q end
    if v==up then return setmetatable({getItemInventoryAdd=function()return cfg.plus or 0 end,
              getShopDiscountEnabled=function()return cfg.discount or false end,
              getItemRefundRate=function()return cfg.rate or .5 end,
              getFirstCoreSpinReqDelta=zeroCost,getStartingMercContractCount=zeroCost,getShopFirstRerollDiscount=function()return cfg.disc or 0 end},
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
   ["src.ui.screen"]=idle,["src.ui.effects"]=idle,["src.game.quest"]=cfg.quests and Q or idle,["src.ui.tutorial"]=idle,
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
 env.CoreSelectFlow=module("ui.flow").core_select
 for _,key in ipairs({"skipPendingCoreSelection","canResumeDeferredCoreSelect","resumeDeferredCoreSelect",
                      "getItemRefundRate","getItemInventoryCapacity","__slotShopDiscountFor"})do
   env[key]=privateHandler(_G[key],env,bind)
 end
 env.scrollIntroAnim={spinCountdown=0,slideState="done",countdownModalPending=true,countdownModalTriggered=true}
 env.countupAnim.target=0;env.countupAnim.current=0;env.countupAnim.active=false
 ui.coreCountDisplay={max=8}
 ui._coreSelect.fromCountdown=true
 run.gains={}
 env.addJungsuPopup=function(n)table.insert(run.gains,n)end
 local ok,ans=pcall(driver,env,b,ui,idle,virtual,run,cfg)
 setmetatable(env,nil);setmetatable(ui,nil)
 if not ok then error(ans)end
 return ans
end

local function deletePanel(env,ui)
 -- One square test panel with known dimensions on the detached layout.
 local pic={getWidth=function()return 100 end,getHeight=function()return 100 end,
            getDimensions=function()return 100,100 end,getPixel=function()return 1,1,1,1 end}
 ui.backgroundItemPanelImage=pic;ui.backgroundItemPanelData=pic
 env.backgroundItemPanelImage=pic;env.backgroundItemPanelData=pic
 ui.itemInventory={panel={anchor={x=530,y=400},x=530,y=400,w=100,h=100,scale=1,gapX=1},anchor={x=530,y=400},gapX=1}
 env.itemInventory=ui.itemInventory
 ui._deleteMode=true;ui.scale=1
end
local function trade(env,b,ui,idle,press,run,cfg)
 ui._coreSelect=nil
 b._shopDiscountUsed=cfg.used or false
 local id=cfg.item
 local item=assert(I.getById(id))
 local op=cfg.action
 ui.hitTestItemShopSlots=function()return {kind="sell",index=1}end
 idle.hitTestItemShopSlots=ui.hitTestItemShopSlots
 ui._itemPurchasedKeys={}
 local function add(k,level)
   local i=#ui._itemPurchased+1
   local q=copy(I.getById(k));q.level=level
   ui._itemPurchased[i]=q
   ui._itemPurchasedKeys[i]=q.key
 end
 if cfg.level and cfg.level>0 then add(id,cfg.level)end
 for _,k in ipairs(stageItems())do
   if #ui._itemPurchased>=(cfg.slots or 0)then break end
   if k~=id then add(k,1)end
 end
 local function state()
    local v={stock=#ui._itemPurchased,cash=env.jungsu,used=b._shopDiscountUsed,
             level=0,picked=ui._itemShopPurchased[1]or false}
    for _,q in ipairs(ui._itemPurchased)do if q.id==id then v.level=q.level end end
    return v
 end
 run.cap=env.getItemInventoryCapacity()
 run.before=state()
 local function action(kind,fresh)
   if fresh then
      ui._itemOffers={copy(item)}
      ui._itemShopPurchased={}
   end
   if kind=="delete" then deletePanel(env,ui)end
   press(550,420,1)
   run.steps[#run.steps+1]=state()
 end
 if op=="cycle"then
   for i=1,item.maxLevel do
     action("buy",true)
     action("duplicate",false)
   end
   action("cap",true)
   action("delete",false)
 elseif op=="delete"then action("delete",true)
 else action("buy",true)end
 return {config=cfg,cap=run.cap,before=run.before,steps=run.steps,gains=run.gains}
end
suites.shop_actions=function()
 return withSession("nudge",function(reset,env)
   local results={}
   local function test(k,op,case)
     case.item=k;case.free=0;case.shop=true;case.action=op;case.wave=41
     results[#results+1]=decision(reset,env,case,trade)
   end
   local tiers={["01"]=true,["11"]=true,["23"]=true,["31"]=true,["44"]=true}
   for _,k in ipairs(stageItems())do
     local def=assert(I.getById(k))
     for _,rate in ipairs({.5,.8})do
       for _,disc in ipairs({false,true})do
          test(k,"cycle",{cash=100,discount=disc,rate=rate})
       end
       for level=1,def.maxLevel do
          test(k,"delete",{cash=10,rate=rate,level=level})
       end
     end
     for level=0,def.maxLevel-1 do
       for _,discount in ipairs({"none","fresh","spent"})do
         local price=def.prices[level+1]-(discount=="fresh"and 1 or 0)
         for _,cash in ipairs({price-1,price})do
           test(k,"buy",{cash=cash,discount=discount~="none",used=discount=="spent",level=level})
         end
       end
     end
     if tiers[k]then
       for _,disc in ipairs({false,true})do
         for _,plus in ipairs({0,1,2})do
           for _,n in ipairs({5+plus,6+plus})do
             for level=0,def.maxLevel do
               test(k,"buy",{cash=100,discount=disc,slots=n,plus=plus,level=level})
             end
           end
         end
       end
     end
   end
   return results
 end)
end

-- The hand and selected inventory detail card are explicit test inputs.
local function choice(env,b,ui,idle,press,run,cfg)
 local flow=env.CoreSelectFlow
 local btn,slot=nil,nil
 ui.hitTestCoreSelectButtons=function()return btn end
 ui.hitTestCoreSelectChoice=function()return slot end
 idle.hitTestCoreSelectButtons=ui.hitTestCoreSelectButtons
 idle.hitTestCoreSelectChoice=ui.hitTestCoreSelectChoice
 local function detail()
    ui._coreSelect={active=true,mode="detail",offers={[2]=copy(K.getById(cfg.old))}}
 end
 ui._coreSelect.offers={copy(K.getById(cfg.new))}
 for _,id in ipairs({"04","07","11","13","18"})do
    if id~=cfg.new and not K.isOwned(K.getById(id)) and #ui._coreSelect.offers<3 then
       table.insert(ui._coreSelect.offers,copy(K.getById(id)))
    end
 end
 local function record(action)
   local c=ui._coreSelect
   local s={action=action,count=env.coreSelectionsMade,owned={},balance=env.jungsu,
            wait=env.scrollIntroAnim.spinCountdown,pending=flow.hasPending(ui),
            deferred=ui._deferredCoreSelect~=nil,resume=env.canResumeDeferredCoreSelect(),
            active=(c and c.active or false),kind=(c and c.mode or "default"),
            denied=c and c._denyShake and c._denyShake.which or nil,
            confirm=c and c._discardConfirm or false}
   if c then
     s.type=flow.getButtonMode(ui,K,c.mode)
     s.offers={}
     for i,x in pairs(c.offers or {})do s.offers[tostring(i)]=x.id end
   end
   for i,x in ipairs(K.exportState())do s.owned[i]=x.id end
   run.steps[#run.steps+1]=s
 end
 local function use(button,position)
    btn=button;slot=position
    press(550,420,1)
    record(button or tostring(position))
 end
 if cfg.action=="discard"then
    detail();record("detail")
    use("discard");use("discard")
 else
    record("open")
    if cfg.action=="replace" then
       use(nil,1)
       use("back")
       assert(ui._deferredCoreSelect,"No deferred hand")
       detail();record("detail")
       use("discard");use("discard")
       env.resumeDeferredCoreSelect()
       record("resume")
       use(nil,1)
    elseif cfg.action=="resume" then
       use("back")
       assert(ui._deferredCoreSelect,"No deferred hand")
       env.resumeDeferredCoreSelect()
       record("resume")
       use(nil,1)
    elseif cfg.action=="skip" then use("skip")
    else use(nil,1) end
 end
 return {config=cfg,steps=run.steps,gains=run.gains}
end
local function redraw(env,b,ui,idle,virtual,run,cfg)
 for j=1,8 do
   run.seen={}
   virtual(550,420,1)
   assert(cfg.shop and run.seen.shop or not cfg.shop and run.seen.core,"Missing offer action")
   run.steps[j]={balance=env.jungsu,rerolls=env.coreFreeRerollsRemaining,cost=ui._coreSelectRerollCost,
                 item=ui._itemRerollCost,pending=ui._freeRerollPending,r=take(ui._coreSelect,"rerollCost _paidRerollCost _usesUpgradeFreeReroll")}
 end
 return run
end
suites.core_actions=function()
 local rows={}
 for _,machine in ipairs({"nudge","blast"})do
   withSession(machine,function(reset,env)
     local function test(op,ids,k,old,n)
       local case={machine=machine,action=op,ids=ids,new=k,old=old,wave=41,cash=3,count=n or #ids,free=0}
       rows[#rows+1]=decision(reset,env,case,choice)
     end
     for _,k in ipairs(K.getIds())do
       local def=assert(K.getById(k))
       if not def.machine or def.machine==machine then
         test("discard",{k},"15",k)
         local full={k}
         for _,id in ipairs({"01","02","03","05","06","08","09","12"})do
           if id~=k and #full<8 then full[#full+1]=id end
         end
         test("replace",full,k=="15" and "16" or "15",k)
       end
     end
     local ids={}
     for i=0,14 do
        test("skip",copy(ids),"15",nil,i)
        test("resume",copy(ids),"15",nil,i)
        test("select",copy(ids),"15",nil,i)
        if i>0 then test("duplicate",copy(ids),ids[#ids],nil,i)end
        if #ids<8 then ids[#ids+1]=({"01","02","03","05","06","08","09","12"})[i+1] end
     end
   end)
 end
 return rows
end

suites.reroll_prices=function()
 return withSession("nudge",function(reset,env)
    local cases={}
    for _,shop in ipairs({false,true})do
      for _,cash in ipairs({0,1,2,3,5,20,100})do
        for i=0,2 do
          local cfg={free=shop and 0 or i,guarantee=2,shop=shop,cash=cash,count=i,wave=i==1 and 2 or 41,
                    disc=shop and i==1 and 1 or 0,pending=shop and i==2}
          cases[#cases+1]=decision(reset,env,cfg,redraw)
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
                    "core_draws","core_windows","reroll_prices","core_actions","shop_actions"})do
  suites[id]=emptyFavorites(assert(suites[id]))
end
end
