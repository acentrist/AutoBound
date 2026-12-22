-- This isolated LÖVE queue has no game library, no state methods and no hit-test injection.
-- The test observes the delivered events, including the order of frames and button releases.
local time,queue,tick=0,{},0
local identity="Slotbound"
local function refuse()error("Unexpected game call")end
local function rect(x,y)return {x=x-10,y=(y or 60)-10,w=20,h=20}end
package.loaded["src.save"]={save=refuse}
package.loaded["src.game.endless"]={noteDefeat=refuse}
package.loaded["src.game.run_report"]={publish=refuse}
package.loaded["src.game.achievements"]={unlock=refuse,onWaveEnd=refuse}
__slotTakeRunCheckpoint=refuse;__slotRunCheckpointTick=refuse
love={
   timer={getTime=function()return time end},keyboard={isDown=function()return false end},
   graphics={getDimensions=function()return 1280,720 end},
   filesystem={setIdentity=function(t)identity=t end,getIdentity=function()return identity end},
   run=function()return function()end end,draw=function()end,
   event={push=function(...)queue[#queue+1]={...}end,quit=function()quit=true end}}
phase="menu"
ui={virtual={W=1280,H=720}}
mainmenu={playRect=rect(20)}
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
local rotation,battle
local function press(x,y,button)
   local b=battlefield
   if x==20 then
      mainmenu.modeSelect={open=true,endlessRect=rect(40)}
   elseif x==40 then
      mainmenu.modeSelect=nil;mainmenu.stageSelect={open=true,stageRects={rect(60)}}
   elseif x==60 then
      mainmenu.stageSelect=nil;mainmenu.machineSelect={open=true,nudgeRect=rect(80)}
   elseif x==80 then enter()
   elseif x==100 then
      assert(button==2 and b.wave.id==0)
      coins=coins-200
      b.classSelect={onMercContractSelect=refuse,options={{mercCandidate={sym="W",grade="normal"}}},
                     cardRects={rect(200)}}
   elseif x==200 then
      b.rosterUnits={{x=394,y=209,sym="W",grade="normal",absorbLV=1,rank=1}}
      b.rosterSymbols={"W"}
      b.classSelect=nil
   elseif x==300 then
      ui._shopMode=not ui._shopMode
   elseif x==400 then
      assert(ui._shopMode and jungsu==5)
      ui._itemPurchased={{id="51",level=1}}
      jungsu=jungsu-3
      b._shopDiscountUsed=true;ui._itemShopPurchased[1]=true
   elseif x==500 then
      assert(not ui._shopMode and spinsLeft==1)
      coins=coins-100;spinsLeft=0;spinsInWave=1;paidSpinsInWave=1;spinCount=spinCount+1
      rotation=tick;slot.spin.active=true;slot.result.checked=false
   elseif x==800 then
      assert(b.mode=="spin"and not slot.spin.active and spinsLeft==0)
      b.wave.id=b.wave.id+1;b.mode="battle";battle=tick
      b.allies={{alive=true,rosterIndex=1,sym="W"}}
   elseif x==900 then
      error("Unexpected speed click")
   else error("Unmapped input "..x.."/"..y)end
end
function testFrames()
   local loop=love.run()
   for frame=1,1200 do
      tick=frame
      time=time+1/60
      local batch=queue
      queue={}
      for _,event in ipairs(batch)do
         if event[1]=="mousepressed"then press(event[2],event[3],event[4])end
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
         jungsu=5;spinsInWave=0;paidSpinsInWave=0;spinsLeft=1
         ui._equippedCoreRects={}
      end
      loop()
      love.draw()
      if quit then return end
   end
   error("Session did not stop")
end
