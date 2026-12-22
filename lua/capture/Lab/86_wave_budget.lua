-- Installed wave and absorption callbacks with new local state.
local setRound
do
setRound=function(env,b,flags)
  local up=module("ui.upgrade")
  local h=_G.battlefield
  local function bind(value,has)
    if value==Q then return Q end
    if value==up then return {
       getWinGoldBonus=function()return flags.winBonus end,
       getComebackGoldBonus=function()return flags.refund end,
       getExtraFreeSpins=zeroCost
    }end
    if value==L.hidden then return value end
    if type(value)=="table" and value.onWaveStart then return {onWaveStart=nothing}end
    if has then
       if has("onBattleEnd gold")or has("onRoundStart spinsLeft")or has("getComebackGoldBonus")
          or has("battlefield wave")or has("nudgePreview goldGain")then
          return privateHandler(value,env,bind)
       end
       if has("result failure hiddenContext")or has("getUpgradeState upgrades")then return nothing end
       return function()error("Unknown wave callback")end
    end
    if type(value)=="table"then return {} end
    if type(value)=="number"then return 0 end
    if type(value)=="boolean"then return false end
  end
  local req=env.require
  env.require=function(k)
    if k=="src.game.achievements"then return {onWaveEnd=nothing,onSlotWin=nothing,onClutchWin=nothing}end
    return req(k)
  end
  env.Tutorial={onWaveEnded=nothing,onAbsorbCompleted=nothing}
  env.WinPity.finishWave=nothing
  env.WinPity.onWaveStart=nothing
  env.waveTimer={}
  env.addJungsuPopup=nothing
  env.awardOriginiteForGate=nothing
  env.markRunClearedIfFinalWave=nothing
  env.clearRunSaveForStage=nothing
  env.__slotSettleRunOriginite=nothing
  env.slot.endless=b.endless
  local receipts={}
  env.addCoinPopup=function(g)table.insert(receipts,g)end
  env.getAbsorbRandomOptionRewards=privateHandler(_G.getAbsorbRandomOptionRewards,env,bind)
  b.onAbsorb=privateHandler(h.onAbsorb,env,bind)
  b.onWaveEnd=privateHandler(h.onWaveEnd,env,bind)
  b.onCoinEvent=privateHandler(h.onCoinEvent,env,bind)
  return receipts
end
local function roundSample(reset,env,flags)
  local s,b,ui=reset(flags.ids or {},flags.start or 300,flags.wave)
  b.wave.id=flags.wave
  b._endlessGold=flags.loot or 0
  b.sandboxMode=false;b.gameOver=flags.gameOver or false
  env.freeSpinCredits=flags.credits or 0
  env.spinsInWave=6;env.spinsLeft=0;env.paidSpinsInWave=3;env.spinCost=350
  local r={config=flags}
  r.pops=setRound(env,b,{winBonus=flags.bonus or 0,refund=flags.refund or 0})
  local event={waveId=flags.wave,victory=flags.win,duration=flags.t,allyDeaths=flags.dead}
  K.onBattleStart({waveId=flags.wave,remainingBaseSpins=flags.spare or 0,gold=env.coins})
  b.onWaveEnd(event)
  r.post=take(env,"coins jungsu spinsInWave spinsLeft paidSpinsInWave spinCost freeSpinCredits")
  r.rest=E.takeWaveGold(b)
  r.next=take(b.endless,"wave doorDepth")
  return r,s,b,ui
end
suites.wave_income=function()
  return withSession("nudge",function(reset,env)
    local samples={}
    local function run(cfg)
       table.insert(samples,(roundSample(reset,env,cfg)))
    end
    for _,wave in ipairs({1,2,4,5,7,9,10,11,15,20,25,30,31,35,39,40,41,45,50,55,60,65,75,80,99,100,130,150,200,500,1000})do
      for _,win in ipairs({false,true})do
        for _,boost in ipairs({false,true})do
           run({wave=wave,win=win,t=5,dead=0,loot=boost and 77.9 or 0,bonus=boost and 5 or 0,
                refund=boost and 100 or 0,credits=boost and 1 or 0})
        end
      end
    end
    for _,t in ipairs({0,.49,.5,.51,1,1.2,4.5,5,10,15,19,19.5,19.9,20,21,30,60,100})do
      for dead=0,5 do run({wave=41,win=true,t=t,dead=dead})end
    end
    for _,w in ipairs({1,10,40,41,100})do
      run({wave=w,win=false,t=10,dead=3,gameOver=true,loot=11,refund=150})
    end
    return samples
  end)
