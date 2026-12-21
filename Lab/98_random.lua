-- Hold the six ordinary symbols and all movable inputs constant. Each pair
-- receives a fresh instance of the same private generator before spin prep.
do
local pool={"04","07","12","13","14","15","19","22"}
local function one(ctx,slot,target,ban,panel)
 if ban then assert(K.selectBanStampSymbol(ban,ctx))end
 assert(K.selectOldCrownSymbol(target,ctx))
 absorbCore(target)
 assert(K.setX2Armed(true,ctx))
 local price=K.getX2ExtraCost(ctx)
 assert(price==200 and K.markX2BetPaid(ctx,price))
 local m=K.prepareSpin(ctx)
 if not panel.weights then
    panel.weights=copy(C.slot.symbolWeights)
    panel.joker=m.jokerChance
    panel.multiplier=m.rewardMul
 end
 assert(m.bannedSymbol==ban and #m.forceCells==3 and #m.forceJokerCells==2)
 local pos={}
 for _,c in ipairs(m.forceCells)do
    assert(c.symbol==target)
    pos[#pos+1]=3*(c.row-1)+c.col
 end
 for _,c in ipairs(m.forceJokerCells)do pos[#pos+1]=3*(c.row-1)+c.col end
 slot._coreSpinMods=m
 slot.spin.active=false
 slot:startSpin()
 local code=gridString(slot.pendingGrid)
 K.finishSpinModifiers()
 return {code=code,pos=table.concat(pos)}
end
suites.draw_pairs=function()
 return machineTrials(function(machine,set)
   local out={}
   if machine~="nudge"then return out end
   for _,target in ipairs(ordinary)do
     for _,skip in ipairs(ordinary)do
       local key=target.."/"..(skip==target and "-"or skip)
       local ban
       if skip~=target then ban=skip end
       local panel={rows={},target=target,ban=ban}
       out[key]=panel
       status("inputs "..key)
       for i=1,4096 do
          local slot=labSlot()
          local b,ui=set(pool)
          for index=1,5 do
             local c=spinContext(40,index==1,true,false)
             c.spinIndexInWave=index
             prepare(c)
          end
          K.onBattleStart({waveId=40,remainingBaseSpins=1,gold=0})
          K.onBattleEnd({waveId=40,victory=true})
          slot.grid=board("WASMDHAWM")
          local ctx=spinFixture(slot,ui,41,1)
          local result=seeded(307209+131*i,one,ctx,slot,target,ban,panel)
          panel.rows[i]={result.code,result.pos,result.randomCalls}
       end
     end
   end
   return out
 end).nudge
end
end

-- Short private counterfactuals. Use the public Lua and LÖVE draw
-- functions separately. The probe never inspects a future live run.
do
local pool={"04","07","12","13","14","15","19","22"}
local function fork(build,opt)
 local q={calls={},code=opt.kind,trace={}}
 local s=build({map=opt.kind=="map"and 17 or 44,from=41})
 local b,slot=s.b,s.slot
 K.importState({})
 for _,id in ipairs(pool)do K.select(copy(K.getById(id)),b)end
 assert(#K.getRuntimeActive()==8)
 for i=1,5 do
    local ctx=spinContext(40,i==1,true,false)
    ctx.spinIndexInWave=i
    prepare(ctx)
 end
 K.onBattleStart({waveId=40,remainingBaseSpins=1,gold=0})
 K.onBattleEnd({waveId=40,victory=true})
 slot.grid=board("WASMDHAWM")
 s.env.coins=500
 b:spawn("W",1,{grade="rare"})
 for _,sym in ipairs(ordinary)do b:spawn(sym,1,{grade="normal"})end
 for _,meta in pairs(b.rosterSpawnMeta)do meta.randomOption=nil;meta.randomOptions={}end
 for i=1,12 do s.tick(1/60)end
 local actor=assert(b.rosterUnits[1],"Missing actor")
 local victim
 for i,u in ipairs(b.rosterUnits)do if i>1 and u.sym==opt.target then victim=u end end
 assert(victim and not s.b.gameOver,"Missing donor "..opt.target.." count "..#b.rosterUnits)
 local action={}
 local phase="start"
 local function controlled(set)
    local function source(name,seed,skip)
       local gen=love.math.newRandomGenerator(seed)
       for i=1,skip do gen:random()end
       return function(...)
          local v=q.calls[phase]or{m=0,l=0}
          q.calls[phase]=v
          v[name]=v[name]+1
          local x=gen:random(...)
          if opt.seed<=201039+73*4 and (phase~="pay"and phase~="reveal"or #q.trace<100)and #q.trace<260 then
             q.trace[#q.trace+1]={name,phase,x,...}
          end
          return x
       end
    end
    set(math,"random",source("m",opt.seed+23,opt.kind=="skipM"and 1 or 0))
    set(love.math,"random",source("l",opt.seed,opt.kind=="skipL"and 1 or 0))
 end
 local function check()
    local ctx=spinFixture(slot,s.ui,41,1)
    local function crown()
       phase="crown";assert(K.selectOldCrownSymbol(opt.target,ctx))
    end
    local function ban()
       if opt.ban then phase="ban";assert(K.selectBanStampSymbol(opt.ban,ctx))end
    end
    local function absorb()
       phase="transfer"
       s.phase="draw1"
       Journey.consume(s,{},actor,victim,action)
       q.seal=action[1].sealAfter
       q.recipient=action[1].before and action[1].before.symbol
    end
    local function double()
       if opt.kind=="single"then return end
       phase="arm";assert(K.setX2Armed(true,ctx))
    end
    phase="wait"
    for tick=1,opt.delay or 0 do s.tick(1/60);s.update(1/60) end
    if opt.kind=="reverse"then double();ban();crown();absorb()
    else absorb();crown();ban();double()end
    phase="before"
    s.update(1/60)
    q.before=s.env.coins
    q.paidSpins=s.env.paidSpinsInWave
    q.eligibility={}
    for _,id in ipairs({"12","04","07"})do q.eligibility[id]=s.env.isManualCoreUsable(K.getById(id),K)end
    local generate=slot.buildResultGrid
    slot.buildResultGrid=function(self,...)
       phase="draw"
       local g=generate(self,...)
       q.generator=gridString(g)
       phase="layout"
       return g
    end
    phase="prepare"
    assert(s.start(false),"start")
    slot.buildResultGrid=generate
    local m=slot._coreSpinMods
    q.fix={}
    for _,v in ipairs(m.forceCells)do q.fix[#q.fix+1]=3*(v.row-1)+v.col end
    for _,v in ipairs(m.forceJokerCells)do q.fix[#q.fix+1]=3*(v.row-1)+v.col end
    q.j=m.jokerChance;q.x=m.rewardMul;q.ban=m.bannedSymbol
    q.target=opt.target
    q.cost=s.env.coins
    q.pending=gridString(slot.pendingGrid)
    phase="reveal"
    for i=1,35 do slot:update(.1)end
    q.after=s.env.coins
    assert(slot.result.checked)
    q.grid=gridString(slot.grid)
    q.post=Journey.seal()
    phase="pay"
    local r=s.drain()
    q.prisms=0;q.guarantees=0;q.total=#r.members
    for _,v in ipairs(r.members)do
       q.prisms=q.prisms+(v.grade=="prism" and 1 or 0)
       q.guarantees=q.guarantees+(v.forcedStep and 1 or 0)
    end
 end
 substituted(controlled,check)
 return q
end
-- A prospective prediction experiment for one synthetic, fully specified
-- W41 opener. Both generators start from the same *private* input label.
-- The prediction is committed before building the detached input field.
do
local model={}
local arms={"immediate","timed","flexible","challenge"}
local delays={0,1,4}
local function weights()
   for _,target in ipairs(ordinary)do
      local row={};model[target]=row
      for _,skip in ipairs(ordinary)do
         local map={}
         local p=C.slot.symbolWeights[target]
         local total=0
         for _,id in ipairs(ordinary)do
            local value=C.slot.symbolWeights[id]
            if id==target then value=value+.05
            elseif id==skip then value=0
            else value=value*(1-p-.05)/(1-p)end
            total=total+value
            map[#map+1]=total
         end
         for i=1,6 do map[i]=map[i]/total end
         row[skip]=map
      end
   end
end
local function marks(values,index)
   local function integer(k)
      index=index+1
      return 1+math.floor(values[index]*k)
   end
   local function deal()
      local row=integer(3)
      local cell=3*(row-1)+integer(3)
      local list={1,2,3,4,5,6,7,8,9}
      for i=9,2,-1 do
         local j=integer(i)
         list[i],list[j]=list[j],list[i]
      end
      return cell,list
   end
   local j1,a=deal()
   local j2,b=deal()
   local busy={}
   local function fill(pos)
      if busy[pos]then
         for _,j in ipairs(b)do if not busy[j]then pos=j;break end end
      end
      assert(not busy[pos])
      busy[pos]=true
      return pos
   end
   local fix={}
   fix[4]=fill(j1);fix[5]=fill(j2)
   for i=1,3 do fix[i]=fill(a[i])end
   return fix
end
local function guess(x,offset,fix,dt,target,ban)
   local limits=model[target][ban]
   local i=offset+20
   local cells={}
   for n=1,9 do
      i=i+1
      if x[i]<.035 then cells[n]="J"
      else
         i=i+1
         for j,id in ipairs(ordinary)do
            if x[i]<limits[j]then cells[n]=id;break end
         end
      end
   end
   local generated=table.concat(cells)
   for j,k in ipairs(fix)do cells[k]=j<=3 and target or "J"end
   local code=table.concat(cells)
   local bad=code:gsub("J",""):gsub(target,"")
   return {target=target,ban=ban~=target and ban or nil,offset=offset,fix=fix,dt=dt,
           generated=generated,pending=code,hit=bad==""}
end
local function predict(seed,i)
   local g=love.math.newRandomGenerator(seed)
   local row={seed=seed,values={},plans={}}
   -- Seven blocks of at most eleven draws, twenty for the two sets of
   -- forced cells and up to eighteen for the ordinary and wild rolls.
   for n=1,115 do row.values[n]=g:random()end
   local at=0
   local choice=row.plans
   local challenge=(i-1)%108
   for n=1,7 do
      at=at+7+2*math.floor(row.values[at+1]*3)
      if n>=5 then
         local fix=marks(row.values,at)
         local dt=delays[n-4]
         for j,id in ipairs(ordinary)do
            for k,skip in ipairs(ordinary)do
               local test=guess(row.values,at,fix,dt,id,skip)
               if id=="W"and skip=="A"then
                  if dt==0 then choice.immediate=test end
                  if test.hit and not choice.timed then choice.timed=test end
               end
               if test.hit and not choice.flexible then choice.flexible=test end
               if (n-5)*36+(j-1)*6+k-1==challenge then choice.challenge=test end
            end
         end
      end
   end
   choice.timed=choice.timed or choice.immediate
   choice.flexible=choice.flexible or choice.immediate
   return row
end
suites.forecast=function()
 return Journey.profile("nudge","full",function(build)
    weights()
    local results={}
    for i=1,4096 do
       if (i-1)%256==0 then status("forecast "..i)end
       local row=predict(2400613+251*i,i)
       results[i]=row
       row.actual={}
       for _,arm in ipairs(arms)do
          local d=row.plans[arm]
          local opt={kind=arm,target=d.target,ban=d.ban,seed=row.seed,delay=d.dt}
          local t=seeded(2014,fork,build,opt)
          row.actual[arm]=take(t,"target ban seal x cost fix generator pending grid after total prisms guarantees paidSpins eligibility")
          row.actual[arm].prefix=(t.calls.wait and t.calls.wait.l or 0)+(t.calls.transfer and t.calls.transfer.l or 0)
          row.actual[arm].preparation=t.calls.prepare and t.calls.prepare.l
       end
    end
    return results
 end)
end
end

suites.draw_repeat=function()
 return Journey.profile("nudge","full",function(build)
    local out={}
    local methods={}
    for _,k in ipairs({"getRandomSeed","setRandomSeed","getRandomState","setRandomState"})do methods[k]=type(love.math[k])end
    out.methods=methods
    for i=1,24 do
       for _,kind in ipairs({"start","repeat","reverse","single","pause","long","skipM","skipL","map","heavy","light","base","alt"})do
          local opt={kind=kind,target=kind=="alt"and"A"or"W",ban=({heavy="S",light="D",alt="W"})[kind]or"A",
                     delay=({pause=1,long=60})[kind],seed=201039+73*i}
          if kind=="base"then opt.ban=nil end
          out[i.."/"..kind]=seeded(2014,fork,build,opt)
       end
    end
    return out
 end)
end

-- Use the same independent initial generator states in each delay arm.
suites.phase_draw=function()
 return Journey.profile("nudge","full",function(build)
   local out={}
   for _,dt in ipairs({0,1,2,60})do
      local panel={}
      out[tostring(dt)]=panel
      for i=1,4096 do
         if (i-1)%512==0 then status("phase "..dt.." "..i)end
         local opt={kind="start",target="W",ban="A",delay=dt,seed=1000159+199*i}
         local r=seeded(2014,fork,build,opt)
         local calls=0
         for _,label in ipairs({"wait","transfer","before","crown","ban","arm"})do
            if r.calls[label]then calls=calls+r.calls[label].l end
         end
         panel[i]={r.grid,r.guarantees,r.prisms,r.total,calls,r.cost,r.pending}
      end
   end
   return out
 end)
end
end
