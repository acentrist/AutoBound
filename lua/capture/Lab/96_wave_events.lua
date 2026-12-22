-- Separate repeatable wave queries from observations of timed actor updates.
do
suites.core_capacity=function()
 return withCores(function(set)
   local f=module("ui.flow").core_select
   local picked={}
   return seq(0,10,function(i)
     local b,ui=set(picked);ui.battlefield=b
     local n,limit=f.getCapacity(ui,K)
     picked[#picked+1]=("%02d"):format(i+1)
     return {count=#K.getRuntimeActive(),used=n,limit=limit,full=f.isFull(ui,K),button=f.getButtonMode(ui,K,b)}
   end)
 end)
end
suites.sudden_death=function()
  return seq(1,1000,function(w)
    local b=battle(w)
    local now=b:getSuddenDeathWaveInfo(w)
    local nextJ=b:getNextJudgementWaveInfo(w)
    local nextS=b:getNextSuddenDeathWaveInfo(w)
    local record=take(now,"waveId kind skillMul missing hpSum dpsSum totalPwr")
    record.enemies=b:getEnemyListPreviewForWave(w)
    record.nextJ=nextJ and nextJ.waveId
    record.nextS=nextS and nextS.waveId
    return record
  end)
end
suites.wave_ledger=function()
 local o={}
 for _,w in ipairs({1,4,5,10,30,31,40,41,50,99,100,150})do
  local b=battle(w)
  local r={};o[tostring(w)]=r
  r.blank=E.waveProgress(b)
  r.mobs={}
  for i=1,3 do
    local e={x=100,y=50,hp=100*i,maxhp=100*i,_baseMaxHP=100*i,alive=true,side="enemy",kind="Goblin"}
    b.enemies[i]=e
    E.noteSpawn(b,e)
    r.mobs[i]=e.maxhp
  end
  r.count=#b._endlessWaveEnemies
  r.values={}
  for _,info in ipairs({{100,200,300},{1,200,300},{0,200,300},{50,10,300},{1,1,1},{0,0,0},{120,250,380},{-100,100,100}})do
    for i,h in ipairs(info)do b.enemies[i].hp=h end
    local z={p=E.waveProgress(b),x=info}
    b.enemies[1].alive=false;z.dead=E.waveProgress(b);b.enemies[1].alive=true
    b.enemies[1].maxhp=200;z.max=E.waveProgress(b);b.enemies[1].maxhp=100
    r.values[#r.values+1]=z
  end
  r.gold={}
  for _,value in ipairs({0,10,22.8,100,500,-20})do
    b._endlessGold=value
    r.gold[#r.gold+1]={value=value,first=E.takeWaveGold(b),after=b._endlessGold,second=E.takeWaveGold(b)}
  end
  for i,e in ipairs(b.enemies)do e.hp=i==1 and 0 or e.maxhp end
  r.once=E.waveProgress(b)
  E.noteSpawn(b,b.enemies[1])
  r.twice=E.waveProgress(b)
  b.wave.id=w+1;b.endless.wave=w+1
  r.fresh=E.waveProgress(b)
  E.noteSpawn(b,b.enemies[2])
  r.reset=E.waveProgress(b)
  r.newCount=#b._endlessWaveEnemies
 end
 return o
end
suites.wave_results=function()
  local waves={1,10,30,31,35,39,40,41,49,50,60,100,150,1000}
  return map(waves,function(w)
    return map({0,1,10,100,500},function(n)
      local b=battle(w)
      local p={victory=true,coins=n,gold=n,essence=n,waveId=w}
      E.onWaveEnd(b,p)
      local x={payload=p,depth=b.endless.doorDepth}
      if x.depth then
        local _,ui=field(w)
        local offer=E.doorOffer(b,ui)
        x.offerDepth=offer.depth
        x.choices=#offer.doors
        local choice=assert(E.chooseDoor(b,1,ui))
        x.chosenDepth=choice.depth
        x.after=b.endless.doorDepth
        E.onWaveEnd(b,p)
        x.again=b.endless.doorDepth
      end
      return x
    end)
  end)
end
-- At W1 enemies have their HP clamped to one for a short victory trace.
-- In every other sample, stop on the first actual spawn.
suites.wave_entry=function()
 local q={}
 for _,w in ipairs({1,4,5,6,10,15,20,25,30,31,35,40,41,45,50,99,100,150})do
  local b,ui=field(w)
  b:spawn("W",1,{grade="normal"})
  b.rosterSpawnMeta[1].randomOptions={};b.rosterSpawnMeta[1].randomOption=nil
  b:beginBattle(area(),{})
  local r={};q[tostring(w)]=r
  r.trace={}
  local t=0
  local function hooks(watch)
    for _,name in ipairs({"noteSpawn","decorateWave","onEnemyDeath","takeWaveGold","onWaveEnd"})do
       watch(E,name,function(field,item)if #r.trace<20 then r.trace[#r.trace+1]={t=t,k=name,o=type(item)=="table"and item.kind or type(item)}end end)
    end
    watch(b,"endBattle",function(field,item)r.trace[#r.trace+1]={t=t,k="b.endBattle",o=type(item)}end)
  end
  observed(hooks,function()
   for i=1,2100 do
    t=i
    b:update(1/60)
    if #b.enemies>0 and not r.enter then
     r.enter=t;r.clock=b._waveTimeAcc;r.start=#b.enemies
    end
    if w==1 then
      for _,e in ipairs(b.enemies)do e.hp=math.min(1,e.hp) end
    end
    if b.mode~="battle"or(w~=1 and r.enter)then break end
   end
  end)
  r.mode=b.mode
  r.b=take(b,"baseHP _waveTimeAcc _enemySpawned _prevEnemyCount _waveEnemyBreached _endlessGold")
  r.live=#b.enemies
  r.e=take(b.endless,"active wave stage")
  r.ui=take(ui,"coins gold jungsuBalance")
 end
 return q
end
end
