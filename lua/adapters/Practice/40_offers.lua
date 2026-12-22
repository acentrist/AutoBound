-- Dispatch a single in-process game command. Only the selected hit test
-- returns a value. Do not send system input or move the user's pointer.
do
local choice=Expedition.choices
local V=Expedition.vanguard
Run.options={targets={"26","07","15","45","04","12","22","27"},
   other={"41","23","20","30","31","18","13","11","16","08"},
   items={"51","25","11","02","03","07","32","38"},redraw=12}
if V then
   Run.options={targets={"26","15","07","04","12","22","19","27"},
      other={"39","23","20","30","31","18","13","11","16","08","36"},
      items={"51","02","03","06","07","01","11","16","25","31","32","33","34","35","36","38"},
      seek=true,redraw=12}
end
local function press(actions)
   assert(phase=="spin" and not Run.b.gameOver and Run.b.mode=="spin")
   local bindings={{_G,"toVirtual",function()return 550,420 end}}
   local hits=0
   for _,key in ipairs({"hitTestCoreSelectButtons","hitTestCoreSelectChoice","hitTestCoreScroll",
                        "hitTestBattlefieldSectionIcons","hitTestItemShopSlots"})do
      local send=actions[key]
      local handler=never
      if send then
         handler=function()
            hits=hits+1
            return send()
         end
      end
      local function target(obj)
         if type(obj)=="table"and type(rawget(obj,key))=="function"then
            bindings[#bindings+1]={obj,key,handler}
         end
      end
      target(_G);target(ui)
      for name,obj in pairs(package.loaded)do
         if type(name)=="string"and name:match("^src%.ui%.") and obj~=ui then target(obj)end
      end
      if rawget(ui,key)==nil then bindings[#bindings+1]={ui,key,handler}end
   end
   Run.bound(bindings,function()love.mousepressed(550,420,1,false,1)end)
   return hits
end
function Run.hire()
   if Run.wave>3 then return false end
   local s=K.getMercContractState(Run.wave)
   if not s or not s.available or not s.instance or coins<s.cost or not isManualCoreUsable(s.instance,K)then return false end
   local pre={gold=coins,cost=s.cost,remaining=s.remainingUses}
   local hit=module("ui.widgets").core_inventory_hit
   Run.issue("hire_open",pre,function()
      assert(rawequal(K.getMercContractState(Run.wave).instance,s.instance))
      return Run.bound({{ui,"_equippedCoreRects",{{inst=s.instance}}},{hit,"contains",function()return true end}},
         function()return handleManualCoreInventoryRightClick(0,0,2)end)
   end,function(open)
      local h=Run.b.classSelect
      if h and h.onMercContractSelect and not h.stonePick then
         assert(open and coins==pre.gold-pre.cost,"Unexpected contract price")
         return "accepted",{gold=coins,offers=#h.options}
      end
   end)
   return true
end
local function corePress(button,pos)
   return press({hitTestCoreSelectButtons=button and function()return button end,
                 hitTestCoreSelectChoice=pos and function()return pos end})
end
local function keys(cards)
   local ids={}
   for j,x in ipairs(cards or {})do ids[j]=assert(x.id)end
   return ids
end
local function held()
   return keys(K.exportState())
end
local function discard(replace)
   local old=replace.old
   if not ui._deferredCoreSelect then error("Deferred hand lost") end
   if replace.discarded then
      if not canResumeDeferredCoreSelect() then return true end
      Run.issue("core_resume",{cards=replace.cards},function()
         resumeDeferredCoreSelect()
      end,function()
         local h=ui._coreSelect
         if h and h.active and h.mode~="detail"then
            assert(json(keys(h.offers))==json(replace.cards),"Deferred cards changed")
            Run.replace=nil
            return "accepted",{cards=keys(h.offers)}
         end
      end)
   elseif not replace.confirmed then
      assert(Run.owned(old) and #held()==8)
      local found
      for _,x in ipairs(K.exportState())do if x.id==old then found=true;break end end
      assert(found,"Missing equipped core")
      Run.issue("core_confirm",{discard=old,held=held()},function()
         -- This is the same detail panel used when clicking an equipped core.
         -- The pending offer remains in the game's own deferred hand.
         ui._coreSelect={active=true,mode="detail",offers={[2]=copy(assert(K.getById(old)))}}
         corePress("discard")
      end,function()
         local m=ui._coreSelect
         if m and m.mode=="detail"and m._discardConfirm and m.offers[2].id==old then
            assert(Run.owned(old))
            replace.confirmed=true
            return "accepted",{discard=old}
         end
      end)
   else
      local h=assert(ui._coreSelect)
      assert(h.active and h.mode=="detail" and h._discardConfirm and h.offers[2].id==old)
      Run.issue("core_discard",{discard=old,held=held()},function()
         corePress("discard")
      end,function()
         if not Run.owned(old)and #held()==7 then
            replace.discarded=true
            return "accepted",{held=held()}
         end
      end)
   end
   return true
end
function Run.cores()
   if Run.replace then return discard(Run.replace)end
   local h=ui._coreSelect
   if not(h and h.active)then
      return not not(scrollIntroAnim and scrollIntroAnim.countdownModalPending)
   end
   assert(h.mode~="detail","Unexpected inventory panel")
   if not h.offers or #h.offers~=3 or h.rerollCost==nil then return true end
   local hand=Run.hand or {attempt=1,spent=0}
   Run.hand=hand
   local v={cards=keys(h.offers),held=held(),order=coreSelectionsMade+1,attempt=hand.attempt,
      price=h.rerollCost,spent=hand.spent,essence=jungsu,free=coreFreeRerollsRemaining}
   local act=choice.core(Run.options,v)
   local kind=act.discard and "defer"or act.kind
   Run.issue("core_"..kind,{input=v,action=act},function()
      return Run.unchanged(v.cards,function()return keys(ui._coreSelect.offers)end,function()
         if kind=="defer" then corePress("back")
         elseif kind=="select"then corePress(nil,act.pos)
         else corePress(kind)end
      end)
   end,function(sent)
      if not sent then return "stale"end
      local after={held=held(),order=coreSelectionsMade,essence=jungsu,free=coreFreeRerollsRemaining}
      if kind=="defer"then
         if not ui._deferredCoreSelect then return end
         assert(Run.owned(act.discard) and #after.held==8)
         Run.replace={old=act.discard,cards=v.cards}
      elseif kind=="reroll"then
         local nextHand=ui._coreSelect
         if not(nextHand and nextHand.active and #nextHand.offers==3)then return end
         if jungsu~=v.essence-v.price or (v.price==0 and coreFreeRerollsRemaining~=v.free-1)then return end
         assert(coreSelectionsMade==v.order-1,"Reroll advanced the choice")
         after.cards=keys(nextHand.offers)
         hand.attempt=hand.attempt+1;hand.spent=hand.spent+v.price
      else
         if coreSelectionsMade~=v.order then return end
         if kind=="select"then assert(Run.owned(act.id),"Wrong core grant")end
         Run.hand=nil
      end
      return "accepted",after
   end)
   return true
end
function Run.door()
   local b=Run.b
   if not b.endless.doorDepth then return false end
   local modal=b.awakeningModal
   if modal then
      assert(modal.doors and modal.depth==b.endless.doorDepth,"Conflicting door modal")
   end
   -- modal.doors is the UI's type flag. The offer holds the actual cards.
   local menu=E.doorOffer(b,ui)
   if not menu or not menu.doors then return true end
   local offers={}
   for i,d in ipairs(menu.doors)do offers[i]=take(d,"body gear reward")end
   local field=Run.policy=="endurance" and Run.formation()or nil
   local pos=choice.door(offers,Run.closed,field and field.units)
   Run.issue("door",{cards=offers,pos=pos,depth=b.endless.doorDepth,field=field},function()
      local selected=assert(E.chooseDoor(b,pos))
      assert(selected.reward==offers[pos].reward)
      if modal and rawequal(b.awakeningModal,modal)then b.awakeningModal=nil end
      assert(__slotEndlessDoorReward(selected),"Door award refused")
      return selected.reward
   end,function(reward)
      if not b.endless.doorDepth then return "accepted",{reward=reward,gold=coins,essence=jungsu}end
   end)
   return true
end
local function level(id)
   for _,x in ipairs(ui._itemPurchased or {})do if x.id==id then return x.level end end
   return 0
end
local function offers()
   local cards={}
   for j,x in ipairs(ui._itemOffers or {})do
      local l=level(x.id)
      local available=not(ui._itemShopPurchased or {})[j] and l<x.maxLevel and
                      (l>0 or #(ui._itemPurchased or {})<getItemInventoryCapacity())
      cards[j]={id=x.id,level=l,available=available,cost=available and __slotShopDiscountFor(x.prices[l+1])or nil}
   end
   return cards
end
local function toggle(open)
   Run.issue(open and "shop_open"or"shop_close",{open=open},function()
      if not open then
         -- This flag chooses the displayed section. Escape would open the
         -- pause menu. Prices, offers and payments stay with the shop.
         assert(ui._shopMode and not ui._stoneMode)
         ui._shopMode=false
         return 0
      end
      return press({hitTestBattlefieldSectionIcons=function()return "shop"end})
   end,function(hits)
      if (not not ui._shopMode)==open and (not open or ui._itemOffers and #ui._itemOffers>0)then
         Run.turn.shopReady=Run.step+42
         Run.turn.shopFrame=Run.frame
         return "accepted",{open=open,hits=hits}
      end
      return nil,{hits=hits,open=not not ui._shopMode}
   end)
end
function Run.shop(t)
   if t.shopped or (not ui._shopMode and jungsu<2)then return false end
   if not ui._shopMode then toggle(true);return true end
   if t.shopReady and (Run.step<t.shopReady or Run.frame<=t.shopFrame)then return true end
   if ui._shopRefreshAnim and ui._shopRefreshAnim.phase and ui._shopRefreshAnim.phase~="idle"then return true end
   if not ui._itemOffers or #ui._itemOffers==0 then return true end
   local v={cards=offers(),step=t.shopStep or 1,essence=jungsu,price=ui._itemRerollCost,
            free=not not ui._freeRerollPending,hammer=Run.owned("26"),order=coreSelectionsMade+1}
   local field,c=Run.formation()
   local act=V and V.shop(Run.options,v,field.units,c) or choice.shop(Run.options,v)
   if act.kind=="leave"or v.step>10 then
      t.shopped=true
      toggle(false)
      return true
   end
   local item=act.pos and v.cards[act.pos]
   local cost=item and item.cost or (v.free and 0 or v.price)
   assert(cost>=0 and cost<=jungsu,"Invalid shop price")
   Run.issue("shop_"..act.kind,{input=v,action=act,cost=cost,field=field},function()
      return Run.unchanged(v.cards,offers,function()
         press({hitTestItemShopSlots=function()
            if item then return {kind="sell",index=act.pos}end
            return {kind="reroll",index=1},"reroll"
         end})
      end)
   end,function(sent)
      if not sent then return "stale"end
      if jungsu~=v.essence-cost then return end
      local result={essence=jungsu}
      if item then
         if not ui._itemShopPurchased[act.pos] or level(item.id)~=item.level+1 then return end
         result.level=level(item.id);result.id=item.id
      else
         if v.free and ui._freeRerollPending then return end
         if ui._shopRefreshAnim and ui._shopRefreshAnim.phase and ui._shopRefreshAnim.phase~="idle"then return end
         result.cards=offers()
      end
      t.shopStep=v.step+1
      return "accepted",result
   end,600)
   return true
end
end
