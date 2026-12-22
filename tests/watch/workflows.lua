-- Exercise real offer and roster drivers with a synthetic render loop.
-- A test may change the fixture only after a verified controller delivery.
local W,E=TestWatch,TestExpedition
local seconds=0
love.timer.getTime=function()return seconds end
local hovers=0
love.handlers.mousemoved=function()hovers=hovers+1 end
love.run() -- Install the same event filters as the player before driving individual frames.
W.isolate()
W.wave=1;W.hp=7;W.limit=8
if W.resume then
   local function enter(name,id,screen,origin,destination)
      local c={screen=screen,id=id,via="target"}
      W.accepted=W.accepted+1
      W.record("request",{action=W.accepted,name=name,info={screen=origin},control=c})
      W.frame=W.frame+1
      W.record("delivery",{action=W.accepted,step="activate",control=c})
      W.frame=W.frame+1
      W.record("accepted",{action=W.accepted,name=name,receipt={screen=destination}})
   end
   enter("menu_title","menu1","menu","title","endless")
   enter("menu_endless","mode2","mode","endless","stage")
   enter("menu_stage","stage1","stage","stage","difficulty")
   enter("menu_resume","save","stage","difficulty","field")
   W.wave=2;W.closed=1;W.resumed=true
   W.record("start",{wave=1,stage=1,empty=false,endless=true,hp=7,machine="nudge",slots=W.limit,
                      resume=W.resume,owned={1},rosterIds={1,2}})
else
   W.record("start",{wave=0,stage=1,empty=true,endless=true,hp=7,machine="nudge",slots=W.limit})
   W.started=true
end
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
   delivered=assert(({shop=295,stone=330,absorb=430,spin=controls.spin})[name],"Unknown action")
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
function unusedNudge(change)
   -- The W58 board. The first column stays S/S/S even for some real shifts.
   local t={assist=true,plan={target="W"}}
   W.turn=t;b.stage=1;b.endless={};b.baseHP=7;b.absorbMode=true
   for i=1,15 do b.rosterUnits[i]=unit(241+i*7);b.rosterSymbols[i]="W"end
   slot.grid={{"S","A","M"},{"S","S","S"},{"S","W","S"}}
   slot.result.checked=true
   coins=109;jungsu=68;spinCost=150;spinsLeft=4;spinsInWave=2;spinCount=169;paidSpinsInWave=2
   ui._nudgeEnabled=true;ui._nudgeEnabledByIndex={true,true,true}
   ui.unitSpawnBannerState={active=true}
   equip(1,"27")
   local shifting=false
   function slot:isNudging()return shifting end
   assert(W.assist(t))
   for i=1,20 do step();if W.pending.up then break end end
   assert(W.pending.up and delivered==380 and W.pending.available)
   for i=1,10 do step()end
   assert(W.pending and W.pending.available)
   if change=="animation"then shifting=true
   elseif change=="column"then ui._nudgeEnabledByIndex[1]=false
   elseif change=="money"then coins=108
   elseif change=="roster"then b.rosterUnits[1]=unit(248)
   elseif change=="delayed"then ui._nudgeUsedWaveId=1
   elseif change=="board"then slot.grid[1][2]="J"end
   step()
   shifting=false;ui._nudgeEnabledByIndex[1]=true;coins=109;slot.grid[1][2]="A"
   ui.unitSpawnBannerState.active=false
   for i=1,35 do if not W.pending then break end;step()end
   if W.pending then seconds=seconds+41;return step()end
   if change=="delayed"then assert(not t.nudgeSkipped);return end
   assert(t.nudgeSkipped)
   t.assist=true
   assert(not W.assist(t)and not t.assist and not W.pending)
   if change=="late"then ui._nudgeUsedWaveId=1;W.observe()end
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
function protectedTransfer(variant)
   local h=unit(301);h.grade="prism";h.rank=3;h.owner="W09";h.absorbLV=410
   local s=unit(300,"A");s.grade="prism";s.rank=3;s.owner="A09";s.absorbLV=135
   local archer=unit(302,"A");archer.grade="advanced";archer.absorbLV=15
   local d=unit(303,"D")
   b.rosterUnits={h,s,archer,d};b.rosterSymbols={"W","A","A","D"}
   local t={spins=1,plan={bet=1},placed={}}
   local bad=h
   if variant=="early"or variant=="first_overlord"then
      h.owner=nil;h.absorbLV=2;h.rank=1
      if variant=="first_overlord"then d.grade="prism";bad=d end
   elseif variant=="seraph"then bad=s
   elseif variant=="support"then bad=archer
   elseif variant=="reserve"then t.plan.donor=W.id(h);t.plan.bet=2
   elseif variant=="wrong_reserve"then bad=d;t.plan.donor=W.id(archer);t.plan.bet=2
   elseif variant=="locked"then h.absorbLocked=true;b.absorbMode=true end
   W.limit=3
   function E.vanguard.absorb(v,team,requested)
      if bad==archer then assert(team.keep[W.id(archer)]=="support")end
      return {victim=W.id(bad),receiver=W.id(d),reason=requested and "reserve"or "capacity"}
   end
   W.train(t,false)
   error("Protected donor passed")
