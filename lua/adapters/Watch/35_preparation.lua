-- Use available Stones and the Merc Contract before the shop and regular spins.
do
local F=Expedition.pilot
function W.hire(t)
   local core=W.core("10")
   if t.hired or W.wave>3 or not core or coins<200 or core.disabled or core.inst._mercContractUsedWave==W.wave
      or not isManualCoreUsable(core.inst,package.loaded["src.game.cores"])then return false end
   W.present("contract")
   local p=W.coreButton("10")
   if not p then return W.wait("Merc Contract icon")end
   local gold=coins
   W.issue("hire_open",p,{id="10",gold=gold},function()
      local m=W.b.classSelect
      if m and m.onMercContractSelect and not m.stonePick then
         assert(coins==gold-200,"Unexpected contract cost")
         t.hired=true
         return {gold=coins,cost=gold-coins}
      end
   end,function()return W.equipped("10")and coins==gold end)
   return true
end
local function stoneCards(t)
   local result,keys={},{}
   for i,r in ipairs(ui._stoneQuestCardHitAreas or ui._stoneCardRects or {})do
      local card=r.stoneDef or r.stone or r.card
      if card and card.id then
         local quest=r.quest or (ui._stoneQuestStates or {})[(ui._stoneQuests or {})[card.key]]
         local done=r.canClaim
         if done==nil and type(quest)=="table"then done=quest.completed and not quest.failed end
         local ready=done==true and not r.disabled and (ui._ownedStones or {})[i]==0 and not t.stones[i]
         keys[#result+1]=i
         result[#result+1]={id=card.id,ready=not not ready}
      end
   end
   return result,keys
end
function W.stone(t)
   if t.stone then
      if ui._stoneActivated and ui._stoneActivated.phase=="active"then return W.spin(t,t.stone)end
      return W.wait("Stone activation")
   end
   local stone=assert(package.loaded["src.game.stone"])
   if not ui._stoneMode then
      if stone.readyCount(ui)==0 then return false end
      if not stone.canActivate(ui,W.b,slot)then return W.wait("Stone available")end
      W.present("Stone entry")
      return W.issue("stone_open","section_stone",{open=true},function()
         if ui._stoneMode and ui._stoneQuestCardHitAreas then
            t.stoneReady=W.time()+.4
            return {open=true}
         end
      end,function()return not ui._stoneMode and stone.readyCount(ui)>0 end)
   end
   if t.stoneReady and W.time()<t.stoneReady then return true end
   local cards,keys=stoneCards(t)
   if #cards==0 then return W.wait("Stone cards")end
   local objective="foundation"
   if #W.b.rosterUnits>0 and W.grid()then
      local v,team=W.view()
      objective=F.supply(v,team).task
   end
   local pos=F.stone(cards,objective)
   if not pos then return W.wait("claimable Stone")end
   W.present("stone")
   local index=keys[pos]
   local credits=freeSpinCredits
   return W.issue("stone","stonequest"..index,{id=cards[pos].id,pos=index,credits=credits,task=objective},function()
      if not ui._stoneMode and freeSpinCredits==credits+1 then
         t.stones[index]=true;t.stone=cards[pos].id
         return {id=t.stone,credits=freeSpinCredits}
      end
   end,function()
      local now=stoneCards(t)
      return ui._stoneMode and W.json(cards)==W.json(now)and freeSpinCredits==credits
   end)
end
end
