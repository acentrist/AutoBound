-- Progress counters are isolated by body. Events, status and damage
-- contexts are synthetic inputs to the installed handlers.
do
local function luck(mode,enabled)
 local opt=enabled and R.rollForId("23",function()return .1 end)or nil
 local b,a=fixture("W","normal",1,nil,nil,opt,true)
 local t={events={},mode=mode,trait=enabled}
 for j=1,30 do b:update(1/60)end
 local r=b.rosterUnits[1] or a
 -- Link active copies to the private roster when the field is in battle.
 if not b.rosterUnits[1]then b.rosterUnits[1]=r;b.rosterUnits[2]=b.allies[2] end
 if mode=="summon"then r.isSummon=true end
 for i=1,12 do
    local e={kind=mode=="other"and "spin"or mode=="blast"and "blast"or "nudge",
       resolved=mode~="miss",newRewardWinningLines=mode=="zero"and{}or mode=="many"and{1,2,3}or{1}}
    local function invoke()
       return U.calculated_luck.onNudgeComplete(b,e)
    end
    local q={i=i}
    invoke()
    q.handled=e._calculatedLuckProcessed
    q.first=(r.randomOption or{}).calculatedLuckStacks
    q.raw=r.calculatedLuckStacks
    q.meta=(b.rosterSpawnMeta[1].randomOption or{}).calculatedLuckStacks
    q.opt=opt and opt.calculatedLuckStacks
    q.trait=r.randomOption and r.randomOption.id
    q.get={R.getCalculatedLuckStacks(r.randomOption or {}),R.getCalculatedLuckProgress(r.randomOption or {})}
    invoke()
    q.second=(r.randomOption or{}).calculatedLuckStacks
    q.saved=b.rosterSpawnMeta[1].calculatedLuckStacks
    q.other=(b.rosterUnits[2].randomOption or{}).calculatedLuckStacks
    t.events[i]=q
 end
 return t
end
local function expTrial(mode,enabled)
 local opt=enabled and R.rollForId("24",function()return .1 end)or nil
 local b,u=fixture("W","normal",1,nil,nil,opt,true)
 for j=1,30 do b:update(1/60)end
 local r=b.rosterUnits[1] or u
 if not b.rosterUnits[1]then b.rosterUnits[1]=r;b.rosterUnits[2]=b.allies[2] end
 local m=Z.combat_experience
 local t={events={},mode=mode,trait=enabled}
 for i=1,31 do
    local e={side="enemy",hp=5,x=300,y=200,alive=true,dying=false,_waveSpawnEnemy=mode~="manual"}
    local ctx={basicAttack=true}
    if mode=="summon"then e.isSummon=true end
    if mode=="tower"then e.isTower=true end
    if mode=="item"then ctx.itemDamage=true end
    if mode=="skill"then ctx.basicAttack=false;ctx.battleSkillDamage=true end
    m.recordDamage(b,e,mode=="safe"and 4 or 5,u,ctx)
    local q={i=i,credited=e._combatExperienceKiller==u}
    e.hp=0
    m.onDeath(b,e)
    q.first=(u.randomOption or{}).combatExperienceKills
    q.raw=u.combatExperienceKills
    q.meta=(b.rosterSpawnMeta[1].randomOption or{}).combatExperienceKills
    q.get={R.getCombatExperienceProgress(u.randomOption or{})}
    m.onDeath(b,e)
    q.counted=e._combatExperienceDeathCounted
    q.second=(u.randomOption or{}).combatExperienceKills
    q.saved=b.rosterSpawnMeta[1].combatExperienceKills
    q.roster=(r.randomOption or{}).combatExperienceKills
    q.other=(b.rosterUnits[2].randomOption or{}).combatExperienceKills
    q.basic=m.basicDamage(b,u,100,{basicAttack=true})
    q.dot=m.basicDamage(b,u,100,{basicAttack=true,dot=true})
    q.skill=m.basicDamage(b,u,100,{battleSkillDamage=true})
    t.events[i]=q
 end
 return t
end
suites.counter_trigger=function()
 local out={}
 local function keep(label,fn,...)
    out[label]=seeded(331,fn,...)
 end
 for _,enabled in ipairs({false,true})do
    for _,mode in ipairs({"nudge","blast","many","summon","miss","zero","other"})do
       keep("23/"..mode.."/"..tostring(enabled),luck,mode,enabled)
    end
    for _,mode in ipairs({"wave","summon","manual","tower","item","skill","safe"})do
       keep("24/"..mode.."/"..tostring(enabled),expTrial,mode,enabled)
    end
 end
 return out
end
-- Concentration has a definition but fails the full-profile live pool test.
-- Supply the ID only in a mock roster to measure the dormant slot rule.
suites.slot_cost=function()
 local out={}
 for bonus=0,3 do
    withGates({getMaxUnitBonus=bonus},function()
       for _,layout in ipairs({"empty","free","heavy","both","opposite"})do
          local cards=({empty={},free={{id="14"}},heavy={{id="32"}},both={{id="14"},{id="32"}},opposite={{id="32"},{id="14"}}})[layout]
          for n=1,10 do
             local b=field(41)
             b.sandboxMode=false
             for i=1,n do
                local opts=i==1 and cards or {}
                b.rosterUnits[i]={sym="W",grade="prism",randomOption=opts[1],randomOptions=opts}
             end
             local h=Z.heavyweight
             local u=b.rosterUnits[1]
             out[bonus.."/"..layout.."/"..n]={bonus=bonus,n=n,layout=layout,actual=b:getActualUnitCount(),
                    owned=b:getOwnedUnitCount(),cost=h.slotCost(u),acquire=h.canAcquire(b,u),
                    room=Q.rosterRoom({event="rank3"},{battlefield=b,roster=b.rosterUnits})}
          end
       end
    end)
 end
 return out
end
end
