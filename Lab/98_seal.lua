-- First ordinary donor, rejected requests, idle field and the wave boundary.
do
local function check(reset,env,start,first,second,where,nextDonor)
 local slot,b,ui=reset({"15"},500,41)
 local r={before=Journey.seal(),events={}}
 local function add(kind,w)
    local q={kind=kind,wave=w,prior=Journey.seal()}
    r.events[#r.events+1]=q
    return q
 end
 local function snap(q)
    q.after=Journey.seal()
    local k=K.exportState()[1]
    q.saved={used=k._bloodlineUsedWave,symbol=k._bloodlinePendingSym,id=k.id}
 end
 local function transfer(sym,w)
    if sym=="none"then return end
    local q=add("absorb",w);q.sym=sym
    K.onAbsorb({waveId=w,info={victim={sym=sym}}})
    snap(q)
 end
 local function attempt(mode,w)
    local q=add(mode,w)
    env.coins=mode=="poor"and 99 or 500
    env.freeSpinCredits=mode=="free"and 1 or 0
    q.ok=start(false)
    if q.ok then
       q.mods=modifierSummary(slot._coreSpinMods)
       for i=1,35 do slot:update(.1)end
       if slot.result.winSeq then slot.result.winSeq.active=false end
       q.paid=env.lastSpinWasPaid
    end
    q.cash=env.coins
    snap(q)
 end
 transfer(first,41)
 if where=="poor"or where=="free"or where=="paid"then attempt(where,41)end
 if where=="stone"or where=="automatic"then
    local q=add(where,41)
    local ctx=spinContext(41,true,false,where=="stone")
    ctx.isAutomaticCoreRepeat=where=="automatic"
    local mods=prepare(ctx)
    q.mods={fixed=#(mods.forceCells or {}),jokers=#(mods.forceJokerCells or {}),forced={}}
    for j,cell in ipairs(mods.forceCells or {})do q.mods.forced[j]=cell.symbol end
    snap(q)
 end
 transfer(second,41)
 if where=="retry"or where=="poor"or where=="paid"or where=="stone"or where=="automatic"then
    attempt("paid",41)
 end
 local q=add("battle",41)
 K.onBattleStart({waveId=41,remainingBaseSpins=env.spinsLeft,gold=env.coins})
 snap(q)
 q=add("victory",41)
 K.onBattleEnd({waveId=41,victory=true})
 snap(q)
 b.wave.id=41;b.endless.wave=42
 env.spinsInWave=0;env.paidSpinsInWave=0;env.spinsLeft=6;env.spinCost=100
 transfer(nextDonor,42)
 attempt("paid",42)
 transfer("H",42);attempt("free",42)
 return r
end
suites.seal_order=function()
 return withSession("nudge",function(reset,env,start)
    local out={}
    for _,first in ipairs({"none","W","Joker"})do
       for _,second in ipairs({"none","A","Joker"})do
          for _,mode in ipairs({"idle","retry","poor","free","paid","stone","automatic"})do
             for _,nextDonor in ipairs({"none","D","Joker"})do
                local label=first.."/"..second.."/"..mode.."/"..nextDonor
                out[label]=seeded(127,check,reset,env,start,first,second,mode,nextDonor)
             end
          end
       end
    end
    return out
 end)
end
end