end
suites.wave_cash=function()
  return withSession("nudge",function(reset,env,start,price)
    local out={}
    for _,credits in ipairs({0,1,3})do
      for _,initial in ipairs({0,100,300,1500})do
       for _,x2 in ipairs({false,true})do
         local r,s,b,ui=roundSample(reset,env,{wave=41,start=initial,win=true,t=20,dead=3,credits=credits,ids={"07"}})
         r.attempts={};r.x2=x2
         out[#out+1]=r
         for i=1,7 do
           local q={before=env.coins,remaining=env.spinsLeft,base=env.spinCost,credits=env.freeSpinCredits,price=price()}
           r.attempts[#r.attempts+1]=q
           if i==1 and x2 then q.armed=K.setX2Armed(true,spinFixture(s,ui,42,i))end
           q.ok=start(false)
           q.coins=env.coins;q.paid=env.paidSpinsInWave;q.after=env.freeSpinCredits
           if not q.ok then break end
           q.multiplier=s._coreSpinMods.rewardMul
           for j=1,35 do s:update(.1)end
           assert(s.result.checked)
           if s.result.winSeq then s.result.winSeq.active=false end
         end
       end
      end
    end
    return out
  end)
end
local function intakeTrial(reset,env,start,sym,trait)
  local s,b,ui=reset({"07","15","11","19"},300,40)
  local function spawn(name,grade)
    b:spawn(name,1,{grade=grade})
    local t=b.rosterSpawnMeta[#b.rosterSpawnMeta]
    t.randomOption=nil;t.randomOptions={}
  end
  spawn("W","prism");spawn(sym,sym=="Joker" and "special" or "normal")
  assert(b:beginBattle(area(),{sandbox=true}))
  for _=1,30 do b:update(1/60)end
  assert(#b.rosterUnits==2)
  local a,v=b.rosterUnits[1],b.rosterUnits[2]
  b.wave.id=40;b.endless.wave=41
  local receipts=setRound(env,b,{winBonus=0,refund=0})
  if trait then v.randomOption=trait;v.randomOptions={trait}end
  env.freeSpinCredits=0
  local r={sym=sym,before=env.coins,trait=trait and trait.id,value=trait and trait.variant.value}
  local got=0
  observed(function(watch)
    watch(K,"onAbsorb",function(ctx)
      got=got+1;r.wave=ctx.waveId;r.victim=ctx.info and ctx.info.victim and ctx.info.victim.sym
    end)
  end,function()resolveVictim(b,a,v)end)
  r.calls=got;r.left=#b.rosterUnits;r.lv=a.absorbLV
  r.after=env.coins;r.essence=env.jungsu;r.pops=receipts;r.spare=env.spinsLeft;r.credits=env.freeSpinCredits
  local c=spinFixture(s,ui,41,1)
  assert(K.setX2Armed(true,c))
  env.freeSpinCredits=0;env.spinsLeft=6;env.spinsInWave=0
  r.started=start(false)
  if r.started then
    r.mods=modifierSummary(s._coreSpinMods)
    r.coins=env.coins
    for j=1,35 do s:update(.1)end
    assert(s.result.checked)
  end
  return r
end
suites.absorb_receipts=function()
 return withSession("nudge",function(reset,env,start)
   local samples={}
   for _,sym in ipairs(symbols)do samples[#samples+1]=intakeTrial(reset,env,start,sym)end
   for _,k in ipairs(sortedKeys(R.catalog))do
     local d=R.catalog[k]
     if d.id=="12" or d.id=="13"or d.id=="18"then
       local startPct=0
       for _,variant in ipairs(d.variants)do
          local v=R.rollForId(d.id,function()return startPct+variant.chance/2 end)
          samples[#samples+1]=intakeTrial(reset,env,start,"A",v)
          startPct=startPct+variant.chance
       end
     end
   end
   return samples
 end)
end
suites.poor_wins=function()
 return withSession("nudge",function(reset,env,start)
   local questSource=assert(_G.__slotQuestContext)
   assert(debug.getinfo(questSource,"u").nups==0)
   local context=privateHandler(questSource,env,function()error("Unexpected quest dependency")end)
   local handler=Q.onSlotWin
   local original=getfenv(handler)
   local function run()
     local out={}
     for _,coins in ipairs({0,1,149,150,199,200,201,300,301,399,400,401,500,501})do
       for _,paid in ipairs({false,true})do
        for _,bet in ipairs({false,true})do
         for _,win in ipairs({false,true})do
          local s,b,ui=reset({"07"},coins,1)
          env.freeSpinCredits=paid and 0 or 1
          ui._stoneInitialized=true;ui._stoneQuestSeen={C19=true};ui._ownedStones={0,0,0};ui._stoneQuests={OriginStone="C19"}
          local q=Q.get("C19")
          Q.bind(ui,b)
          local ctx=Q.context(ui,b,{initial=true});ctx.machine="nudge";Q.assign(q,ctx)
          local r={coins=coins,paid=paid,bet=bet,win=win};out[#out+1]=r
          env.__slotQuestContext=function()
            local result=context()
            r.signal=result.coins;r.balance=result.jungsu or result.essence
            return result
          end
          if bet then r.armed=K.setX2Armed(true,spinFixture(s,ui,1,1))end
          local code=win and "WWWAMDHAS" or "WWAAMWHDW"
          local orig=s.startSpin
          s.startSpin=function(self,...)
             forceGrid(self._coreSpinMods,code)
             return orig(self,...)
          end
          r.started=start(false);s.startSpin=orig
          if r.started then
             for i=1,35 do s:update(.1)end
             assert(s.result.checked and gridString(s.grid)==code)
          end
          r.after=env.coins;r.done=q.completed;r.count=q.current
         end
        end
       end
     end
     return out
   end
   setfenv(handler,env)
   local ok,res=pcall(run)
   setfenv(handler,original)
   if not ok then error(res)end
   return res
 end)
end
-- Keep the actual roster through a synthetic wave-end event and two transfers.
suites.wave_donors=function()
 return withSession("nudge",function(reset,env,start,price)
   local out={}
   for _,prior in ipairs({false,true})do
    for _,leaf in ipairs({false,true})do
     for _,first in ipairs(symbols)do
       for _,second in ipairs({"W","M","Joker"})do
        local ids={"07","15","19"}
        if leaf then table.insert(ids,"11")end
        local s,b,ui=reset(ids,0,40)
        for i,sym in ipairs({"W",first,second})do
          b:spawn(sym,1,{grade=i==1 and "prism" or sym=="Joker" and "special" or "normal"})
          local meta=b.rosterSpawnMeta[#b.rosterSpawnMeta]
          meta.randomOption=nil;meta.randomOptions={}
        end
        assert(b:beginBattle(area(),{sandbox=true}))
        for j=1,30 do b:update(1/60)end
        assert(#b.rosterUnits==3)
        local actor=b.rosterUnits[1]
        actor.x=120;actor.y=240
        b.rosterUnits[3].x=745;b.rosterUnits[3].y=250
        b.wave.id=39;b.endless.wave=40
        local receipts=setRound(env,b,{winBonus=0,refund=0})
        b.sandboxMode=false;b.gameOver=false
        b._endlessGold=0
        env.freeSpinCredits=0;env.spinsLeft=0;env.spinsInWave=6
        env.paidSpinsInWave=6;env.spinCost=400
        local r={first=first,second=second,prior=prior,leaf=leaf,pops=receipts,calls={}}
        out[#out+1]=r
        observed(function(watch)
         watch(K,"onAbsorb",function(c)
            table.insert(r.calls,{wave=c.waveId,sym=c.info.victim.sym})
         end)
        end,function()
          if prior then resolveVictim(b,actor,b.rosterUnits[2])end
          b.wave.id=40
          K.onBattleStart({waveId=40,remainingBaseSpins=0,gold=env.coins})
          b.onWaveEnd({waveId=40,victory=true,duration=20,allyDeaths=3})
          r.begin=env.coins
          b.endless.wave=41
          if not prior then resolveVictim(b,actor,b.rosterUnits[2])end
          resolveVictim(b,actor,b.rosterUnits[2])
        end)
        r.after=env.coins;r.lv=actor.absorbLV;r.left=#b.rosterUnits
        local ctx=spinFixture(s,ui,41,1)
        assert(K.setX2Armed(true,ctx))
        r.price=price()
        assert(start(false))
        r.mods=modifierSummary(s._coreSpinMods)
        r.coins=env.coins;r.paid=env.paidSpinsInWave;r.free=env.freeSpinCredits
        for j=1,35 do s:update(.1)end
        assert(s.result.checked)
       end
     end
    end
   end
   return out
 end)
end
end
