-- Render a controller surface with separate title, mode, stage, machine,
-- battlefield, merchant and modal scopes. No dependency on the game.
local time,tick=0,0
local identity="Slotbound"
local function refuse()error("Unexpected game call")end
local function rect(x,y)return {x=x-10,y=(y or 60)-10,w=20,h=20}end
package.loaded["src.save"]={save=refuse}
package.loaded["src.game.endless"]={noteDefeat=refuse}
package.loaded["src.game.run_report"]={publish=refuse}
package.loaded["src.game.achievements"]={unlock=refuse,onWaveEnd=refuse}
__slotRunCheckpointTick=refuse
function __slotTakeRunCheckpoint()
   local b=battlefield
   assert(identity=="AutoBoundWatch"and b.mode=="spin"and b.wave.id>0)
   assert(__slotRunCheckpointTick()==false and package.loaded["src.save"].save())
   __slotRunCheckpoint={version=1,stage=1,difficulty=3,wave=b.wave.id+1,state={
      machine="nudge",endless=b.endless,slot={grid=slot.grid},cores={},
      battlefield={baseHP=b.baseHP,rosterUnits=b.rosterUnits,rosterSymbols=b.rosterSymbols},
      economy={coins=coins,jungsu=jungsu,freeSpinCredits=freeSpinCredits,spinsLeft=spinsLeft},
      inventory={purchased=ui._itemPurchased}}}
end
love={
   data={hash=function(k,v)assert(k=="sha256");return v end,encode=function()return string.rep("0",64)end},
   timer={getTime=function()return time end},keyboard={isDown=function()return false end},
   handlers={mousepressed=refuse,mousereleased=refuse,keypressed=refuse,keyreleased=refuse},
   graphics={getDimensions=function()return 1280,720 end},
   filesystem={setIdentity=function(t)identity=t end,getIdentity=function()return identity end},
   run=function()return function()end end,draw=function()end,
   event={push=refuse,quit=function()quit=true end}}
phase="menu"
ui={virtual={W=1280,H=720}}
mainmenu={buttons={{id="play"}},exitConfirm={action="exit",active=false}}
function mainmenu.isEndlessWindow()return mainmenu.stageSelect.endless end
function mainmenu.getRunSave(stage)
   local e=package.loaded["src.game.endless"]
   if e.slot then
      assert(e.slots()[stage]==e.slot(stage))
      return e.slot(stage)
   end
end
local mode={active=false,entries={{id="standard"},{id="endless"}}}
local machine={active=false,entries={{id="nudge"},{id="blast"}},stage=1,endless=true,difficulty=3,t=2}
package.loaded["src.ui.flow"]={mode_select={state=mode},machine_select={state=machine,showsStones=function()return false end}}
package.loaded["src.ui.upgrade"]={getCoreFavoriteSlots=function()return 0 end,getCoreFavorites=function()return {}end}
package.loaded["src.game.cores"]={favoriteCandidates=function()return {}end}
package.loaded["src.game.stone"]={readyCount=function()return 0 end}
package.loaded["src.game.awakening"]={available=function()return false end}
isManualCoreUsable=function()return true end
__slotCanPrepareBattlefieldNow=function()return true end
__slotShopDiscountFor=function(n)return n-1 end
package.loaded["src.ui.mainmenu"]=mainmenu
local card=rect(100)
card.inst={id="10"}
local function enter()
   phase="spin";stage=1
   coins=550;jungsu=2;coreFreeRerollsRemaining=2;coreSelectionsMade=0
   spinCount=0;spinsInWave=0;paidSpinsInWave=0;freeSpinCredits=0;spinsLeft=1;spinCost=150
   battlefield={stage=1,wave={id=0},baseHP=7,mode="spin",endless={seed=44},rosterUnits={},rosterSymbols={},
      battleFastForwardRect=rect(900),battleFastForwardLevel=initialSpeed,allies={}}
   slot={grid={{"W","M","M"},{"A","H","A"},{"S","M","D"}},spin={active=false},result={checked=false}}
   ui={virtual=ui.virtual,_nudgeEnabled=true,_equippedCoreRects={card},_itemPurchased={},_itemShopPurchased={},
       _itemOffers={{id="51",maxLevel=2,prices={4,6}}},_shopSectionRect=rect(300),
       _itemShopSlotRects={rect(400)},_itemRerollCost=2,_spinButtonRect=rect(500),_battleStartRect=rect(800)}
