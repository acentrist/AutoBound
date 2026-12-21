-- Does unresolved prior paid failure affect the next charge?
do
local function priceHistory(reset,env,start,price,config)
  local w=config.same and 41 or 40
  local s,b,ui=reset(config.ids,500,w)
  b.sandboxMode=false;b.gameOver=false;b._endlessGold=0
  local r={config=config,checks={}}
  r.charges=setRound(env,b,{winBonus=0,refund=0})
  env.freeSpinCredits=config.paid and 0 or 1
  local code=config.win and "WWWAMDHAS"or "WWAAMWHDW"
  plannedBoard(start,s,code)
  r.won=s.result.won
  if s.result.winSeq then s.result.winSeq.active=false end
  if not config.same then
    if config.admitted then
      settleEntry(env,b)
    else
      b.wave.id=40
      K.onBattleStart({waveId=40,remainingBaseSpins=env.spinsLeft,gold=env.coins})
    end
    b.onWaveEnd({waveId=40,victory=true,duration=20,allyDeaths=3})
    b.endless.wave=41
  end
  local ctx=spinFixture(s,ui,41,config.same and 2 or 1)
  b.onAbsorb({victim={sym="W",grade="normal",rank=1,absorbLV=1,randomOptions={}}})
  if config.x2 then assert(K.setX2Armed(true,ctx))end
  r.before=env.coins;r.quote=price()
  r.basis=env.spinCost
  observed(function(watch)
    watch(K,"getSpinPriceDiscount",function(w)
       local v=K.exportState()
       for _,q in ipairs(v)do
          if q.id=="11"then
             r.checks[#r.checks+1]={wave=w,leaf=q._nutrientDiscountPending or 0}
          end
       end
    end)
  end,function()r.started=start(false)end)
  assert(r.started)
  r.final=env.coins;r.mod=modifierSummary(s._coreSpinMods)
  for t=1,35 do s:update(.1)end
  assert(s.result.checked)
  return r
end
local function histories(admitted)
 return withSession("nudge",function(reset,env,start,price)
    local out={}
    for _,same in ipairs(admitted and {false} or {false,true})do
     for _,paid in ipairs({false,true})do
      for _,win in ipairs({false,true})do
       for _,x2 in ipairs({false,true})do
        for _,ids in ipairs({{"07","11","15"},{"07","11","15","04"},{"07","11","15","16"}})do
          out[#out+1]=priceHistory(reset,env,start,price,{paid=paid,win=win,same=same,x2=x2,ids=ids,admitted=admitted})
        end
       end
      end
     end
    end
    return out
 end)
end
suites.leaf_history=function()return histories()end
suites.leaf_admission=function()return histories(true)end
end
