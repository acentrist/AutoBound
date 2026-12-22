-- The active Stage 1 context matters. Numeric input alone often returns defaults.
suites.waves=function()
  return seq(1,1000,function(w)
    local b=battle(w)
    assert(E.isActive(b),"Synthetic Endless context was rejected")
    local strength,hp,atk=E.strengthAt(b,w)
    local enemyHp,enemyAtk=E.enemyScale(b)
    local previewHp,previewDamage,previewSpeed,previewExtra=b:getWaveThreatPreview(w)
    local lanes={}
    for i,e in ipairs(b:getEnemyLanePreviewForWave(w)) do
      lanes[i]=assert(e.kind)
    end
    return {
      wave=w,source=E.tableWave(b,w),depth=E.depthOf(w),door=E.isDoorWave(w),
      gatekeeper=E.isGatekeeperWave(w),bossStep=E.bossStepAt(w),eliteCount=E.eliteCount(w),
      eliteKinds=E.kindsPerElite(w),bossWeight=E.bossWeight(b,w),weight=E.weightAt(1,w),
      tribes=E.waveTribes(b,w),strength=strength,strengthHp=hp,strengthAttack=atk,
      enemyHp=enemyHp,enemyAttack=enemyAtk,poison=E.poisonScale(b),
      originite=E.gateOriginite(b,w),originiteBonus=E.originiteBonus(b,w),
      observation={preview={hp=previewHp,damage=previewDamage,speed=previewSpeed,extra=previewExtra},
                   lane=lanes,enemyList=b:getEnemyListPreviewForWave(w)}
    }
  end)
end
suites.depths=function()
  return seq(0,100,function(d)
    local lo,hi=E.depthWaves(d)
    local b=battle(40+10*d)
    local body,gear=E.depthTribes(b,d)
    return {depth=d,first=lo,last=hi,body=body,gear=gear,gold=E.doorGold(d),
            essence=E.doorEssence(d),picks=E.doorPicks(d),ease=E.easeAt(d)}
  end)
end
suites.enemies=function()
  local b=field(1)
  local result={}
  for _,kind in ipairs(b:getSandboxEnemyKinds()) do
    local scene=field(1)
    assert(scene:beginBattle(area(),{sandbox=true}))
    assert(scene:sandboxSpawnEnemy(kind,{}),"Rejected enemy "..kind)
    local e=assert(scene.enemies[1])
    local data=take(e,"kind skin hp maxhp dmg atkPeriod atkTicks distance speed power isBoss boss _baseAtkPeriod _baseMaxHP _baseDmg _aspdMul")
    data.powerPreview=b:getEnemyPowerPreviewForKind(kind)
    data.powerDetail=select(3,b:getEnemyPowerBreakdownForKind(kind))
    result[kind]=data
  end
  return result
end
suites.endless_samples=function()
  local data={}
  for _,w in ipairs({1,10,20,25,30,31,39,40,41,45,50,59,60,61,70,80,81,90,91,99,100,101,120,121,130,131,149,150,151,160,161,190,200,220,250,300,350,400,500,750,1000}) do
    local b=field(w)
    addUnit(b,"W",1,b:getSandboxClassOptions("W",1)[1])
    assert(b:beginBattle(area(),{}))
    local ticks=0
    repeat b:update(1/60); ticks=ticks+1 until (ticks>=30 and #b.enemies>0) or ticks>=240
    local row={wave=w,enemies={},waveId=b.wave.id}
    row.ticks=ticks
    row.judgement=b.judgeTransition~=nil
    row.suddenDeath=b.suddenDeathWave==true
    for _,e in ipairs(b.enemies) do
      local unit=take(e,"kind skin maxhp dmg atkTicks atkPeriod speed distance isBoss boss power _baseAtkPeriod _baseMaxHP _baseDmg _aspdMul")
      unit.endlessBoss=copy(e.endlessBoss)
      unit.endlessTribes=copy(e.endlessTribes)
      unit.endlessDepth=e.endlessDepth
      if e.endlessElite then
        unit.endlessElite=copy(take(e.endlessElite,"kinds set boss scale chargeSpeed"))
      end
      row.enemies[#row.enemies+1]=unit
    end
    data[#data+1]=row
  end
  return data
end
