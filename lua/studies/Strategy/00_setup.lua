-- Keep all helpers behind the Lab's normal recorder isolation. Discard every
-- broad suite registration before selecting these specific Stage 1 contrasts.
suites={}
local late={}
late.flags={getMaxUnitBonus=3,getItemInventoryAdd=2,getBaseHPBonus=0,
            getEarlyBaseShieldEnabled=false,getComebackGuaranteedSpinEnabled=false,
            getBattleSpeedMultiplier=1}
function late.scene(spec,w,cache,gear)
 local roster={}
 for i,entry in ipairs(spec)do
    local d=assert(module("data.awakening").units[entry[1]],entry[1])
    roster[i]={d.sym=="J"and"Joker"or d.sym,d.grade,3,d.key}
 end
 local b,ui=lineup(roster)
 for i,x in ipairs(b.rosterUnits)do
    x.x=110;x.y=120+i*26
    x.imprints={}
    for j=2,#spec[i]do x.imprints[j-1]=copy(assert(cache[spec[i][j]]))end
    assert(A.identity(x)==spec[i][1],"Unexpected owner")
 end
 for i,p in ipairs(gear or{})do
    local item=copy(assert(I.getById(p[1])))
    item.level=p[2]
    ui._itemPurchased[i]=item
 end
 b.wave.id=w-1;b.endless.wave=w;b.sandboxMode=false
 assert(b:beginBattle(area(),{}))
 local allies={}
 for i,x in ipairs(b.allies)do allies[x.rosterIndex or i]=x end
 late.warm(b,w)
 return b,allies,ui
end
function late.warm(b,w)
 local wait=w%10==5 and 385 or 45
 for i=1,wait do
    for _,v in ipairs(b.enemies)do v.x=920;v.y=230 end
    b:update(1/60)
 end
 assert(b.mode=="battle"and #b.enemies>0,"Empty contact fixture W"..w)
end
function late.single(b,second)
 local e=b.enemies[1]
 for _,x in ipairs(b.enemies)do if x.isBoss then e=x;break end end
 local v=b.enemies[2]
 if second then assert(e~=v and v,"Expected two distinct enemies")end
 b.enemies=second and {e,v}or{e}
 return e,v
end
function late.register(name,fn)
 assert(not suites[name])
 suites[name]=function()
    return withGates(late.flags,function()
       return fn(imprintSeeds())
    end)
 end
end
function late.enemies(x)
 local row=take(x,"kind hp maxhp dmg _baseMaxHP _baseDmg atkPeriod distance isBoss")
 row.elite=copy((x.endlessElite or{}).kinds or{})
 return row
end
function late.stats(b)
 local r={mode=b.mode,wave=b.wave.id,slots=b:getOwnedUnitCount(),bodies=b:getActualUnitCount(),
          roster=#b.rosterUnits,active=#b.allies,followers={},fighters={}}
 for i,x in ipairs(b.rosterUnits)do
    if x.isShadowMinion then
       local q=take(x,"kind shadowTier maxImprintSlots shadowHpRule isBossFollower followerLeavesAtWave")
       q.index=i
       q.base=take(x.shadowBaseStats,"atk hp aspd")
       q.stats=take(x.stats,"atk hp aspd distance")
       q.gift=take(x.imprints[1]or{},"id level")
       q.trait=(x.randomOption or{}).id
       r.followers[#r.followers+1]=q
    end
 end
 for i,x in ipairs(b.allies)do
    r.fighters[i]=take(x,"kind sym isShadowMinion isDecoyDummy isGuardianGolem hp maxhp dmg atkPeriod rosterIndex distance")
 end
 return r
end
function late.station(b,focus,e)
 -- Forced contact is used only for isolated mechanics. No field test
 -- calls this function after its measured wave starts.
 for _,x in ipairs(b.allies)do x.x=x==focus and 440 or 65;x.y=240 end
 if e.hp>0 then e.x=455;e.y=240;e.stunT=3;e.blindT=3 end
end