end
local rotation,battle,loadingStage,loadingMachine
local function press(x,y,button)
   local b=battlefield
   if x==20 then
      assert(not loadingStage,"Play repeated during a transition")
      mode.active=true
   elseif x==40 then
      mode.active=false;loadingStage=tick
   elseif x==60 then
      assert(not loadingMachine,"Stage repeated during a transition")
      mainmenu.stageSelect.diffActive=true;mainmenu.stageSelect.selectedStage=1
   elseif x==70 then
      local c=mainmenu.exitConfirm
      assert(not c.active and not loadingMachine,"Difficulty repeated")
      if mainmenu.getRunSave(1)then
         c.active=true;c.action="newrun";c.ready=tick+8
         c.newRun={stage=mainmenu.stageSelect.selectedStage,difficulty=3,endless=mainmenu.stageSelect.endless}
         return
      end
      mainmenu.stageSelect.diffActive=false;loadingMachine=tick
   elseif x==720 or x==760 then
      local c=mainmenu.exitConfirm
      assert(c.active and c.action=="newrun"and c.newRun and tick>=c.ready and not loadingMachine,"Unexpected choice")
      c.active=false;c.action="exit";c.newRun=nil
      if x==760 then return end
      mainmenu.stageSelect.diffActive=false;loadingMachine=tick
   elseif x==75 then
      local save=assert(mainmenu.getRunSave(1))
      local data=save.state
      enter()
      battlefield.wave.id=save.wave-1
      battlefield.rosterUnits=data.battlefield.rosterUnits
      battlefield.rosterSymbols=data.battlefield.rosterSymbols
      slot.grid=data.slot.grid
      ui._equippedCoreRects={}
      coins=data.economy.coins;jungsu=data.economy.jungsu
      if changeRestored then changeRestored()end
   elseif x==80 then enter()
   elseif x==100 then
      assert(button==2 and b.wave.id==0)
      coins=coins-200
      local merc={sym="W",grade="normal"}
      b.classSelect={options={{mercCandidate=merc}},cardRects={rect(200)},
                     onMercContractSelect=function(selected)
                        assert(selected==merc)
                        press(200)
                     end}
   elseif x==200 then
      b.rosterUnits={{x=394,y=209,sym="W",grade="normal",absorbLV=1,rank=1}}
      b.rosterSymbols={"W"}
      b.classSelect=nil
   elseif x==300 then
      ui._shopMode=not ui._shopMode
   elseif x==400 then
      assert(ui._shopMode and jungsu==15)
      ui._itemPurchased={{id="51",level=1}}
      jungsu=jungsu-3
      b._shopDiscountUsed=true;ui._itemShopPurchased[1]=true
   elseif x==500 then
      assert(not ui._shopMode and spinsLeft==1)
      coins=coins-100;spinsLeft=0;spinsInWave=spinsInWave+1;paidSpinsInWave=paidSpinsInWave+1;spinCount=spinCount+1
      rotation=tick;slot.spin.active=true;slot.result.checked=false
   elseif x==800 then
      assert(b.mode=="spin"and not slot.spin.active and spinsLeft==0)
      b.wave.id=b.wave.id+1;b.mode="battle";battle=tick
      b.allies={{alive=true,rosterIndex=1,sym="W",x=394,y=209}}
   elseif x==900 then
      error("Unexpected speed click")
   else error("Unmapped input "..x.."/"..y)end
end
local function detect()
   if phase=="menu"then
      if mainmenu.exitConfirm.active then return "confirm"end
      if mode.active then return "mode"end
      if machine.active or mainmenu.stageSelect then return "stage"end
      return "menu"
   end
   if battlefield and battlefield.classSelect then return "modal"end
   return "game"
end
local function targets(context)
   local out={}
   local function add(id,x)
      local r=rect(x);r.id=id;out[#out+1]=r
   end
   if context=="menu"then add("menu1",20)
   elseif context=="mode"then add("mode2",40)
   elseif context=="confirm"then
      if tick>=(mainmenu.exitConfirm.ready or 0)then add("yes",720);add("no",760)end
   elseif context=="stage"then
      if machine.active then add("machine1",80)
      elseif mainmenu.stageSelect.diffActive then
         add("diff2",70)
         if mainmenu.getRunSave(1)then add("save",75)end
      else add("stage1",60)end
   elseif context=="modal"then add("class1",200)
   elseif ui._shopMode then add("section_battlefield",300);add("shop_sell1",400)
   else
      add("section_shop",300);add("spin",500);add("ready",800);add("fastforward",900)
      if ui._equippedCoreRects[1]then add("core1",100)end
   end
   return out
end
Controller={bridge={detect=detect,targets=targets},clickAt=press,
   runAction=function(name)press(assert(({shop=300,spin=500,battle=800})[name]))end}
function __slotCanStartBattleNow()
   return battlefield.mode=="spin"and spinsLeft==0 and not slot.spin.active
end
function __slotRequestManualBattleStart(pressed)
   assert(pressed and __slotCanStartBattleNow())
   press(800)
end
handleManualCoreInventoryRightClick=function(x,y,b)press(x,y,b);return true end
function testFrames()
   local loop=love.run()
   for frame=1,maxFrames or 1200 do
      tick=frame
      time=time+1/60
      if injectTestInput then injectTestInput(frame)end
      if loadingStage and tick-loadingStage==22 then
         loadingStage=nil;mainmenu.stageSelect={open=true,endless=true}
      end
      if loadingMachine and tick-loadingMachine==22 then
         loadingMachine=nil;mainmenu.stageSelect=nil;machine.active=true
      end
      if rotation and tick-rotation==14 then
         slot.spin.active=false;slot.result.checked=true;rotation=nil
      end
      if battle and changeManually and battlefield.wave.id==1 then
         local setting=({[12]=2,[27]=1,[42]=2})[tick-battle]
         if setting then
            battlefield.battleFastForwardLevel=setting
            battlefield.battleFastForward=setting>1
         end
      end
      if battle and tick-battle==60 then
         assert(battlefield.battleFastForwardLevel==(changeManually and 2 or initialSpeed))
         if battlefield.wave.id==1 then
            package.loaded["src.game.achievements"].onWaveEnd(battlefield,
               {waveId=1,victory=true,duration=3,allyDeaths=0})
         else
            package.loaded["src.game.achievements"].onWaveEnd({victory=true})
         end
         battlefield.mode="spin";battle=nil
         -- The next shop can spend three after reserving twelve for the core hand.
         jungsu=15;spinsInWave=0;paidSpinsInWave=0;spinsLeft=1
         ui._equippedCoreRects={}
      end
      loop()
      love.draw()
      if afterTestDraw and afterTestDraw(frame)then return end
      if quit then return end
   end
   error("Session did not stop")
end