end
function mergeByDrag(wrong)
   local t={spins=1,plan={bet=1}}
   local host=unit(300)
   host.grade="prism"
   local victim=unit(400,"D")
   if wrong=="locked"then victim.absorbLocked=true end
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
   if wrong=="manual"then
      love.handlers.mousepressed(host.x,host.y,1,false,1)
      love.handlers.mousemoved(victim.x,victim.y,100,0,false)
   end
   if wrong=="stop"or wrong=="manual"or wrong=="changed_donor"or wrong=="locked_held"then
      for i=1,20 do
         step()
         if W.pending.move=="overlap"then break end
      end
      assert(victim._held and victim.x==host.x)
      if wrong=="stop"then
         W.finish("operator")
         assert(not victim._held and victim.x==400 and victim.y==200 and not b.imprintModal)
         return
      elseif wrong=="manual"then
         love.handlers.mousereleased(victim.x,victim.y,1,false,1)
         assert(hovers==1 and victim._held and not host._held)
      elseif wrong=="changed_donor"then b.rosterUnits[2]=unit(400,"D")
      else victim.absorbLocked=true end
   end
   act("absorb_drag",400,function()
      assert(pointer==host)
      local m={absorber=host,victim=victim,pending={id=W.member(victim).signature},
               preview={maxSlots=5,action={kind="insert",slot=1}},confirmRect=rect(440)}
      if wrong==true then m.victim=host end
      if wrong=="reversed"then m.victim,m.absorber=host,victim end
      b.imprintModal=m
   end)
   assert(W.imprint(t))
   if wrong=="manual"then
      love.handlers.mousepressed(440,60,1,false,1)
      love.handlers.mousereleased(440,60,1,false,1)
      assert(W.muted.input==2 and not W.pending.up and b.imprintModal.victim==victim)
   end
   if wrong=="reversed_late"then b.imprintModal.victim,b.imprintModal.absorber=host,victim end
   if wrong=="locked_late"then victim.absorbLocked=true end
   if wrong=="donor_removed"then b.rosterUnits={host}end
   if wrong=="other_mark"then b.imprintModal.pending.id="unexpected"end
   if wrong=="other_slots"then b.imprintModal.preview.maxSlots=4 end
   act("intake",440,function()
      host.absorbLV=2;host.imprints={{id=W.member(victim).signature,level=1}}
      b.rosterUnits={host};b.imprintModal=nil
   end)
   assert(not t.intake and not W.train(t,false))
