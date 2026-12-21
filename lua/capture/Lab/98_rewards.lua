-- A preparation test for every eight-slot subset in the direct W41
-- comparison. The counters advance over earlier waves of at most six
-- preparations. Target choice, donor and X2 payment are supplied.
do
local function index(cell)
   if cell and cell.row and cell.col then return 3*(cell.row-1)+cell.col end
end
local function check(set,ids,n)
   local owned={}
   for _,id in ipairs(ids)do owned[id]=true end
   local b,ui=set(ids)
   assert(#K.getRuntimeActive()==8)
   local slot=labSlot()
   local prior=n
   while prior>0 do
      local w=41-math.ceil(prior/6)
      local spins=(prior-1)%6+1
      for i=1,spins do
         local c=spinContext(w,i==1,true,false)
         c.spinIndexInWave=i
         K.prepareSpin(c);K.finishSpinModifiers()
      end
      K.onBattleStart({waveId=w,remainingBaseSpins=6-spins,gold=0})
      K.onBattleEnd({waveId=w,victory=true})
      prior=prior-spins
   end
   slot.grid=board("WASMDHAWM")
   local ctx=spinFixture(slot,ui,41,1)
   if owned["12"]then assert(K.selectOldCrownSymbol("W",ctx))end
   if owned["04"]then assert(K.selectBanStampSymbol("A",ctx))end
   absorbCore("W")
   assert(K.setX2Armed(true,ctx))
   local price=K.getX2ExtraCost(ctx)
   assert(K.markX2BetPaid(ctx,price))
   local m=K.prepareSpin(ctx)
   local r={prior=n,price=price,ban=m.bannedSymbol,weights=copy(C.slot.symbolWeights),
        joker=m.jokerChance,reward=m.rewardMul,gold=index(m.goldenCell),limit=m.goldenMaxGrade,
        clover=index(K.four_leaf_clover.getCell(41))}
   local pattern={".",".",".",".",".",".",".",".","."}
   for _,cell in ipairs(m.forceCells)do
      local k=index(cell);assert(pattern[k]==".");pattern[k]=cell.symbol
   end
   for _,cell in ipairs(m.forceJokerCells)do
      local k=index(cell);assert(pattern[k]==".");pattern[k]="J"
   end
   r.fixed=table.concat(pattern)
   slot._coreSpinMods=m;slot.spin.active=false;slot:startSpin()
   r.grid=gridString(slot.pendingGrid)
   r.actual=index(m.goldenCell)
   K.finishSpinModifiers()
   return r
end
suites.jackpot_setup=function()
 return machineTrials(function(machine,set)
   local choices={"04","12","13","14","19","20","22","23","27","29","30","39"}
   local ids={"07","15"}
   local out={}
   local nextSeed=2093
   local function choose(j)
      if #ids==8 then
         local order=copy(ids);table.sort(order)
         for _,phase in ipairs({{"fresh",0},{"note",5},{"gold",4},{"both",29}})do
            local key=table.concat(order,"+").."/"..phase[1]
            out[key]=seeded(nextSeed,check,set,order,phase[2])
            nextSeed=nextSeed+2
         end
         return
      end
      for i=j,#choices-(8-#ids)+1 do
         ids[#ids+1]=choices[i]
         choose(i+1)
         ids[#ids]=nil
      end
   end
   if machine=="nudge"then choose(1)end
   return out
 end).nudge
end
end

-- Compare line grants with post-evaluation extras on complete Joker masks.
do
local function one(build,code,kind,n)
 local s=build({from=41,map=44})
 local slot,b=s.slot,s.b
 local ids=kind=="reference"and{"07","22"}or kind=="plain"and{"07"}or{"07","20","22","23","29","30"}
 for _,k in ipairs(ids)do K.select(copy(K.getById(k)),b)end
 for j=1,4 do prepare(spinContext(40,j==1,true,false))end
 if n==2 then assert(K.setX2Armed(true,spinFixture(slot,s.ui,41,1)))end
 local r={code=code,ids=ids,n=n,kind=kind,records={}}
 local function cell(p)
   if p and p.col and p.row then return p.col+(p.row-1)*3 end
 end
 local start=slot.startSpin
 slot.startSpin=function(self,...)
    local m=self._coreSpinMods
    r.gold=cell(m.goldenCell)
    r.clover=cell(K.four_leaf_clover.getCell(41))
    forceGrid(m,code)
    return start(self,...)
 end
 assert(s.start(false))
 slot.startSpin=start
 for i=1,35 do slot:update(.1) end
 r.actual=cell(slot._coreSpinMods.goldenCell)
 r.cloverAfter=cell(K.four_leaf_clover.getCell(41))
 assert(slot.result.checked)
 if kind=="pity"then L.grade.importState({unitsSinceRare=200,unitsSinceLegendary=1000})end
 local function attach(watch)
   local step=0
   local case={}
   watch(K,"goldenLeverClaim",function(_,line)
      step=step+1;case={step=step,line=line}
   end)
   watch(K,"upgradeGoldenLeverGrade",function(grade)case.upgrade=grade end)
   watch(K.joker_grin,"chooseGrade",function(a,p,b,q)case.grin={a,b} end)
   watch(L.grade,"noteSpawn",function(g)
     case.note=g
     local state=L.grade.getState()
     case.rare=state.unitsSinceRare;case.legend=state.unitsSinceLegendary
     r.records[#r.records+1]=case
     case={step=step}
   end)
 end
 local award=observed(attach,s.drain)
 assert(award.award)
 r.extras=award.extras
 r.award=award.code
 r.bodies=#award.members
 for j,v in ipairs(award.members)do
    local record=r.records[j]or{}
    r.records[j]=record
    record.sym=v.symbol;record.force=v.forcedStep;record.grade=v.grade
 end
 r.after=copy(L.grade.getState())
 return r
end
suites.windfall=function()
 return Journey.profile("nudge","full",function(build)
   local out={}
   for mask=0,511 do
      local code=""
      for p=0,8 do code=code..(math.floor(mask/2^p)%2==0 and"W"or"J")end
      for _,kind in ipairs({"full","reference","pity","plain"})do
         if kind=="full"or mask%13==0 or mask==511 or mask==2 then
           for _,n in ipairs(kind=="full"and{1,2}or{2})do
              local key=code.."/"..kind.."/"..n
              out[key]=seeded(1957+mask*2,one,build,code,kind,n)
           end
         end
      end
   end
   return out
 end)
end
end
