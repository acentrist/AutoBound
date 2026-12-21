-- Keep the scoring counter separate from the Bounty receipt. Supply
-- synthetic damage credit and a target to the installed death handler.
do
local function trial(opt)
 local output={config=opt,receipts={},attempts={}}
 local function make(v,i)
    return {side="ally",rosterIndex=i,atk=5,hp=10,alive=true,_battleKills=0,
            randomOptions=v and {{id="31",variant={value=v}}}or {}}
 end
 local a=make(opt.value,1)
 local other=make("+5",2)
 local actors={a,other}
 local e={side="enemy",hp=opt.hp or 0,x=235,y=330,dying=false,_waveSpawnEnemy=opt.wave,
          _killCredit=actors[opt.meter],_bountyKiller=actors[opt.bounty]}
 if opt.flag then e[opt.flag]=true end
 local b={rosterUnits={{runKills=0},{runKills=0}},allies=actors,enemies={e},wave={id=10,active=true},mode="battle"}
 b.onCoinEvent=function(v)
    local j=v.source==a and 1 or v.source==other and 2 or 0
    output.receipts[#output.receipts+1]={amount=v.amount,source=j}
 end
 for j=1,2 do
    local n=Z.bounty.onDeath(b,e)
    output.attempts[j]={result=n,counted=not not e._bountyDeathCounted,paid=#output.receipts,
                        meter={a._battleKills,other._battleKills},kills={b.rosterUnits[1].runKills,b.rosterUnits[2].runKills}}
 end
 return output
end
suites.bounty=function()
 local out={}
 for _,wave in ipairs({false,true})do
    for _,flag in ipairs({false,"isSummon","isClone","isHusk","isStructure","isTower","isCrystalGuardWall","_batMatronSummon"})do
       for _,hp in ipairs({1,0,-1})do
          out[#out+1]=trial({wave=wave,flag=flag,hp=hp,meter=1,bounty=1,value="+7"})
       end
    end
 end
 for _,value in ipairs({false,"+1","+5","+6","+7","+8","+9","+12"})do
    for meter=0,2 do
       for bounty=0,2 do
          out[#out+1]=trial({wave=true,meter=meter,bounty=bounty,value=value})
       end
    end
 end
 return out
end
end

do
-- Use a second actor with a different Bounty value for ownership tests.
-- No damage, credits or character records are taken from a player battle.
local function hit(opt)
   local function actor(i,value)
      return {rosterIndex=i,hp=150,side="ally",alive=true,_battleKills=0,randomOptions={{id="31",variant={value=value}}}}
   end
   local a,master=actor(1,"+6"),actor(2,"+9")
   local e={side="enemy",_waveSpawnEnemy=true,hp=10,dying=false,x=100,y=200}
   local receipt={}
   local b={allies={a,master},enemies={e},rosterUnits={{},{}},timeStopT=opt.stop and 1 or 0}
   b.onCoinEvent=function(award)receipt[#receipt+1]=award.amount end
   e._storedDamage=opt.stored or 0
   if opt.prior then e._killCredit=master;e._bountyKiller=master end
   local ctx={}
   if opt.flag then a[opt.flag]=true end
   if opt.parent then a[opt.parent]=master end
   if opt.effect then ctx[opt.effect]=true end
   if opt.redirect then ctx.bountySource=master end
   local function id(u)return u==a and 1 or u==master and 2 or u==nil and 0 or u==false and -1 or -2 end
   local t={config=opt,payout=receipt,owner=id(Z.bounty.source(b,a,ctx)),
            scorer=id(Z.bounty.killCredit(b,a,ctx))}
   Z.bounty.recordDamage(b,e,opt.damage,a,ctx)
   t.kill=id(e._killCredit);t.bounty=id(e._bountyKiller)
   if opt.damage>=10 then
      e.hp=0
      t.gold=Z.bounty.onDeath(b,e)
      t.meter={a._battleKills,master._battleKills}
   end
   return t
end
suites.bounty_hits=function()
 local out={}
 for _,flag in ipairs({false,"isGuardianGolem","isTower","isDecoyDummy","isStructure","isItemEffect","isSummon","isClone","isFireSpirit","isShadowMinion"})do
    for _,parent in ipairs({false,"master","summonOwner","cloneOwner","_itemOwner"})do
       for _,redirect in ipairs({false,true})do out[#out+1]=hit({flag=flag,parent=parent,redirect=redirect,damage=10})end
    end
 end
 for _,effect in ipairs({false,"itemDamage","fromItem","combatExperienceReplay"})do
    for _,prior in ipairs({false,true})do
       for _,stop in ipairs({false,true})do
          for _,stored in ipairs({0,3,10})do
             for _,damage in ipairs({0,6,7,9,10,15})do
                out[#out+1]=hit({damage=damage,stored=stored,stop=stop,prior=prior,effect=effect})
             end
          end
       end
    end
 end
 return out
end
end
