-- Award Tactical Interest before the banked rewards of the installed cores.
do
local function admissionSeries(reset,env,maximum,cash,bank,remaining)
 local s,b,ui=reset({"05","28"},cash,41)
 b.sandboxMode=false;b.gameOver=false;b._endlessGold=0
 local r={cash=cash,maximum=maximum,bank=bank,remaining=remaining}
 env.freeSpinCredits=0;env.spinsLeft=remaining
 r.payments=setRound(env,b,{winBonus=0,refund=0})
 local sack=K.getRuntimeActive()[1]
 local a=K.chalice_greed
 for j=1,bank do
   local ctx=spinFixture(s,ui,41,j)
   s._coreSpinMods=K.prepareSpin(ctx)
   s.grid=unpackGrid("WWWAMDHAS")
   ctx.grid=s.grid
   local result=s:evaluateWin()
   local serial=a.beginSpin(ctx)
   assert(a.noteOutcome(result,41,serial))
   a.finishSpin(41)
   K.finishSpinModifiers()
 end
 r.chalice=a.getState(41).amount
 local enter=admission(env,b,maximum)
 b:spawn("W",1,{grade="normal"})
 for _,q in ipairs(b.rosterSpawnMeta)do q.randomOption=nil;q.randomOptions={}end
 r.sack=K.getCoinSackSavedAmount(sack)
 observed(function(watch)
   watch(K,"onBattleStart",function(x)
      r.args=take(x,"waveId remainingBaseSpins gold")
      r.at=env.coins
   end)
 end,function()
    r.admitted=enter(area())
 end)
 r.final=env.coins;r.mode=b.mode;r.deployed=#b.allies;r.wave=b.wave.id
 r.chaliceAfter=a.getState(41).amount;r.sackAfter=K.getCoinSackSavedAmount(sack)
 return r
end
suites.admitted_cash=function()
 return withSession("nudge",function(reset,env)
    local out={}
    for _,maximum in ipairs({0,50})do
     for _,cash in ipairs({0,9,10,49,50,98,99,100,101,149,150,199,200,249,250,299,300,399,400,499,500,530,999,1000,1350})do
       for _,bank in ipairs({0,1,2,3})do
         out[#out+1]=admissionSeries(reset,env,maximum,cash,bank,6-bank)
       end
     end
    end
    return out
 end)
end
end
