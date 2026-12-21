-- Ordinary controls for inventory, offers, upgrades and host selection.
do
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
local function button(label,where,name,details,after,guard)
   if not where then return W.wait(label.." control")end
   W.click(name,where,details,after,guard)
   return true
end
function W.door()
   W.present("door")
   local b=W.b
   local m=b.awakeningModal
   if not m or not m.doors then return W.wait("door reveal")end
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
   local p=W.button(m,"rects cardRects doorRects",pos)
   return button("door",p,"door",details,function()
      if b.endless.doorDepth then return end
      if reward=="gold"and coins~=gold+900+300*depth then return end
      if reward=="essence"and jungsu~=essence+6+2*depth then return end
      if reward=="core"and not (ui._coreSelect and ui._coreSelect.active)then return end
      return {reward=reward,gold=coins,essence=jungsu,hand=reward=="core"}
   end,function()
      return b.awakeningModal==m and W.json(read())==W.json(cards)and depth==b.endless.doorDepth
          and held(inventory)and gold==coins and essence==jungsu
   end)
end
local function swap(r,h,active)
   local old=r.old
   W.present("replacement_"..r.phase)
   if r.phase=="open"then
      local rect=W.core(old)
      local p=rect and W.center(rect)
      if not p then return W.wait("equipped core")end
      W.click("inventory_open",p,{id=old},function()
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
      return button("resume offer",W.button(ui,"_coreScrollRect"),"core_resume",{cards=r.cards},function()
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
      local p=W.button(h,"discardRect")
      return button("discard",p,first and "core_confirm"or "core_discard",{id=old},function()
         if first then
            if h._discardConfirm then r.phase="discard";return {id=old,confirm=true}end
         elseif not W.equipped(old)and #W.inventory()==7 then
            assert(held(r.remaining),"Wrong core discarded")
            r.phase="resume"
            return {id=old,held=7,remaining=W.inventory()}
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
   local a=F.core(v)
   local kind=a.discard and "defer"or a.kind
   if hand.replacement then
      assert(kind=="select"and hand.replacement==a.id,"Different replacement after discard")
   end
   local p
   if kind=="select"then p=W.button(h,"_padCardRects choiceRects cardRects",a.pos)or W.button(ui,"_coreSelectChoiceRects",a.pos)
   elseif kind=="defer"then p=W.button(h,"backRect")
   else p=W.button(h,kind.."Rect")end
   return button("core "..kind,p,"core_"..kind,{input=v,choice=a},function()
      if kind=="defer"then
         if not ui._deferredCoreSelect then return end
         assert(held(v.held)and #v.held==8,"Inventory changed on defer")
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
             and coreFreeRerollsRemaining==v.free and h.rerollCost==v.price and held(v.held)
   end)
end
local function shopCards()
   local cards={}
   for i,x in ipairs(ui._itemOffers or {})do
      local rank=W.level(x.id)
      local ok=not (ui._itemShopPurchased or {})[i]and rank<x.maxLevel and
               (rank>0 or #(ui._itemPurchased or {})<8)
      local discount=W.b._shopDiscountUsed and 0 or 1
      local cost=ok and math.max(0,x.prices[rank+1]-discount)or nil
      cards[i]={id=x.id,level=rank,available=ok,cost=cost}
   end
   return cards
end
local function toggle(open,t)
   W.present(open and "shop entry"or "shop exit")
   local p=W.button(ui,"_shopSectionRect _shopButtonRect")
   return button("shop",p,open and "shop_open"or "shop_close",{open=open},function()
      if (not not ui._shopMode)==open and (not open or (ui._itemOffers and #ui._itemOffers>0))then
         t.shopReady=W.time()+.7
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
      if used==8 and maxed or jungsu<2 then t.shopped=true;return false end
      return toggle(true,t)
   end
   if t.shopReady and W.time()<t.shopReady then return true end
   local anim=ui._shopRefreshAnim
   if anim and anim.phase and anim.phase~="idle"then return W.wait("shop refresh")end
   W.present("shop")
   local v={cards=shopCards(),order=coreSelectionsMade+1,step=t.shopStep or 1,essence=jungsu,
            price=ui._itemRerollCost,free=not not ui._freeRerollPending,hammer=W.equipped("26")}
   if #v.cards==0 or not v.price then return W.wait("shop offers")end
   local f,c=W.field()
   local a=F.shop(v,f.units,c)
   if a.kind=="leave"then return toggle(false,t)end
   local it=a.pos and v.cards[a.pos]
   local cost=it and it.cost or (v.free and 0 or v.price)
   local p=it and W.button(ui,"_itemShopSlotRects _itemShopRects",a.pos)
   if not it then p=W.button(ui,"_itemShopRerollRect")end
   assert(cost<=jungsu and cost>=0,"Unpayable purchase")
   return button("shop "..a.kind,p,"shop_"..a.kind,{essence=v.essence,cost=cost,id=a.id,level=it and it.level,
          pos=a.pos},function()
      if jungsu~=v.essence-cost then return end
      if it then
         if not (ui._itemShopPurchased or {})[a.pos]or W.level(a.id)~=it.level+1 then return end
      else
         if v.free and ui._freeRerollPending then return end
         if W.json(shopCards())==W.json(v.cards) and ui._itemRerollCost==v.price and not v.free then return end
      end
      t.shopStep=v.step+1;t.shopReady=W.time()+.55
      return {essence=jungsu,id=a.id,level=it and W.level(a.id)}
   end,function()
      return ui._shopMode and jungsu==v.essence and W.json(shopCards())==W.json(v.cards)
             and v.price==ui._itemRerollCost and v.free==(not not ui._freeRerollPending)
   end)
end
end