end
function crowdedTransfer(variant)
   -- Like W31, a third sprite can cover a recipient between move and drop.
   local h=unit(317);h.grade="prism";h.y=174
   local d=unit(345,"D")
   local blocker=unit(296,"A");blocker.grade="prism";blocker.y=178
   b.rosterUnits={h,d,blocker};b.rosterSymbols={"W","D","A"}
   h.index=1;d.index=2;blocker.index=3
   W.limit=2;b.absorbMode=true
   local t={spins=1,plan={bet=1},placed={}}
   W.turn=t
   local lifts,drops,spaced=0,0,false
   local function choose()
      local valid=spaced and variant~="repeat"or variant~="immediate"and W.pending.move=="lift"
      return {ref=valid and h or blocker}
   end
   package.loaded["src.game.combat"].absorb_target={pick=choose,aim=choose}
   function b:beginRosterLift(u)
      if b.absorbMode then assert(u==d);lifts=lifts+1 else assert(u==h)end
   end
   function b:dropRoster(u)
      if b.absorbMode then
         assert(spaced and u==d and d.x==h.x and d.y==h.y and lifts==2)
         drops=drops+1
      else
         assert(u==h and (h.x-blocker.x)^2+(h.y-blocker.y)^2>=40^2)
         spaced=true
      end
      u._held=false
   end
   assert(W.train(t,false))
   assert(W.pending.info.receiver==W.id(h)and W.pending.info.victim==W.id(d),"Unexpected crowded transfer")
   act("absorb_drag",nil,function()
      assert(drops==0 and not d._held and d.x==345 and d.y==200 and W.pending.returned)
      if variant=="altered"then blocker.absorbLV=2 end
   end)
   if variant=="unrelated"then W.issue("spin","spin",{},function()end)end
   assert(t.separate and not t.intake and W.train(t,false))
   act("absorb_mode",430,function()b.absorbMode=false end)
   assert(W.train(t,false))
   act("place",nil,function()
      assert(spaced and not h._held and not d._held and not t.placed[W.id(h)])
      if variant=="moved"then h.x=317;h.y=174 end
   end)
   assert(W.train(t,false)and not W.pending and W.task=="receiver landing")
   seconds=seconds+.25
   assert(W.train(t,false))
   act("absorb_mode",430,function()b.absorbMode=true end)
   if variant=="changed"then d.absorbLV=2 end
   assert(W.train(t,false))
   act("absorb_drag",nil,function()
      assert(drops==1 and not d._held)
      b.imprintModal={absorber=h,victim=d,pending={id=W.member(d).signature},
                      preview={maxSlots=5,action={kind="insert",slot=1}}}
   end)
   assert(W.imprint(t))
   act("intake",440,function()
      h.absorbLV=2;h.imprints={{id=W.member(d).signature,level=1}}
      table.remove(b.rosterUnits,2);table.remove(b.rosterSymbols,2);b.imprintModal=nil
   end)
   assert(not t.intake and not t.separate and #b.rosterUnits==2 and drops==1)
end
function singleConversion(available)
   local function mark(id,level)return {id=id,level=level or 5}end
   local function add(sym,grade,level,owner,marks)
      local i=#b.rosterUnits+1
      local u={x=240+5*i,y=190,index=i,sym=sym,grade=grade,absorbLV=level or 1,
               owner=owner,rank=owner and 3 or 1,imprints=marks or {},randomOptions={},
               awakening={selected=owner and {"one","two","three"}or {}}}
      b.rosterUnits[i]=u;b.rosterSymbols[i]=sym
      return u
   end
   add("W","prism",711,"W09",
       {mark("majesty",4),mark("bash"),mark("lifesteal"),mark("volley"),mark("relentless",1)})
   local h=add("A","prism",310,"A09",
       {mark("majesty",4),mark("transfer",2),mark("execute"),mark("timeless",1),mark("relentless")})
   for i=1,5 do add("A","advanced",4,nil,{mark("blind",2)})end
   add("D","normal")
   local d=add("D","normal")
   for i=1,9 do add("D","normal")end
   local spare=add("D","prism")
   b.absorbMode=true
   local t={spins=1,plan={bet=1}}
   local function pickTarget()return {ref=h}end
   package.loaded["src.game.combat"].absorb_target={pick=pickTarget,aim=pickTarget}
   function b:dropRoster(u)
      assert(u==d and u._held and u.x==h.x and u.y==h.y and not u.absorbLocked)
      u._held=false
   end
   controls.imprint_convert_1=450
   if available then controls.imprint_absorbAll_2=460 end
   assert(W.train(t,false))
   act("absorb_drag",nil,function()
      b.imprintModal={absorber=h,victim=d,pending={id="relentless"},preview={maxSlots=5,action={kind="convert"}}}
   end)
   assert(W.imprint(t))
   act("intake",450,function()
      assert(table.remove(b.rosterUnits,d.index)==d)
      table.remove(b.rosterSymbols,d.index)
      h.absorbLV=h.absorbLV+2;b.imprintModal=nil
   end)
   assert(not t.intake and #b.rosterUnits==18 and b.rosterUnits[18]==spare)
   for _,u in ipairs(b.rosterUnits)do assert(not u.absorbLocked)end
end
function savedLock(fault)
   local u,other=unit(300,"D"),unit(400,"W")
   b.rosterUnits={u,other};b.rosterSymbols={"D","W"}
   assert(W.id(u)==1 and W.id(other)==2 and W.resumed)
   u.absorbLocked=true;other.absorbLocked=true
   W.bindLocks({1},b.rosterUnits)
   W.started=true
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
      return fault=="other"and other or u
   end
   local calls=0
   Controller.clickAt=function(x,y)
      assert(imp.absorbLockHitTest(x,y)==u)
      calls=calls+1
      if fault=="wrong"then other.absorbLocked=false
      elseif fault~="lost"then u.absorbLocked=false end
   end
   assert(W.unlockDonor(fault=="foreign"and other or u))
   for _=1,125 do
      step()
      if not W.pending then break end
      if W.pending.preview then
         if fault=="stop"then
            W.finish("operator")
            assert(imp.draw==draw and calls==0)
            return
         end
         if fault=="stale"then other.absorbLocked=false end
         imp.draw(ui,nil,opts)
         assert(not opts.active and not opts.absorbLockUnit)
      end
   end
   assert(not W.pending and imp.draw==draw and calls==1 and not u.absorbLocked and other.absorbLocked)
   assert(not W.unlockDonor(u)and #W.ownedLocks()==0)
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
