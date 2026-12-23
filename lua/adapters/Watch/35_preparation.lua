-- Use available Stones and the Merc Contract before the shop and regular spins.
do
local Core=Expedition.menus.coreIds
local F=Expedition.pilot
local contractCost=Expedition.menus.contractCost
local lastHireWave=3
function W.hire(t)
   local core=W.core(Core.MercContract)
   if t.hired or W.wave>lastHireWave or not core or coins<contractCost or core.disabled or core.inst._mercContractUsedWave==W.wave
      or not isManualCoreUsable(core.inst,package.loaded["src.game.cores"])then return false end
   W.present("contract")
   local p=W.coreButton(Core.MercContract)
   if not p then return W.wait("Merc Contract icon")end
   local gold=coins
   W.issue("hire_open",p,{id=Core.MercContract,gold=gold},function()
      local m=W.b.classSelect
      if m and m.onMercContractSelect and not m.stonePick then
         assert(coins==gold-contractCost,"Unexpected contract cost")
         t.hired=true
         return {gold=coins,cost=gold-coins}
      end
   end,function()return W.equipped(Core.MercContract)and coins==gold end)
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
-- In fast mode the same quest object and the game's useCard callback
-- are available on the field. The displayed Stone panel is draw-dependent.
local function fieldCards(t,stone)
   local quest=assert(package.loaded["src.game.quest"])
   local cards,keys={},{}
   for i=1,3 do
      local d=stone.cardStone(ui,i)
      if d then
         local key=ui._stoneQuests and ui._stoneQuests[d.key]
         local q=key and quest.get(key)
         local eligible=stone.isBoughtCard(ui,i)or q and q.completed and not q.failed
         local ready=eligible and ui._ownedStones[i]==0 and not t.stones[i]
         cards[#cards+1]={id=d.id,ready=not not ready}
         keys[#keys+1]=i
      end
   end
   return cards,keys
end
function W.stone(t)
   if t.stone then
      if ui._stoneActivated and ui._stoneActivated.phase=="active"then return W.spin(t,t.stone)end
      return W.wait("Stone activation")
   end
   local stone=assert(package.loaded["src.game.stone"])
   local direct=W.fast and not ui._stoneMode and stone.cardStone and stone.useCard and stone.isBoughtCard
   if not ui._stoneMode then
      if stone.readyCount(ui)==0 then return false end
      if not stone.canActivate(ui,W.b,slot)then return W.wait("Stone available")end
   end
   if not ui._stoneMode and not direct then
      if not W.sectionReady()then return W.wait("Stone section cooldown")end
      W.present("Stone entry")
      return W.issue("stone_open","section_stone",{open=true},function()
         if ui._stoneMode and ui._stoneQuestCardHitAreas then
            t.stoneReady=W.clock()+.4
            return {open=true}
         end
      end,function()return not ui._stoneMode and stone.readyCount(ui)>0 end)
   end
   if t.stoneReady and W.clock()<t.stoneReady then return true end
   local read=direct and fieldCards or stoneCards
   local cards,keys=read(t,stone)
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
   local function claim()
      local card=assert(stone.cardStone(ui,index))
      assert(card.id==cards[pos].id and stone.useCard(index,card),"Stone activation refused")
   end
   return W.issue("stone","stonequest"..index,{id=cards[pos].id,pos=index,credits=credits,task=objective},function()
      if not ui._stoneMode and freeSpinCredits==credits+1 then
         t.stones[index]=true;t.stone=cards[pos].id;t.stoneTask=objective
         return {id=t.stone,credits=freeSpinCredits}
      end
   end,function()
      local now,indices=read(t,stone)
      local available=direct and not ui._stoneMode and stone.canActivate(ui,W.b,slot)
      return (available or not direct and ui._stoneMode)and indices[pos]==index
         and W.json(cards)==W.json(now)and freeSpinCredits==credits
   end,nil,nil,direct and claim)
end
end
