-- Ordinary controls for inventory, offers, upgrades and host selection.
do
local Core=Expedition.menus.coreIds
local coreSlots,itemSlots=Expedition.menus.coreSlots,Expedition.menus.itemSlots
local F=Expedition.pilot
local function ids(cards)
   local out={}
   for i,v in ipairs(cards or {})do out[i]=assert(v.id)end
   return out
end
local function same(cards,initial)
   return W.json(ids(cards))==W.json(initial)
end
local function held(expected)
   local list,current=W.inventory()
   if #list~=#expected then return false end
   for _,id in ipairs(expected)do if not current[id]then return false end end
   return true
end
function W.door()
   W.present("door")
   local b=W.b
   local m=b.awakeningModal
   if not m or not m.doors or not W.fast and m.t and m.t<W.pacing.reveal then return W.wait("door reveal")end
   local function read()
      local offer=b.endless.doorOffer
      local cards={}
      for i,d in ipairs(offer and offer.doors or {})do
         cards[i]={body=d.body,gear=d.gear,reward=d.reward,locked=not not d.locked}
      end
      return cards
   end
   local cards=read()
   if #cards~=3 then return W.wait("door cards")end
   local depth,gold,essence=b.endless.doorDepth,coins,jungsu
   assert(depth==W.closed/10-3 and m.depth==depth,"Door depth changed")
   local f=W.field()
   local inventory=W.inventory()
   local pos,complete,late=F.door(cards,W.closed,f.units,inventory)
   local reward=cards[pos].reward
   local details={cards=cards,pos=pos,held=inventory,complete=complete,late=late,depth=depth,gold=gold,essence=essence}
   return W.issue("door","awakening"..pos,details,function()
      if b.endless.doorDepth then return end
      if reward=="gold"and coins~=gold+900+300*depth then return end
      if reward=="essence"and jungsu~=essence+6+2*depth then return end
      if reward=="core"and not (ui._coreSelect and ui._coreSelect.active)then return end
      return {reward=reward,gold=coins,essence=jungsu,hand=reward=="core"}
   end,function()
      return b.awakeningModal==m and W.json(read())==W.json(cards)and depth==b.endless.doorDepth
          and held(inventory)and gold==coins and essence==jungsu
   end,nil,nil,function()
      local selected=assert(package.loaded["src.game.endless"].chooseDoor(b,pos))
      assert(selected.reward==reward,"Door reward changed")
      if b.awakeningModal==m then b.awakeningModal=nil end
      assert(__slotEndlessDoorReward(selected),"Door reward declined")
   end)
end
local function swap(r,h,active)
   local old=r.old
   W.present("replacement_"..r.phase)
   if r.phase=="open"then
      local p=W.coreButton(old)
      if not p then return W.wait("equipped core")end
      W.issue("inventory_open",p,{id=old},function()
         local now=ui._coreSelect
         if now and now.active and now.mode=="detail"then
            assert(now.offers[2].id==old,"Wrong equipped core")
            r.phase="confirm"
            return {id=old}
         end
      end,function()return held(r.before) and ui._deferredCoreSelect~=nil end)
   elseif r.phase=="resume"then
      if active and h.mode~="detail"then
         assert(same(h.offers,r.cards)and held(r.remaining),"Deferred offer changed")
         W.replace=nil
         return true
      end
      return W.issue("core_resume","corescroll",{cards=r.cards},function()
         local now=ui._coreSelect
         if now and now.active and now.mode~="detail"then
            assert(same(now.offers,r.cards)and held(r.remaining),"Deferred offer changed")
            W.replace=nil
            return {cards=r.cards}
         end
      end)
   else
      assert(active and h.mode=="detail"and h.offers[2].id==old,"Lost core detail")
      local first=r.phase=="confirm"
      assert(first~=not not h._discardConfirm,"Unexpected discard step")
      return W.issue(first and "core_confirm"or "core_discard","core_right",{id=old},function()
         if first then
            if h._discardConfirm then r.phase="discard";return {id=old,confirm=true}end
         elseif not W.equipped(old)and #W.inventory()==coreSlots-1 then
            assert(held(r.remaining),"Wrong core discarded")
            r.phase="resume"
            return {id=old,held=coreSlots-1,remaining=W.inventory()}
         end
      end,function()return h.active and held(r.before)and first~=not not h._discardConfirm end)
   end
   return true
