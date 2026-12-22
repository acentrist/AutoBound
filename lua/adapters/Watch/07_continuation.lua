-- A native save carries the game state. Keep an independent observation
-- so an incomplete restore cannot issue purchases or alter the roster.
do
local function observation()
   local f,_,raw=W.field()
   local detail={}
   for i,u in ipairs(W.b.rosterUnits)do
      detail[i]={branch=W.branches[f.units[i].id],subclass=u.subclassKey or u.subclass,
                 locked=u.absorbLocked==true,choices=(u.awakening or {}).selected or {}}
   end
   return {field=f,detail=detail,last=W.lastId(),cores=W.inventory(),grid=assert(W.grid(),"Missing saved grid"),
           credits=freeSpinCredits,spins=spinsLeft,gold=coins,essence=jungsu,seed=W.b.endless.seed,
           shield=not not W.b._earlyBaseShieldUsed,door=W.b.endless.doorDepth},raw
end
function W.checkpoint()
   local save=W.privateCheckpoint()
   local state=observation()
   state.owned=W.ownedLocks()
   local money=save.state.economy
   assert(money.coins==state.gold and money.jungsu==state.essence and money.freeSpinCredits==state.credits
          and money.spinsLeft==state.spins and #save.state.battlefield.rosterUnits==#state.field.units,
          "Incomplete native checkpoint")
   W.storeCheckpoint(save,state)
   W.status("Private checkpoint saved after W"..W.closed,true)
end
function W.startContinuation()
   local b,expected=assert(battlefield),assert(W.expectedField)
   local ref=assert(W.resume)
   assert(W.resumed and not W.started and b.stage==1 and b.endless and (b.endless.stage or 1)==1
          and not b.sandboxMode and not ui._blastEnabled and b.mode=="spin"and not b.gameOver
          and b.wave.id==ref.after and b.baseHP==ref.hp,"Different field after Resume")
   W.b=b;W.wave=ref.after;W.pressure=expected.field.pressure
   W.bindRoster(expected.field.units,expected.detail,expected.last)
   local actual,raw=observation()
   for k,v in pairs(actual)do
      assert(W.json(v)==W.json(expected[k]),"Restored "..k.." differs from the private checkpoint")
   end
   W.bindLocks(expected.owned,raw)
   actual.owned=W.ownedLocks()
   assert(W.json(actual)==W.json(expected),"Incomplete private field restoration")
   local ids={}
   for i,row in ipairs(actual.field.units)do ids[i]=row.id end
   W.hp=b.baseHP;W.limit=W.profile.paidSlots;W.lastDiscount=W.profile.lastDiscount
   W.closed=ref.after;W.wave=W.closed+1;W.started=true
   W.waitSince=W.time()
   W.record("start",{wave=W.closed,stage=1,empty=false,endless=true,hp=W.hp,machine="nudge",slots=W.limit,
                     resume=ref,owned=actual.owned,rosterIds=ids})
   W.status(("Resumed after W%d | %d units | %d protected"):format(W.closed,#ids,#actual.owned),true)
end
end
