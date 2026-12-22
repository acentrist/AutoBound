-- The scheduled deal lives in the battlefield transition display callback.
-- Supply a private panel without graphics, text, assets or input. Stop after
-- the shop state update, before either the wave message or later rendering.
do
local function view(p)
 local r={cycle=p._itemOfferCycleId,price=p._itemRerollCost,pending=p._freeRerollPending,cards={},sold={}}
 for i,v in ipairs(p._itemOffers or {})do
    r.cards[i]=v.id
    if (p._itemShopPurchased or {})[i]then r.sold[#r.sold+1]=i end
 end
 return r
end
Journey.marketState=view

local function transition(up,market,prev,id,shown,offer)
 local result={id=id,prev=prev,shown=shown,before=view(market)}
 local boundary={}
 local function stop()error(boundary)end
 local font={getHeight=function()return 16 end,getWidth=function()return 20 end}
 local canvas=setmetatable({getFont=function()return font end,getLineWidth=function()return 1 end,
             getBlendMode=function()return "alpha","alphamultiply"end},{__index=function()return nothing end})
 local ui={coreScrollMessage={enabled=true},_geoEpoch=0,stage=1,currentStage=1,coreMessage={everyWave=assert(_G.ui.coreMessage.everyWave)},
             _coreMsg={phase="idle",prevWaveActive=prev,shownWaveId=shown},_itemPurchased=market._itemPurchased or {},
             _itemOffers=market._itemOffers,_itemShopPurchased=market._itemShopPurchased,
             _itemRerollCost=market._itemRerollCost,_itemOfferCycleId=market._itemOfferCycleId,
             _freeRerollPending=market._freeRerollPending,_shopRefreshAnim={phase="idle"},
             _shopMode=false,_stoneMode=false,phase="spin",assets={},W=1280,H=720,x=0,y=0,w=1280,h=720,
             loadedAssets={},virtual={W=1280,H=720},shopOverlay={hiddenY=10}}
 local field=setmetatable({stage=1,mode="spin",baseHP=7,gameOver=false,assets={},wave={id=id,active=false},
            difficulty=3,cameraShake={t=0,dur=1},allies={},enemies={},getOwnedUnitCount=zeroCost},
            {__index=function(t,k)if k=="sandboxMode"then stop()end end})
 local blank=setmetatable({enabled=never,draw=nothing,holdsCounterIcon=never,prepare=nothing,getDamageSlice=zeroCost,
                            getPunch=zeroCost,track=nothing},{__index=function()return never end})
 local function issue(n,j,inventory,d,stage,sandbox)
    assert(not result.call,"Repeated scheduled deal")
    result.call={n=n,j=j,d=type(d),stage=stage,mode=sandbox}
    return offer(n,j,inventory,d,stage,sandbox)
 end
 local menu={getRandomWaveMessage=stop,getWaveMessage=stop}
 local deps={["src.game.item"]={offer=issue},["src.ui.screen"]={shake=blank},["src.ui.effects"]={item_ground=blank},
       ["src.game.endless"]={isActive=function()return true end},["src.ui.widgets"]={wave_banner=blank},["src.game.promotion"]=menu}
 local h={table=table,math=math,string=string,ipairs=ipairs,pairs=pairs,type=type,tostring=tostring,tonumber=tonumber,
   unpack=unpack,pcall=pcall,assert=assert,rawget=rawget,error=error,select=select,next=next,
   love={graphics=canvas,timer={getTime=zeroCost}},ui=ui,assets={},battlefield=field,SlotPopupTextAtlas=blank,CountImpact=blank,
   stage=1,currentStage=1,difficulty=3,virtual=ui.virtual,drawHudWaveText=nothing,utf8={len=string.len}}
 h._G=h
 h.require=function(k)return deps[k]or blank end
 local function bind(v,has)
    if has then return nothing end
    if v==module("ui.upgrade")then return up end
    if v==I then return deps["src.game.item"]end
    if type(v)=="table"and v.getRandomWaveMessage then return menu end
    if v==C then return {difficultyMaxWaves={30,30,30}}end
    if type(v)=="table"then return blank end
    if type(v)=="number"then return 0 end
    if type(v)=="boolean"then return false end
 end
 local source=module("ui.render").drawBattlefield
 assert(identifiers(source)("_itemOffers _coreMsg _itemOfferCycleId getShopFirstRerollDiscount"))
 local frame=privateHandler(source,h,bind)
 local ok,err=pcall(frame,ui,{},field,{ui=ui},{})
 if ok or err~=boundary then error("Shop transition boundary: "..tostring(err))end
 result.after=view(ui)
 for _,k in ipairs({"_itemOffers","_itemRerollCost","_itemShopPurchased","_freeRerollPending","_itemOfferCycleId"})do
    market[k]=ui[k]
 end
 return result
end
Journey.transition=transition

-- Exercise the shop's opening path separately from rolling the next offer.
-- A one-use mock hit result is cleared before any buy or redraw action.
local function visit(t,b,p,idle,press,offer)
 local r={id=b.wave.id,before=view(p)}
 local old=t.lastLayout
 t.lastLayout={right={x=0,y=0,w=1280,h=720}}
 p.lastLayout=t.lastLayout
 p._coreSelect={active=false};p._coreMsg={phase="idle"}
 p._shopMode=false;p._stoneMode=false
 p._shopRefreshAnim=nil;p.battlefieldSections={};p.shopkeeper={}
 p.hitTestBattlefieldSectionIcons=function()return "shop"end
 idle.hitTestBattlefieldSectionIcons=p.hitTestBattlefieldSectionIcons
 t.hitTestBattlefieldSectionIcons=p.hitTestBattlefieldSectionIcons
 p.hitTestCoreSelectButtons=never;idle.hitTestCoreSelectButtons=never
 p.hitTestCoreScroll=never;idle.hitTestCoreScroll=never
 p.hitTestItemShopSlots=never;idle.hitTestItemShopSlots=never
 idle.wasteland_camel={grab=never,isActive=never,active=false}
 t.isSystemUnlocked=function()return true end
 idle.isSystemUnlocked=t.isSystemUnlocked
 t.drag={active=false};t.tooltip={active=false}
 local lib=t.require("src.game.item")
 local actual=lib.offer
 lib.offer=function(n,k,inv,d,stage,mode)
    assert(not r.call,"Repeated opening deal")
    r.call={n=n,j=k,d=type(d),stage=stage,mode=mode}
    return (offer or actual)(n,k,inv,d,stage,mode)
 end
 press(420,380,1)
 assert(p._shopMode and p._itemOffers,"Shop failed to open")
 lib.offer=actual
 p.hitTestBattlefieldSectionIcons=never
 idle.hitTestBattlefieldSectionIcons=never
 t.hitTestBattlefieldSectionIcons=never
 t.lastLayout=old;p.lastLayout=old;p._coreSelect=nil
 r.after=view(p)
 return r
end
Journey.visit=visit
local function sampleOffer()
 return {copy(I.getById("04")),copy(I.getById("05")),copy(I.getById("06"))}
end
local function stock(p,cycle,pending)
 p._itemOffers=cycle and {copy(I.getById("01")),copy(I.getById("02")),copy(I.getById("03"))} or nil
 p._itemShopPurchased=cycle and {true,false,false}or {}
 p._itemRerollCost=7;p._freeRerollPending=pending;p._itemOfferCycleId=cycle or nil
end
suites.market_cycle=function()
 local out={}
 for _,mode in ipairs({"base","full"})do
    out[mode]=Journey.profile("nudge",mode,function(build)
       local s=build({})
       local rows={scheduled={},opened={}}
       for _,id in ipairs({0,1,2,3,4,5,6,9,10,18,19,20,24,29,30,39,40,41,42,49,50,99,100,999,1000})do
          local cycle=math.max(math.floor((id-1)/2),0)
          for _,pending in ipairs({false,true})do
             for j=1,3 do
                local p={}
                stock(p,cycle,pending)
                local step=transition(s.up,p,j~=1,id,j==3 and id or nil,sampleOffer)
                table.insert(rows.scheduled,step)
             end
             for _,c in ipairs({false,cycle-1,cycle,cycle+1,cycle+2})do
               s.b.wave.id=id
               local step=Journey.panel(s,function(t,b,p,idle,press)
                  stock(p,c,pending)
                  return visit(t,b,p,idle,press,sampleOffer)
               end,true)
               table.insert(rows.opened,step)
             end
          end
       end
       return rows
    end)
 end
 return out
end
end
