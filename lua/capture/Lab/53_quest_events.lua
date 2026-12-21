-- Bind one real quest at a time and restore the title's module-local state.
local function withQuests(fn)
  local state=copy(Q.exportState())
  local ui,b=Q.runtime.ui,Q.runtime.bf
  assert(not next(state.quests) and not next(state.counts))
  local ok,result=pcall(fn)
  Q.bind(ui,b)
  Q.importState(state)
  if not ok then error(result)end
  return result
end

do
local function bindQuestAt(id,w,machine)
  Q.bind(nil,nil)
  Q.importState({})
  local b,ui=field(w)
  ui._stoneInitialized=true;ui._stoneQuestSeen={[id]=true};ui._ownedStones={0,0,0}
  local q=Q.get(id)
  local stone=({C="OriginStone",B="MileStone",A="BlessingStone",S="ZenithStone"})[q.grade]
  ui._stoneQuests={[stone]=id}
  Q.bind(ui,b)
  local ctx=Q.context(ui,b,{initial=w==1})
  ctx.machine=machine
  Q.assign(q,ctx)
  b.wave.id=w
  return b,ui,q
end
local function questMark(q)
  return take(q,"current completed failed assignedWave deadline")
end

local function questWins()
  local out={}
  local inputs={
    one={won=true,winningLines={2},symbolsByLine={[2]="W"}},
    same={won=true,winningLines={2,3},symbolsByLine={[2]="W",[3]="W"}},
    mixed={won=true,winningLines={1,3},symbolsByLine={[1]="W",[3]="A"}},
    joker={won=true,winningLines={1,3},symbolsByLine={[1]="W",[3]="Joker"}},
    onlyJoker={won=true,winningLines={1},symbolsByLine={"Joker"}},
    nudge={won=true,winningLines={1,2},symbolsByLine={"W","A"},newWinningLines={2},allWinningLinesAfterNudge={1,2}},
    blastMarker={won=true,winningLines={1,2},symbolsByLine={"W","A"},_blast=true},
    newOnly={won=true,winningLines={1,2},symbolsByLine={"W","A"},newWinningLines={2}},
    stoneFlag={won=true,winningLines={1},symbolsByLine={"W"},isStoneSpin=true},
    stonePack={won=true,winningLines={1},symbolsByLine={"W"},stonePack={key="OriginStone"}},
    loss={won=false,winningLines={},symbolsByLine={}},
    six={won=true,winningLines={1,2,3,4,5,6},symbolsByLine={"W","A","M","D","H","S"}}
  }
  for id,def in pairs(Q.byId)do
    if def.event then
      local list={};out[id]=list
      for _,machine in ipairs({"nudge","blast"}) do
        local row={};list[machine]=row
        for name,res in pairs(inputs)do
          local b,ui,q=bindQuestAt(id,1,machine)
          local marks={}
          for n=1,2 do
            Q.onSlotWin(copy(res))
            marks[n]=q.current
          end
          row[name]=marks
        end
        local b,ui,q=bindQuestAt(id,1,machine)
        row.events={}
        for _,k in ipairs({"onSpinUsed","onAbsorb","onShopUsed","onNudgeUsed","onBlastUsed","onAdvancedPromotion","onClutchWin","onRoundStart"}) do
          Q[k]()
          row.events[k]=q.current
        end
      end
    end
  end
  return {quests=out,inputs=inputs}
end