end
function W.cores()
   local h=ui._coreSelect
   local active=h and h.active
   if W.replace then return swap(W.replace,h,active)end
   if not active then return false end
   W.present("core offer")
   assert(h.mode~="detail","Unexpected core detail")
   if not h.offers or #h.offers~=3 or h.rerollCost==nil then return W.wait("three core offers")end
   local hand=W.hand or {attempt=1,spent=0}
   W.hand=hand
   local v={cards=ids(h.offers),held=W.inventory(),order=coreSelectionsMade+1,attempt=hand.attempt,
            price=h.rerollCost,spent=hand.spent,essence=jungsu,free=coreFreeRerollsRemaining}
   if not h._btnRects then return W.wait("core controls")end
   v.canSkip=not not h._btnRects.skip
   local a=F.visibleCore(v)
   local kind=a.discard and "defer"or a.kind
   if hand.replacement then
      assert(kind=="select"and hand.replacement==a.id,"Different replacement after discard")
   end
   local p
   if h._cardPos then
      for _,k in ipairs({"left","mid","right"})do
         if not h._cardPos[k]or not h._cardPos[k].done then return W.wait("core reveal")end
      end
   end
   if kind=="select"then p="core_card"..a.pos
   else
      local key=(kind=="defer"or kind=="park")and "back"or kind
      if not (h._btnRects and h._btnRects[key])then return W.wait("core "..key)end
      p=key=="back"and "core_back"or "core_right"
      if key=="skip"then
         if W.find("core_skip")then p="core_skip"
         elseif h._btnRects.reroll then return W.wait("dedicated skip control")end
      end
   end
   return W.issue("core_"..kind,p,{input=v,choice=a},function()
      if kind=="park"then
         if not ui._deferredCoreSelect or h.active then return end
         assert(held(v.held)and #v.held==coreSlots and coreSelectionsMade==v.order-1,"Inventory changed on Back")
         W.hand=nil
      elseif kind=="defer"then
         if not ui._deferredCoreSelect then return end
         assert(held(v.held)and #v.held==coreSlots,"Inventory changed on defer")
         local remaining={}
         for _,id in ipairs(v.held)do if id~=a.discard then remaining[#remaining+1]=id end end
         hand.replacement=a.id
         W.replace={old=a.discard,cards=v.cards,phase="open",before=v.held,remaining=remaining}
      elseif kind=="reroll"then
         local nextHand=ui._coreSelect
         if jungsu~=v.essence-v.price or coreFreeRerollsRemaining~=v.free-(v.price==0 and 1 or 0)then return end
         if not nextHand or not nextHand.active or #nextHand.offers~=3 then return end
         assert(coreSelectionsMade==v.order-1 and held(v.held),"Core count changed during redraw")
         hand.attempt=hand.attempt+1;hand.spent=hand.spent+v.price
      else
         if coreSelectionsMade~=v.order then return end
         if kind=="select"and not W.equipped(a.id)then return end
         local expected=Expedition.transfer.copy(v.held)
         if kind=="select"then expected[#expected+1]=a.id end
         assert(held(expected),"Unexpected inventory after core selection")
         W.hand=nil
      end
      return {held=W.inventory(),order=coreSelectionsMade,free=coreFreeRerollsRemaining,essence=jungsu}
   end,function()
      return h.active and ui._coreSelect==h and same(h.offers,v.cards)and jungsu==v.essence
             and h._btnRects and (not not h._btnRects.skip)==v.canSkip
             and not (kind=="skip"and p=="core_right"and h._btnRects.reroll)
             and coreFreeRerollsRemaining==v.free and h.rerollCost==v.price and held(v.held)
   end)
end
local function shopCards()
   local cards={}
   for i,x in ipairs(ui._itemOffers or {})do
      local rank=W.level(x.id)
      local ok=not (ui._itemShopPurchased or {})[i]and rank<x.maxLevel and
               (rank>0 or #(ui._itemPurchased or {})<itemSlots)
      local cost=ok and __slotShopDiscountFor(x.prices[rank+1])or nil
      cards[i]={id=x.id,level=rank,available=ok,cost=cost}
   end
   return cards
end
local function refreshing()
   local anim=ui._shopRefreshAnim
   return anim and anim.phase and anim.phase~="idle"
end
local function offer(t)
   local up=package.loaded["src.ui.upgrade"]
   local unlocked=not (up and up.isContentUnlocked)or up.isContentUnlocked("item",Expedition.menus.itemIds.BurningHeart)
   return {cards=shopCards(),held=W.inventory(),step=t.shopStep or 1,essence=jungsu,
           price=ui._itemRerollCost,free=not not ui._freeRerollPending,heartUnlocked=unlocked}
end
local function decide(v)
   local f,c=W.field()
   return F.shop(v,f.units,c)
end
-- The battlefield deals three cards after each even settlement. Opening
-- the shop may repair missing or stale stock, so only skip a known current
-- page. Re-evaluate the balance, sold slots, upgrades and redraw every turn.
local function canStay(t)
   local w=W.b.wave and W.b.wave.id
   local list=ui._itemOffers
   if not w or w~=W.closed or W.wave~=w+1 or refreshing()or ui._itemOfferCycleId~=math.floor(w/2)
      or type(list)~="table"or #list~=3 or type(ui._itemRerollCost)~="number"
      or ui._itemRerollCost<0 or ui._stoneMode or W.surface()~="field"then return false end
   for i=1,3 do
      local x=list[i]
      local item=type(x)=="table"and Expedition.menus.items[x.id]
      if not item or item.max~=x.maxLevel or type(x.prices)~="table"then return false end
      local level=W.level(x.id)
      if level<item.max and type(x.prices[level+1])~="number"then return false end
   end
   local v=offer(t)
   if decide(v).kind~="leave"then return false end
   W.record("state",{shopSkipped={cycle=ui._itemOfferCycleId,offer=v}})
   return true
end
-- The sections share an absolute LÖVE deadline even after the wave ends.
function W.sectionReady()
   return love.timer.getTime()>=(ui._shopModeLockUntil or 0)
end
local function toggle(open,t)
   W.present(open and "shop entry"or "shop exit")
   if not W.sectionReady()then return W.wait("shop section cooldown")end
   local p=open and "section_shop"or "section_battlefield"
   return W.issue(open and "shop_open"or "shop_close",p,{open=open},function()
      if (not not ui._shopMode)==open and (not open or (ui._itemOffers and #ui._itemOffers>0))then
         t.shopReady=W.clock()+.12
         if not open then t.shopped=true end
         return {open=open}
      end
   end,function()return (not not ui._shopMode)~=open end)
end
function W.shop(t)
   if t.shopped then return false end
   local used,maxed=0,true
   for _,item in ipairs(ui._itemPurchased or {})do
      used=used+1
      if Expedition.menus.items[item.id].max>item.level then maxed=false end
   end
   if not ui._shopMode then
      if used==itemSlots and maxed or F.shopBudget(jungsu,W.inventory())==0 or canStay(t)then
         t.shopped=true
         return false
      end
      return toggle(true,t)
   end
   if t.shopReady and W.clock()<t.shopReady then return true end
   if refreshing()then return W.wait("shop refresh")end
   W.present("shop")
   local v=offer(t)
   if #v.cards==0 or not v.price then return W.wait("shop offers")end
   local a=decide(v)
   if a.kind=="leave"then return toggle(false,t)end
   local it=a.pos and v.cards[a.pos]
   local cost=it and it.cost or (v.free and 0 or v.price)
   local p=it and "shop_sell"..a.pos or "shop_reroll1"
   assert(cost<=jungsu and cost>=0,"Unpayable purchase")
   return W.issue("shop_"..a.kind,p,{essence=v.essence,cost=cost,id=a.id,level=it and it.level,
          pos=a.pos},function()
      if jungsu~=v.essence-cost then return end
      if it then
         if not (ui._itemShopPurchased or {})[a.pos]or W.level(a.id)~=it.level+1 then return end
      else
         if v.free and ui._freeRerollPending then return end
         if W.json(shopCards())==W.json(v.cards) and ui._itemRerollCost==v.price and not v.free then return end
      end
      t.shopStep=v.step+1;t.shopReady=W.clock()+.10
      return {essence=jungsu,id=a.id,level=it and W.level(a.id)}
   end,function()
      return ui._shopMode and not refreshing()and jungsu==v.essence and W.json(shopCards())==W.json(v.cards)
             and v.price==ui._itemRerollCost and v.free==(not not ui._freeRerollPending)and held(v.held)
   end)
end
end
