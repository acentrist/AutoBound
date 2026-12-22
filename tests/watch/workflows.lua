-- Exercise real offer and roster drivers with a synthetic render loop.
-- A test may change the fixture only after a verified controller delivery.
local W,E=TestWatch,TestExpedition
local seconds=0
love.timer.getTime=function()return seconds end
W.isolate()
W.wave=1;W.hp=7;W.limit=8;W.started=true
W.record("start",{wave=0,stage=1,empty=true,endless=true,hp=7,machine="nudge",slots=W.limit})
local b={rosterUnits={},rosterSymbols={},mode="spin"}
W.b=b;phase="spin";battlefield=b
function b:setRosterHeld(u,held)u._held=held end
function b:beginRosterLift(u)assert(u._held)end
function b:dropRoster(u)
   assert(u._held and u.x==b.rosterUnits[1].x and u.y==b.rosterUnits[1].y)
   u._held=false
end
local controls={core_back=240,core_right=280,corescroll=250,core_card2=220,
                section_shop=295,shop_reroll1=300,shop_sell1=310,section_battlefield=320,
                section_stone=330,stonequest1=340,stonequest2=350,spin=360,
                nudge1=380,nudge2=390,nudge3=400,absorb=430,imprint_insert_1=440,
                class2=480,class3=490,awakening2=480}
for i=1,8 do controls["core"..i]=90+10*i end
Controller.bridge.detect=function()
   if ui._coreSelect and ui._coreSelect.active then return "core"end
   if b.classSelect or b.awakeningModal or b.imprintModal then return "modal"end
   return "game"
