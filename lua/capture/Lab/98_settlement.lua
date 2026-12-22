-- Hold the core inventory fixed. Set the starting golden cell just before
-- startSpin, then follow the installed callbacks to the final roster.
do
local function trial(build,code,cell,flavor,n)
 local s=build({from=41, map=44})
 local slot,b=s.slot,s.b
 for _,k in ipairs({"07","23","29"})do K.select(copy(K.getById(k)),b)end
 for j=1,4 do prepare(spinContext(41,j==1,true,false))end
 if n==2 then assert(K.setX2Armed(true,spinFixture(slot,s.ui,41,1)))end
 local seen={code=code,cell=cell,flavor=flavor,count=n,log={}}
 local function position(v)
    if v and v.row and v.col then return (v.row-1)*3+v.col end
 end
 local start=slot.startSpin
 slot.startSpin=function(self,...)
    local m=self._coreSpinMods
    forceGrid(m,code)
    seen.cycle=m.goldenCell~=nil;seen.source=position(m.goldenCell)
    m.goldenCell={row=math.ceil(cell/3),col=(cell-1)%3+1}
    seen.max=m.goldenMaxGrade
    return start(self,...)
 end
 local function scan(set)
   for _,key in ipairs({"applyPostEvaluate","applyWinPostEvaluate"})do
      local original=K[key]
      set(K,key,function(t,c,...)
         local function pos()
            return {input=position(c.goldenCell),out=position(t.goldenCell),slot=position(slot._coreSpinMods.goldenCell)}
         end
         local item={before=pos()};seen[key]=item
         local function capture(...)item.after=pos();return ... end
         return capture(original(t,c,...))
      end)
   end
 end
 substituted(scan,function()
   assert(s.start(false))
   slot.startSpin=start
   for i=1,35 do slot:update(.1)end
 end)
 seen.chosen=position(slot._coreSpinMods.goldenCell)
 assert(slot.result.checked)
 local function attach(set)
    for _,p in ipairs({{K,"upgradeGoldenLeverGrade"},{K,"goldenLeverClaim"},{K.joker_grin,"chooseGrade"},
            {K.joker_grin,"claim"},{L.grade,"noteSpawn"},{b,"spawn"}})do
       local obj,key=p[1],p[2]
       local original=obj[key]
       local function values(...)
          local out={}
          for i=1,select("#",...)do
             local v=select(i,...)
             if type(v)=="string"and #v<25 then out[i]=v
             elseif type(v)=="table"then out[i]=take(v,"grade gradeChance specialJackpot5th noGradePity luckyJokerGrin")
             else out[i]=argLabel(v,{})end
          end
          return out
       end
       set(obj,key,function(...)
          local e={name=key,args=values(...)}
          if key=="noteSpawn"or key=="chooseGrade"then e.pity=copy(L.grade.getState())end
          seen.log[#seen.log+1]=e
          local function finish(...)
             e.out=values(...)
             return ...
          end
          return finish(original(...))
       end)
    end
 end
 if flavor=="pity"then L.grade.importState({unitsSinceRare=200,unitsSinceLegendary=1000})end
 seen.before=copy(L.grade.getState())
 seen.award=substituted(attach,s.drain)
 seen.after=copy(L.grade.getState())
 return seen
end
suites.golden_delivery=function()
 return Journey.profile("nudge","full",function(build)
   local out={}
   for _,code in ipairs({"WJWAMDHAS","WJWWWWWWW","JJJAMDHAS","WWJJJAWWJ",
                         "JJJJJJJJJ","WWWWWWWWW","WJJJJJJJJ","WWWWWWWWJ","JJJJJJJJW","AHSWMDWAS"})do
     for _,n in ipairs({1,2})do
       for _,flavor in ipairs({"base","pity"})do
         for _,cell in ipairs({1,2,3,4,5,6,7,8,9})do
           out[code.."/"..n.."/"..flavor.."/"..cell.."/223"]=seeded(223,trial,build,code,cell,flavor,n)
         end
       end
     end
   end
   for i=1,64 do
      local seed=2039+i*2
      local code=i<=48 and "WJWAMDHAS"or "WJWWWWWWW"
      local cell=1+(i%2)
      out[code.."/2/base/"..cell.."/"..seed]=seeded(seed,trial,build,code,cell,"base",2)
   end
   return out
 end)
end
end

-- Preset test times only. Retain the three values settled at each stop
-- and the small set of reserved cells, not the rest of the rolling strip.
do
local function stopTrial(set,kind,when)
 set(kind=="assisted"and{"26","15","19"}or{"26"})
 local slot,_,ui=labSlot()
 assert(K.hammer_fate.setArmed(true,41))
 absorbCore("W")
 local mods=K.prepareSpin(spinFixture(slot,ui,41,1))
 slot._coreSpinMods=mods
 local rec={kind=kind,stops={},fixed={},start=gridString(slot.grid)}
 for _,p in ipairs(mods.forceCells)do rec.fixed[#rec.fixed+1]={3*(p.row-1)+p.col,p.symbol}end
 for _,p in ipairs(mods.forceJokerCells)do rec.fixed[#rec.fixed+1]={3*(p.row-1)+p.col,"J"}end
 slot:startSpin()
 rec.pending=gridString(slot.pendingGrid)
 local function reserved(m)
    local out={}
    for i in pairs(m.hammerKeep or{})do
       out[tostring(i)]=m.strip[i]:sub(1,1)
    end
    return out
 end
 for j=1,3 do
    local m=slot.reels[j]
    rec.stops[j]={keep=reserved(m),period=m.stripLen,accel=m.accelTime,speed=m.vmax}
 end
 for tick=0,math.max(unpack(when))do
    if tick>0 then slot:update(1/60)end
    for j=1,3 do
       if tick==when[j]then
          local v=rec.stops[j]
          local m=slot.reels[j]
          v.at=tick;v.position=m.pos;v.phase=m.state;v.still=reserved(m)
          v.valid=not not slot:canHammerFateStop(j)
          v.ok=not not slot:requestHammerFateStop(j)
          v.shift=m.targetShift;v.stop=m.stopIndex
          v.settled=""
          for p=0,2 do v.settled=v.settled..m.strip[(v.stop-1+p)%m.stripLen+1]:sub(1,1)end
          v.already=not not slot:requestHammerFateStop(j)
       end
    end
 end
 for i=1,100 do slot:update(1/60)end
 rec.grid=gridString(slot.grid);rec.done=slot.result.checked
 K.finishSpinModifiers()
 return rec
end
suites.hammer_time=function()
 return withCores(function(set)
   local out={}
   for _,kind in ipairs({"plain","assisted"})do
     for _,seed in ipairs({25,85,137,197,263,331,457,503,611,719,821,947,1103,1259,1471,1597})do
       for _,t in ipairs({0,1,2,4,7,8,9,10,18,25,33,40,47,55,63,70,78,85,100,170,250,490,501,"left","right","early","aligned","late"})do
          local dates=t=="left"and{30,85,180}or t=="right"and{180,85,30}
            or t=="aligned"and{18,18,25}or t=="early"and{10,10,18}
            or t=="late"and{25,25,33}or{t,t,t}
          out[table.concat({kind,seed,t},"/")]=seeded(seed,stopTrial,set,kind,dates)
       end
     end
   end
   return out
 end)
end
end