local function rosterMatrix()
  local data={}
  for id,def in pairs(Q.byId)do
    if Q.UNIT_TEST[def.event] then
      local cases={};data[id]=cases
      for _,rank in ipairs({1,2,3})do
        for _,count in ipairs({0,1,2,5})do
          for _,level in ipairs({1,2,3,4,5})do
            local b,ui,q=bindQuestAt(id,1,"nudge")
            local marks={}
            local u={rank=rank,sym="W",grade="prism",absorbLV=30,imprints={}}
            for j=1,count do u.imprints[j]={id=({"brace","poison","blind","chain","majesty"})[j],level=(j==count and level or 1)} end
            b.rosterUnits={}
            for n=1,3 do
              b.rosterUnits[n]=copy(u)
              Q.refreshRoster()
              marks[n]=q.current
            end
            b.rosterUnits={}
            Q.refreshRoster()
            cases[#cases+1]={rank=rank,slots=count,highest=count>0 and level or 0,current=marks,emptyAgain=q.current}
          end
        end
      end
    end
  end
  return data
end

suites.quest_events=function()return withQuests(questWins)end
suites.quest_roster=function()return withQuests(rosterMatrix)end
-- Synthetic end-of-battle contexts. Captured allyRef state is separate from
-- the summary counts passed to onWaveEnd. Keep both under independent control.
local function sampleBattle(b,ui,w,spec)
  b.wave.id=w
  b.allies={};b.rosterUnits={}
  local count=spec.units or 10
  for i=1,count do
    local sym=ordinary[math.max(1,i-4)]
    local a={sym=sym,maxhp=100,hp=spec.hp or 100,rank=i>5 and 2 or 1,absorbLV=spec.even and 2 or 3,
             side="ally",rosterIndex=i,alive=true,dying=false,_battleDamageDealt=(i==(spec.top or 1))and 20 or 0}
    local u={sym=sym,rank=a.rank,grade="normal",absorbLV=a.absorbLV,allyRef=a}
    if spec.synergy then
      local n=0
      for _,owner in ipairs(sortedKeys(module("data.awakening").units))do
        local d=module("data.awakening").units[owner]
        local form={sym=d.sym,rank=3,grade=d.grade,subclassKey=d.key,subclass=d.key,subclassName=d.name}
        local group=F.getForUnit(form)
        if group=="empire" or group=="outlaw"then
          n=n+1
          if n==i then
            for k,v in pairs(form)do u[k]=v;a[k]=v end
            break
          end
        end
      end
    end
    b.allies[i]=a;b.rosterUnits[i]=u
  end
  local ctx=Q.context(ui,b,{})
  ctx.wave=w;ctx.coins=spec.coins or 2000
  if spec.shop then Q.onShopUsed() end
  if spec.nudge then Q.onNudgeUsed() end
  if spec.blast then Q.onBlastUsed() end
  Q.beginBattle(b,ctx)
  for i=1,spec.deaths or 0 do
    local a=b.allies[count-i+1]
    a.hp=0;a.alive=false
    if not spec.silent then Q.onDeath(b,a) end
  end
  local before=take(Q.runtime.start,"units rank1 rank2 evenLV coins familyCount maxSame tiers")
  Q.captureEnd(b)
  local after=take(Q.runtime.ending,"deaths hp survivors recruits top")
  Q.onWaveEnd({waveId=w,victory=not spec.loss,allyDeaths=spec.noticeDeaths or spec.deaths or 0,
               survivors=spec.noticeAlive or (count-(spec.deaths or 0)),rosterCount=count})
  return {wave=w,start=before,ending=after}
end

local function battleCases()
  local out={}
  for id,def in pairs(Q.byId)do
    if def.kind=="streak" or def.kind=="gate" or id=="B20"then
      local cases={};out[id]=cases
      for name,input in pairs({full={},one={units=1},two={units=2},oneLeft={units=3,deaths=2},
                  silent={units=3,deaths=2,silent=true},notice={noticeDeaths=2,noticeAlive=1},
                  lost={loss=true},oneDead={deaths=1},low={hp=49,coins=499,even=true},
                  shop={shop=true},nudge={nudge=true},blast={blast=true},synergy={synergy=true}}) do
        local b,ui,q=bindQuestAt(id,1,"nudge")
        local w=(def.gate=="boss" and 10) or (def.gate=="judgment" and 5) or 1
        local r=sampleBattle(b,ui,w,input)
        r.result=questMark(q)
        cases[name]=r
      end
      if def.kind=="streak" or id=="S01" then
        cases.series={}
        for _,variant in ipairs({"clean","interrupted","repeatedLeader"})do
          local b,ui,q=bindQuestAt(id,1,"nudge")
          local stages={};cases.series[variant]=stages
          for i=1,math.min(9,def.target+2)do
            local w=id=="S01" and (i*10-5) or i
            local input={synergy=def.conditions.synergy~=nil,top=variant=="repeatedLeader" and 1 or (i+4)}
            if i==2 and variant=="interrupted" then input.loss=true end
            sampleBattle(b,ui,w,input)
            stages[i]=questMark(q)
            if q.completed or q.failed then break end
          end
        end
      end
    end
  end
  return out
end
suites.quest_battles=function()return withQuests(battleCases)end

suites.quest_boards=function()
 return withQuests(function()
  local rows={}
  for _,w in ipairs({1,2,5,9,10,11,15,20,25,28,29,30,31,40,41,50,100,150,151})do
    Q.bind(nil,nil);Q.importState({})
    local b,ui=field(w)
    Q.bind(ui,b)
    local t=Q.context(ui,b,{initial=w==1})
    local row=take(t,"wave difficulty finalWave initial machine endless")
    row.cycleEnd=Q.cycleEnd(t)
    row.endlessActive=E.isActive(b)
    row.explicit={}
    local function eligible(context)
      local ids={}
      for id,d in pairs(Q.byId)do
        if Q.isAvailable(d,context)then ids[#ids+1]=id end
      end
      table.sort(ids)
      return ids
    end
    row.available=eligible(t)
    row.dealt=T.initializeRun(ui,b)
    row.quests=copy(ui._stoneQuests or {})
    for _,machine in ipairs({"nudge","blast"})do
      Q.bind(nil,nil);Q.importState({})
      local field2,u=field(w)
      Q.bind(u,field2)
      local options={endless=true,initial=w==1,machine=machine,coins=1000}
      local e=Q.context(u,field2,options)
      local x={wave=e.wave,cycleEnd=Q.cycleEnd(e),unlimited=e.finalWave==math.huge,machine=e.machine,
               available=eligible(e),dealt=T.initializeRun(u,field2,options)}
      x.quests=copy(u._stoneQuests or {})
      row.explicit[machine]=x
    end
    rows[#rows+1]=row
  end
  return rows
 end)
end
-- Contrast passive win dispatch, balance in an explicit context and the
-- public progress signal. A direct progress call tests only its receiver.
suites.quest_balance=function()
 return withQuests(function()
   local out={}
   for _,explicit in ipairs({false,true})do
   for _,w in ipairs({1,41})do
     for _,gold in ipairs({0,1,100,199,200,201,500})do
       local b,ui,q=bindQuestAt("C19",w,"nudge")
       local ctx=Q.context(ui,b,{initial=w==1,endless=true,coins=gold,machine="nudge"})
       ctx.wave=w
       Q.assign(q,ctx)
       local row={wave=w,gold=gold,coins=ctx.coins,before=questMark(q),explicit=explicit}
       -- Run a separate counterfactual with explicit inputs for nested
       -- context queries on this private object only. Preserve the baseline.
       local original=Q.context
       if explicit then
         Q.context=function(u,field,options)
           if u==ui and field==b and options==nil then
             local result=original(u,field,{endless=true,coins=gold,machine="nudge"})
             result.wave=w
             return result
           end
           return original(u,field,options)
         end
       end
       local ok,err=pcall(function()
       ui.coins=gold;ui.gold=gold
       Q.onSpinUsed(1,gold)
       Q.onSlotWin({won=true,checked=true,symbol="W",winningLines={1},symbolsByLine={"W"},coins=gold,gold=gold})
       row.slot=questMark(q)
       Q.beginBattle(b,ctx)
       Q.captureEnd(b)
       Q.onWaveEnd({waveId=w,victory=true,coins=gold})
       row.ending=questMark(q)
       Q.progress("poorwin",1)
       row.signal=questMark(q)
       end)
       Q.context=original
       if not ok then error(err)end
       out[#out+1]=row
     end
   end
   end
   return out
 end)
end

-- Scan explicit Endless contexts on an empty roster. Compress adjacent waves
-- with identical available sets into inclusive ranges for each quest.
suites.quest_windows=function()
 return withQuests(function()
   local out={}
   for _,machine in ipairs({"nudge","blast"})do
     local x={};out[machine]=x
     for id in pairs(Q.byId)do x[id]={} end
     for w=1,1000 do
       Q.bind(nil,nil);Q.importState({})
       local b,ui=field(w)
       Q.bind(ui,b)
       local ctx=Q.context(ui,b,{initial=w==1,endless=true,coins=1000,machine=machine})
       assert(ctx.wave==w and ctx.endless and ctx.machine==machine)
       for id,q in pairs(Q.byId)do
         local t=x[id]
         if Q.isAvailable(q,ctx)then
           if #t>0 and t[#t][2]==w-1 then t[#t][2]=w else t[#t+1]={w,w} end
         end
       end
     end
   end
   return out
 end)
end
end
