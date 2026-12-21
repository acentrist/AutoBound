-- Private admission handler with the same pending-spin dependency as start.
local function admission(env,b,maximum)
 local update=dependencyOf(love.update,"spawnWinningLineUnits jackpotPrismStep winSeq")
 local source=dependencyOf(update,"onBattleStart __slotCanStartBattleNow BattleStartGuard")
 local up=module("ui.upgrade")
 local function bind(v,has)
   if v==up then return {getMaxInterestBonus=function()return maximum end}end
   if has and has("result failure hiddenContext")then
      assert(getfenv(v)==env,"Unstaged pending result")
      return v
   end
   if has and (has("getMaxInterestBonus") or has("battlefield wave")and debug.getinfo(v,"u").nups==0)then
      return privateHandler(v,env,bind)
   end
   error("Unknown battle entry dependency")
 end
 env.BattleStartGuard=assert(_G.BattleStartGuard)
 env.CoreSelectFlow=module("ui.flow").core_select
 env.__slotCanPrepareBattlefieldNow=privateHandler(_G.__slotCanPrepareBattlefieldNow,env,bind)
 env.__slotCanStartBattleNow=privateHandler(_G.__slotCanStartBattleNow,env,bind)
 env.Render2={closeDpsWindow=nothing,closeSynergyWindow=nothing}
 env.phase="spin";env.coinPopups={}
 -- A fresh post-cap selection interval leaves both W41 attempts outside the modal.
 env.scrollIntroAnim={slideState="done",spinCountdown=20};env.ui._coreSelect={active=false}
 env.ui.pauseOverlayState={active=false}
 env.ui._shopMode=false;env.ui._stoneMode=false
 env.ui.battlefield=b
 return privateHandler(source,env,bind)
end

-- Stop before battlefield simulation when the following outcome is supplied.
-- The pending paid spin is settled inside the original admission handler.
local function settleEntry(env,b,maximum)
 local enter=admission(env,b,maximum or 0)
 local begin=b.beginBattle
 b.beginBattle=function(self)
    self.wave.id=self.endless.wave
    return true
 end
 local ok,result=pcall(enter,area())
 b.beginBattle=begin
 if not ok then error(result)end
 assert(result,"Battle entry refused")
end