end
Controller.bridge.targets=function()
   local list={}
   for _,u in ipairs(b.rosterUnits)do list[#list+1]={group="unit",id=u}end
   for id,x in pairs(controls)do list[#list+1]={id=id,x=x-10,y=50,w=20,h=20}end
   return list
end
Controller.clickAt=function(x,y)delivered=x end
Controller.runAction=function(name)
   delivered=assert(({shop=295,stone=330,nudge1=380,nudge2=390,absorb=430,spin=controls.spin})[name],"Unknown action")
end
handleManualCoreInventoryRightClick=function(x,y,button)assert(button==2);delivered=x;return true end
lastLayout={grid={x=560,y=20,w=60,h=60}}
ui={_equippedCoreRects={},_itemPurchased={},virtual={W=1280,H=720}}
coins=550;jungsu=11;spinCost=100;spinsLeft=1;freeSpinCredits=0;spinCount=0;spinsInWave=0;paidSpinsInWave=0
coreSelectionsMade=9;coreFreeRerollsRemaining=0
slot={grid={{"W","W","W"},{"W","W","W"},{"A","W","W"}},spin={},result={}}
local function rect(x)return {x=x-10,y=50,w=20,h=20}end
local function step()
   seconds=seconds+.05;W.frame=W.frame+1;W.check()
   return W.poll()
end
local function act(name,point,apply)
   local p=assert(W.pending,"No pending "..name)
   assert(p.name==name,p.name.." vs "..name)
   delivered=nil
   for i=1,25 do
      step()
      if p.up then break end
   end
   assert(p.up and W.pending==p)
   assert(delivered==point or name=="absorb_drag"and p.control.via=="roster","Wrong button "..name)
   apply()
   step()
   assert(not W.pending,"Missing receipt for "..name)
   seconds=seconds+1
end
local function equip(index,id)
   local r=rect(90+10*index)
   r.inst={id=id}
   ui._equippedCoreRects[index]=r
end
function replaceCore(stale)
   for i,id in ipairs({"10","26","04","07","15","19","22","27"})do equip(i,id)end
   local hand={offers={{id="01"},{id="12"},{id="23"}},active=true,rerollCost=2,
               _btnRects={back=rect(240)}}
   ui._coreSelect=hand
   ui._coreScrollRect=rect(250)
   assert(W.cores())
   act("core_defer",240,function()
      hand.active=false;ui._deferredCoreSelect=hand
   end)
   local detail={mode="detail",active=true,offers={[2]={id="10"}},discardRect=rect(280)}
   assert(W.cores())
   act("inventory_open",100,function()ui._coreSelect=detail end)
   assert(W.cores())
   act("core_confirm",280,function()detail._discardConfirm=true end)
   assert(W.cores())
   act("core_discard",280,function()
      table.remove(ui._equippedCoreRects,1)
      if stale=="other"then equip(5,"34")end
      detail.active=false
   end)
   assert(W.cores())
   act("core_resume",250,function()
      ui._coreSelect=hand;hand.active=true;ui._deferredCoreSelect=nil
      if stale==true then hand.offers[3].id="24"end
   end)
   assert(W.cores())
   act("core_select",220,function()
      equip(8,"12");coreSelectionsMade=10;hand.active=false
   end)
   assert(not W.cores()and W.hand==nil and W.replace==nil)
   hand.active=true;hand.offers[2].id="24";hand._btnRects.skip=rect(290);controls.core_right=290
   assert(W.cores())
   act("core_skip",290,function()coreSelectionsMade=11;hand.active=false end)
end
function constrainedCore(full)
   -- The W12 reveal had only Back and a four-Essence redraw, with no
   -- currency left after three earlier redraws. Skip was absent.
   jungsu=0;coreSelectionsMade=3
   local list=full and {"26","15","07","04","12","22","19","27"}or {"11","15","04"}
   for i,id in ipairs(list)do equip(i,id)end
   local hand={offers={{id="09"},{id="17"},{id="05"}},active=true,rerollCost=4,
               _btnRects={back=rect(240),reroll=rect(280)}}
   ui._coreSelect=hand
   controls.core_card3=230
   W.hand={attempt=4,spent=6}
   assert(W.cores())
   if full then
      act("core_park",240,function()
         hand.active=false;ui._deferredCoreSelect=hand
      end)
   else
      assert(W.pending.info.choice.temporary)
      act("core_select",230,function()
         equip(4,"05");coreSelectionsMade=4;hand.active=false
      end)
   end
   assert(not W.cores()and W.hand==nil and not W.replace)
end
function everyOpeningHand()
   local keys={}
   for id,kind in pairs(E.menus.cores)do
      if kind~="starting contract"and kind~="other machine"then keys[#keys+1]=id end
   end
   table.sort(keys)
   assert(#keys==39)
   local v={essence=0,price=4,free=0,attempt=4,spent=6,order=4,canSkip=false,held={}}
   local total,temporary=0,0
   for i=1,#keys-2 do
      for j=i+1,#keys-1 do
         for k=j+1,#keys do
            v.cards={keys[i],keys[j],keys[k]}
            local a=E.pilot.visibleCore(v)
            assert(a.kind=="select"and v.cards[a.pos]==a.id)
            if a.temporary then
               temporary=temporary+1
               assert(E.menus.cores[a.id]=="skip")
               v.cards={keys[k],keys[j],keys[i]}
               local b=E.pilot.visibleCore(v)
               assert(b.id==a.id and v.cards[b.pos]==b.id)
            end
            total=total+1
         end
      end
   end
   assert(total==9139 and temporary==1140)
end
function rerollShop()
   local t={}
   ui._shopMode=false;ui._itemShopPurchased={};ui._itemRerollCost=2
   ui._itemOffers={{id="24",maxLevel=1,prices={5}}}
   ui._itemShopRerollRect=rect(300);ui._itemShopSlotRects={rect(310)}
   ui._shopSectionRect=rect(320)
   assert(W.shop(t))
   act("shop_open",295,function()ui._shopMode=true end)
   assert(W.shop(t))
   act("shop_reroll",300,function()
      jungsu=9;ui._itemOffers={{id="51",maxLevel=2,prices={4,6}}}
   end)
   assert(W.shop(t))
   act("shop_buy",310,function()
      jungsu=6;ui._itemShopPurchased[1]=true
      ui._itemPurchased={{id="51",level=1}};b._shopDiscountUsed=true
   end)
   assert(W.shop(t))
   act("shop_close",320,function()ui._shopMode=false end)
   assert(t.shopped and not W.shop(t))
end
function previewShop(change)
   -- Re-read the current page before every visit, even when its cycle did
   -- not change. Only the actual shop can sell an item or roll new stock.
   local t={}
   ui._shopMode=false;ui._itemShopPurchased={};ui._itemRerollCost=3
   ui._itemOfferCycleId=0;b.wave={id=0}
   ui._itemOffers={{id="24",maxLevel=1,prices={5}},{id="09",maxLevel=3,prices={3,4,5}},
                   {id="04",maxLevel=3,prices={3,4,5}}}
   local useful={id="51",maxLevel=2,prices={4,6}}
   local function stay()
      local quiet={}
      assert(not W.shop(quiet)and quiet.shopped and not W.pending)
      assert(not ui._shopMode and not W.shop(quiet))
   end
   if change=="unchanged"then stay();return end
   if change=="sold"then
      ui._itemOffers[1]=useful;ui._itemShopPurchased[1]=true;stay();return
   end
   if change=="funds"then
      ui._itemOffers[1]=useful;jungsu=2;stay();jungsu=3
   elseif change=="manual"then stay();ui._itemOffers[1]=useful
   elseif change=="free"then jungsu=1;ui._freeRerollPending=true
   elseif change=="paid"then ui._itemRerollCost=2
   elseif change=="stale"then ui._itemOfferCycleId=1
   elseif change=="absent"then ui._itemOffers={}
   elseif change=="incomplete"then ui._itemOffers[3]=nil
   elseif change=="unknown"then ui._itemOffers[1]={id="??"}
   elseif change=="transition"then b.wave.id=2
   elseif change=="animating"then ui._shopRefreshAnim={phase="refresh"}
   elseif change=="updated"then ui._itemOffers[1]=useful
   else error("Unknown preview case")end
   assert(W.shop(t))
   act("shop_open",295,function()
      ui._shopMode=true
      if change=="absent"then ui._itemOffers[1]=useful end
      if change=="updated"then ui._itemOffers[1]={id="24",maxLevel=1,prices={5}}end
   end)
   if change=="updated"then
      assert(W.shop(t))
      act("shop_close",320,function()ui._shopMode=false end)
      assert(not W.shop(t))
   end
end
function spinStone()
   local t={spins=0,stones={},armed={}}
   local a,z=rect(340),rect(350)
   a.stoneDef={id="01"};z.stoneDef={id="20"}
   a.canClaim=true;z.canClaim=true
   ui._stoneQuestCardHitAreas={a,z};ui._ownedStones={0,0};ui._spinButtonRect=rect(360)
   package.loaded["src.game.stone"]={readyCount=function()return 2 end,canActivate=function()return true end}
   assert(W.stone(t))
   act("stone_open",330,function()ui._stoneMode=true end)
   assert(W.stone(t))
   act("stone",350,function()
      ui._stoneMode=false
      freeSpinCredits=1;ui._stoneActivated={phase="active"}
   end)
   assert(W.stone(t))
   act("stone_spin",360,function()
      freeSpinCredits=0;slot.spin.active=true
   end)
   assert(W.finishSpin(t))
   slot.spin.active=false;slot.result.checked=true;slot.result.isStoneSpin=true
   assert(W.finishSpin(t) and not t.active and t.spins==0 and not t.assist)
end
function deferredSpin(change)
   local t={spins=0,armed={},plan={target="W",bet=1,ban={}}}
   spinCost=100;spinsLeft=6;spinCount=14
   assert(W.spin(t))
   act("spin",360,function()
      coins=coins-100;slot.spin.active=true;paidSpinsInWave=1
   end)
   slot.spin.active=false;slot.result.checked=true
   if change=="double"then spinCount=16 end
   if change=="charge"then paidSpinsInWave=2 end
   assert(W.finishSpin(t)and t.active and t.spins==0 and not t.assist)
   if change=="timeout"then seconds=seconds+100;return W.finishSpin(t)end
   spinsLeft=5
   assert(W.finishSpin(t)and t.active)
   slot.spin.active=true;spinCount=15
   assert(W.finishSpin(t)and t.active)
   slot.spin.active=false;spinsInWave=1
   assert(W.finishSpin(t)and not t.active and t.spins==1 and t.assist and not W.turnCounterWait)
end
function tryNudge(unresponsive)
   local t={assist=true,plan={target="W"}}
   spinsLeft=0
   ui._nudgeEnabled=true;ui._nudgeRects={rect(380),rect(390),rect(400)}
   assert(W.assist(t))
   ui._coinPopupsActive=true
   for i=1,20 do step()end
   assert(not W.pending.up)
   ui._coinPopupsActive=false
   b.rosterSymbols[1]="W"
   for i=1,20 do step()end
   assert(not W.pending.up)
   b.rosterSymbols[1]=nil
   local banner=unresponsive=="banner"
   if banner then
      ui.unitSpawnBannerState={active=true,queue={1,2,3,4,5,6,7,8,9,10}}
      step();step()
      assert(not W.pending.up)
      slot._preSpinSeq={active=true}
      for i=1,20 do step()end
      assert(not W.pending.up and not delivered)
      slot._preSpinSeq.active=false
      ui._nudgeEnabledByIndex={false,true,true}
      for i=1,20 do step()end
      assert(not W.pending.up and not delivered)
      ui._nudgeEnabledByIndex[1]=true
      unresponsive=false
   end
   if unresponsive then
      for i=1,26 do step()end
      assert(W.pending.up and W.pending.nudgeAfter)
      seconds=seconds+41
      return step()
   end
   act("nudge",380,function()
      assert(W.pending.nudgeBefore.banner==banner and not W.pending.nudgeBefore.preSpin)
      ui._nudgeUsedWaveId=1
      slot.grid[3][1]="W"
      slot.result.checked=true
   end)
   assert(not W.assist(t))
end
-- The observed W37 start and final boards. The middle board is one legal
-- shift that pays the descending left diagonal before a Torch reroll.
function torchNudge(change)
   local t={assist=true,plan={target="D"}}
   spinsLeft=2;coins=36;spinCount=138;spinsInWave=4;paidSpinsInWave=3
   if change~="missing"then equip(1,"27")end
   ui._nudgeEnabled=true
   slot.grid={{"M","W","W"},{"D","D","S"},{"W","D","A"}}
   assert(W.assist(t))
   for i=1,26 do step();if W.pending.up then break end end
   assert(delivered==390 and W.pending.up)
   ui._nudgeUsedWaveId=1;ui._nudgeUsedSpinWaveId=1;ui._nudgeUsedSpinIndex=4
   step()
   assert(W.pending and not W.pending.torch)
   if change=="counter"then spinCount=139 end
   slot.grid={{"M","H","W"},{"D","W","S"},{"W","D","A"}}
   slot._witchTorchPending={protectedCells={["1:3"]=true,["2:2"]=true,["3:1"]=true}}
   step()
   assert(W.pending and W.pending.torch.mask=="001010100")
   slot._witchTorchPending=nil
   slot.grid={{"A","H","W"},{"H","W","W"},{"W","H","S"}}
   if change=="protected"then slot.grid[3][1]="D"end
   step()
   assert(not W.pending and not W.assist(t))
end
function checkDiscount()
   spinCost=200;coins=150
   spinsLeft=4;W.lastDiscount=50
   assert(not W.canSpin())
   nudgeSpinDiscountPending=true
   assert(W.canSpin()and W.price()==150)
   spinsLeft=1
   assert(W.price()==100)
   equip(1,"11")
   ui._equippedCoreRects[1].inst._nutrientDiscountPending=.5
   assert(W.price()==0 and freeSpinCredits==0)
   ui._spinPrice=25
   assert(W.price()==25)
   freeSpinCredits=1
   assert(W.price()==0)
end
function armSpin(stale)
   local t={plan={target="W",bet=1,ban={"S","M","H","A","D","W"}},spins=0,armed={}}
   for i,id in ipairs({"12","04","07","26"})do equip(i,id)end
   local held=ui._equippedCoreRects
   ui._slotCellRects={rect(510),nil,nil,nil,nil,nil,rect(570)}
   controls.spin=600
   local function nextAction(name,point,apply)
      assert(W.spin(t))
      act(name,point,apply)
   end
   -- Crown was already selected. Pressing it a second time would cancel it.
   held[1].inst._oldCrownTargetSym="W"
   assert(W.spin(t)and not W.pending)
   held[2].inst._banStampPendingSym="A";held[2].inst._banStampPendingWave=0
   if stale=="slide"or stale=="swapped"then
      controls.core2=1350
      assert(W.spin(t)and not W.pending and not delivered)
      controls.core2=110
      assert(W.spin(t)and W.pending and not delivered)
      controls.core2=1350
      for i=1,10 do step()end
      assert(W.pending.sliding and not delivered)
      controls.core2=110
      step()
      assert(not W.pending.sliding and not delivered)
      if stale=="swapped"then held[2],held[4]=held[4],held[2]end
      act("arm",110,function()ui._manualCoreTargetingKey="BanStamp"end)
      stale=false
   else
      nextAction("arm",110,function()ui._manualCoreTargetingKey="BanStamp"end)
   end
   nextAction("core_symbol",570,function()
      ui._manualCoreTargetingKey=nil;held[2].inst._banStampPendingWave=1
   end)
   nextAction("arm",120,function()
      held[3].inst._x2Armed=true
      if stale then coins=coins-1 end
   end)
   nextAction("arm",130,function()held[4].inst._hammerFateArmedWave=1 end)
   nextAction("spin",600,function()
      coins=250;paidSpinsInWave=1;slot.spin.active=true
   end)
   assert(t.hammered and t.banned and t.active and not next(t.armed))
   assert(not t.selecting and not t.commands and not t.quote)
end
local function unit(x,sym)
   return {x=x,y=200,sym=sym or "W",grade="normal",absorbLV=1,rank=1,imprints={},randomOptions={}}
end
function placeLastUnit(change)
   local u=unit(255)
   b.rosterUnits={u};b.rosterSymbols={"W"}
   local t={placed={}}
   function b:clampToRosterArea(x,y)return x,y end
   local old=Controller.bridge.targets
   Controller.bridge.targets=function()
      if u._held or change=="hidden"then return {{id="ready"}}end
      return old()
   end
   assert(W.place(t))
   if change=="hidden"then assert(not W.pending and not u._held);return end
   for i=1,12 do if u._held then break end;step()end
   assert(u._held and W.pending.move=="lift")
   if change=="shop"then ui._shopMode=true end
   if change=="replaced"then b.rosterUnits={unit(255)}end
   if change=="released"then b:setRosterHeld(u,false)end
   act("place",nil,function()
      assert(not u._held and u.x==W.pending.info.x and u.y==W.pending.info.y)
   end)
   assert(t.placed[W.id(u)]and not W.place(t))
end
local pointer
local function pick(field,donor,sym,x,y)
   assert(donor==field.rosterUnits[2]and sym==donor.sym)
   return {ref=field.rosterUnits[y==200 and 2 or 1]}
end
package.loaded["src.game.combat"]={absorb_target={
   pick=pick,aim=function(...)
      pointer=pick(...).ref
      return {ref=pointer}
   end}}
function b:rosterSpriteHit(host,sym,x,y)return host.sym==sym and y==198 end
function b:clampToRosterArea(x,y)return math.max(234,math.min(394,x)),math.max(174,math.min(244,y))end
function b:areRosterSpritesTouching(donor,sym,host,other)
   assert(donor._held and donor.sym==sym and host.sym==other)
   return donor.x==host.x and donor.y==host.y
end
function mergeByDrag(wrong)
   local t={spins=1,plan={bet=1}}
   local host=unit(300)
   host.grade="prism"
   local victim=unit(400,"D")
   b.rosterUnits={host,victim}
   b.rosterSymbols={"W","D"}
   host.index=1;victim.index=2
   W.limit=1
   b.absorbButtonRect=rect(430)
   assert(W.train(t,false))
   act("absorb_mode",430,function()b.absorbMode=true end)
   if wrong=="offset"or wrong=="arrival"or wrong=="miss"or wrong=="another"then
      local started=seconds
      local lifts=0
      function b:beginRosterLift(u)assert(u==victim);lifts=lifts+1 end
      function b:areRosterSpritesTouching(d,s,h,o)
         assert(d==victim and h==host and s==victim.sym and o==host.sym and lifts==1)
         if wrong=="miss"or wrong=="arrival"and seconds-started<.54 then return false end
         return d.x==h.x+8 and d.y==h.y
      end
      if wrong=="another"then
         package.loaded["src.game.combat"].absorb_target.pick=function()return {ref=victim}end
      end
      function b:dropRoster(u)
         assert(u==victim and pointer==host and u.x==308 and u.y==200 and host.x==300 and host.y==200)
         u._held=false
      end
   end
   assert(W.train(t,false))
   if wrong=="hidden"then
      Controller.bridge.targets=function()return {{group="unit",id=host}}end
   end
   if wrong=="stop"then
      for i=1,20 do
         step()
         if W.pending.move=="overlap"then break end
      end
      assert(victim._held and victim.x==host.x)
      W.finish("operator")
      assert(not victim._held and victim.x==400 and victim.y==200 and not b.imprintModal)
      return
   end
   act("absorb_drag",400,function()
      assert(pointer==host)
      local m={absorber=host,victim=victim,pending={id=W.member(victim).signature},
               preview={maxSlots=5,action={kind="insert",slot=1}},confirmRect=rect(440)}
      if wrong==true then m.victim=host end
      b.imprintModal=m
   end)
   assert(W.imprint(t))
   act("intake",440,function()
      host.absorbLV=2;host.imprints={{id=W.member(victim).signature,level=1}}
      b.rosterUnits={host};b.imprintModal=nil
   end)
   assert(not t.intake and not W.train(t,false))
end
function protectTransfers(fault)
   local f=holdField(21)
   local t={spins=1,plan={bet=1},absorbed=true}
   b.absorbMode=true
   local active,calls,draws=nil,0,0
   W.bulkInput={
      available=function()return fault~="offline"end,
      lockSeconds=.45,
      open=function(u)
         assert(not active and not u.isShadowMinion)
         active=u;draws=0
      end,
      button=function(u)
         assert(active==u)
         draws=draws+1
         if fault~="hidden"and draws>3 then return rect(460)end
      end,
      activate=function(u,x,y)
         assert(u==active and x==460 and y==60)
         calls=calls+1
         if fault=="lost"then return end
         if fault=="wrong"then u=f.host end
         u.absorbLocked=not u.absorbLocked
      end,
      close=function()assert(active);active=nil end
   }
   local v,team,raw=W.view()
   local a=assert(E.vanguard.absorb(v,team,nil,false))
   for i=1,12 do
      local busy,group=W.prepareGroup(t,v,team,raw,a,false)
      if not busy then
         assert(group and calls==#group.plan.protect and calls==8)
         assert(f.phantom.absorbLocked and f.reserve.absorbLocked and f.extra.absorbLocked)
         assert(not f.host.absorbLocked and not f.follower.absorbLocked)
         local requested={victim=W.id(f.reserve),reason="reserve"}
         assert(W.prepareGroup(t,v,team,raw,requested,false))
         for j=1,20 do step();if not W.pending then break end end
         assert(not W.pending and calls==9 and not active and not f.reserve.absorbLocked)
         return
      end
      if fault=="offline"then assert(not W.pending and t.individual and calls==0);return end
      assert(W.pending.name=="absorb_lock")
      for j=1,110 do
         step()
         if active and fault=="stop"then
            W.finish("operator")
            assert(not active and calls==0)
            return
         end
         if active and fault=="stale"then f.extra.absorbLocked=true end
         if not W.pending then break end
      end
      assert(not W.pending and not active)
      if fault=="hidden"then
         assert(t.individual and calls==0 and not f.phantom.absorbLocked)
         assert(not W.prepareGroup(t,v,team,raw,a,false))
         return
      end
   end
   error("No group after locking")
end
function heldTransfers(fault)
   local f=holdField(fault=="few"and 3 or 10)
   local d,h=f.donors[1],f.host
   local t={spins=1,plan={bet=1}}
   b.absorbMode=true
   if fault=="first"then equip(1,"15")end
   if fault~="cost"then
      for i=1,8 do b.rosterUnits[i].absorbLocked=true end
      f.extra.absorbLocked=true
   end
   local function pickTarget()return {ref=h}end
   package.loaded["src.game.combat"].absorb_target={pick=pickTarget,aim=pickTarget}
   function b:dropRoster(u)
      assert(u==d and u._held and u.x==h.x and u.y==h.y and not u.absorbLocked)
      u._held=false
   end
   local finished,pressed,released=false,0,0
   local native=type(fault)=="string"and fault:match("^native")
   local down=function(action)return action=="other"end
   if native then
      local imp={}
      package.loaded["src.ui.imprint"]=imp
      function imp.modalHitTest(x,y)
         assert(x==460 and y==60)
         return {kind=fault=="native-wrong"and "convert"or "absorbAll"}
      end
      function imp.boardShortcut(name,field)
         assert(name=="absorb"and field==b and not b._absorbHold)
         pressed=pressed+1
         if fault~="native-refused"then b._absorbHold={byPad=true,absorber=h,taken=0}end
      end
      if fault~="native-missing"then Controller.padHeld=down end
      Controller.runAction=function(action)imp.boardShortcut(action,b)end
   else
      W.bulkInput={
         lockSeconds=.4,
         canHold=function()return true end,
         press=function(x,y)
            assert(x==460 and y==60 and pressed==0)
            pressed=pressed+1
         end,
         finished=function()return finished end,
         release=function()released=released+1 end,
         available=function()error("Already locked")end
      }
   end
   controls.imprint_convert_1=450
   if fault~="hidden"and fault~="late"then controls.imprint_absorbAll_2=460 end
   assert(W.train(t,false))
   act("absorb_drag",nil,function()
      b.imprintModal={absorber=h,victim=d,pending={id="relentless"},preview={maxSlots=5,action={kind="convert"}}}
   end)
   if fault=="unlocked"then f.phantom.absorbLocked=false end
   if fault=="changed"then f.mass.victims=function()return {d}end end
   assert(W.imprint(t))
   if fault=="hidden"then
      assert(not W.pending and pressed==0)
      seconds=seconds+.5
      assert(W.imprint(t))
   elseif fault=="late"then
      assert(not W.pending and pressed==0)
      seconds=seconds+.2
      controls.imprint_absorbAll_2=460
      assert(W.imprint(t))
   end
   if fault=="hidden"or fault=="unlocked"or fault=="changed"or fault=="native-missing"or not W.bulk
      or fault=="cost"or fault=="first"or fault=="few"then
      act("intake",450,function()f.remove(d);b.imprintModal=nil end)
      assert(t.absorbed and not t.intake and pressed==0)
      return
   end
   local p=assert(W.pending)
   assert(p.name=="bulk_intake"and not p.up)
   if fault=="stale"then f.extra.absorbLocked=false end
   for i=1,30 do
      step()
      if p.up then break end
   end
   assert(pressed==1 and p.up and p.holding)
   if native then
      assert(Controller.padHeld("absorb")and Controller.padHeld("other")and not Controller.padHeld("battle"))
      if fault=="native-stop"then
         W.finish("operator")
         assert(Controller.padHeld==down and not Controller.padHeld("absorb"))
         return
      end
   end
   local queue=f.mass.victims(b,h,d)
   for i,u in ipairs(queue)do
      for _=1,6 do step();assert(W.pending==p and pressed==1)end
      if fault=="wrong"then f.remove(f.reserve)else f.remove(u)end
      if i==#queue or fault=="interrupted"then finished=true;b.imprintModal=nil end
      if finished and native then
         step()
         assert(W.pending==p and Controller.padHeld("absorb"))
         b._absorbHold=nil
      end
      step()
      if fault=="stop"then
         W.finish("operator")
         assert(not p.holding and released==1)
         return
      end
   end
   assert(not p.holding and not W.pending and t.absorbed and not t.intake)
   if native then assert(Controller.padHeld==down and not down("absorb"))end
   assert(released==0 and h.absorbLV==330 and f.reserve.absorbLocked and f.extra.absorbLocked)
end
function nativeLock(fault)
   local f=holdField(6)
   local u=f.phantom
   local t={}
   b.absorbMode=true
   local imp={}
   package.loaded["src.ui.imprint"]=imp
   local opts={unrelated=true}
   local function draw(scene,actor,view)
      assert(scene==ui and view.unrelated and view.active and actor==u and view.absorbLockUnit==actor)
      imp._absorbLockUnit=actor
      imp._absorbLockDisplayUnit=actor
      imp._absorbLockRect=rect(460)
   end
   imp.draw=draw
   function imp.panelPadTargets(cb)
      cb({id="panel_level"})
      cb({id="panel_lock",disabled=fault=="disabled"})
   end
   function imp.absorbLockHitTest(x,y)
      assert(x==460 and y==60)
      return fault=="other"and f.extra or u
   end
   local calls=0
   Controller.clickAt=function(x,y)
      assert(imp.absorbLockHitTest(x,y)==u)
      calls=calls+1;u.absorbLocked=not u.absorbLocked
   end
   for _,enable in ipairs({true,false})do
      assert(W.requestLock(t,u,W.lockProof(u,enable)))
      for _=1,60 do
         step()
         if not W.pending then break end
         if W.pending.preview then
            if fault=="stop"then
               W.finish("operator")
               assert(imp.draw==draw and calls==0)
               return
            end
            imp.draw(ui,nil,opts)
            assert(not opts.active and not opts.absorbLockUnit)
         end
      end
      assert(not W.pending and imp.draw==draw)
      if fault then assert(calls==0 and t.individual);return end
      assert(u.absorbLocked==enable)
   end
   assert(calls==2)
end
function rankAndAwaken(wrong)
   local u=unit(400,"A")
   u.grade="prism";u.absorbLV=50
   b.rosterUnits={u}
   local function key(branch)
      for k,v in pairs(E.book.classes)do if v=="A/prism/2."..branch then return k end end
      error("Missing class")
   end
   local function option(id,trait)return {id=id,randomOption={id=trait}}end
   local places={rect(470),rect(480),rect(490)}
   b.classSelect={options={option(key(2),"14"),option(key(1),"32")},ru=u,targetRank=2,cardRects=places}
   assert(W.classes())
   act("promote",480,function()
      u.rank=2;u.subclassKey=key(wrong=="class"and 2 or 1)
      u.randomOptions={{id="32"}};b.classSelect=nil
   end)
   b.classSelect={options={option("Seraph","32"),option("Seraph","22"),option("Seraph","14")},
                  ru=u,targetRank=3,cardRects=places}
   assert(W.classes())
   act("promote",490,function()
      u.rank=3;u.randomOptions[2]={id=wrong=="trait"and "22"or"14"};b.classSelect=nil
   end)
   assert(W.member(u).owner=="A09" and E.transfer.cost(W.member(u))==0)
   local ids=E.orders.A09
   b.awakeningModal={choices={ids[3],ids[1],ids[2]},ru=u,cardRects=places,t=0}
   assert(W.classes()and not W.pending)
   b.awakeningModal.t=.66
   assert(W.classes()and not W.pending)
   b.awakeningModal.t=2.3
   assert(W.classes())
   act("awaken",480,function()
      u.awakening={selected={ids[wrong=="awakening"and 2 or 1]}}
      b.awakeningModal=nil
   end)
   assert(W.member(u).awakened==1)
end
function chainedAwakening(timeout)
   rankAndAwaken(false)
   local u=b.rosterUnits[1]
   u.absorbLV=67
   b.rosterUnits[2]={isShadowMinion=true}
   b.rosterSymbols={"A","ENEMY_test"}
   b.endless={}
   W.turn={phase="deploy",placed={}}
   package.loaded["src.game.awakening"].available=function(field,actor)
      assert(field==b and actor==u)
      return #actor.awakening.selected==1
   end
   for i=1,30 do
      step()
      W.drive()
      assert(W.task=="awakening offer"and not W.pending and not u._held)
   end
   if timeout then seconds=seconds+20;W.drive();return end
   local ids=E.orders.A09
   b.awakeningModal={choices={ids[4],ids[2],ids[3]},ru=u,t=2.3}
   W.drive()
   act("awaken",480,function()
      u.awakening.selected[2]=ids[2]
      b.awakeningModal=nil
   end)
   assert(W.member(u).awakened==2 and not W.classes())
end
function testInteraction(fn,condition)
   local ok,why=pcall(assert(_G[fn]),condition)
   if ok then W.finish("operator")else W.failed(why)end
end
