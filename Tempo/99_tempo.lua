-- Fixed supplied encounter for speed, timing and outcome comparisons.
-- No trial in this suite starts a campaign or qualifies as a W1 clear.
do
local function trial(mode,rate)
   return Journey.profile("nudge","full",function(create)
      local s
      local function build()
         s=create({map=42})
         local plan=late.lean()
         for i=2,8 do plan[i]={"A03","blind",{"earthquake",1}}end
         local log={}
         late.train(s,log,plan)
         return {roster=Journey.roster(s),supply=log.supply,gear=log.gear,
            map=s.b.endless.seed,held=log.held,capacity=log.limit}
      end
      local start=seeded(217,build)
      local function fight()
         return seeded(217,late.drive,s,Tempo.wave,Tempo.limit,true)
      end
      local function timed()return Tempo.timed(s,mode,rate,fight)end
      local r
      if mode=="profile"then r=Tempo.sample(timed)else r=timed()end
      r.start=start
      return r
   end)
end
suites={tempo=function()
   local result=Tempo.info()
   result.runs={}
   for spec in Tempo.spec:gmatch("[^,]+")do
      local mode,rate=spec:match("^(%a+):([%d%.]+)$")
      rate=assert(tonumber(rate))
      assert(rate>=1 and rate<=100 and (mode=="get"or mode=="step"or (mode=="profile"or mode=="jit")and rate==1
             or mode=="native"and (rate==1 or rate==2 or rate==3)))
      status(("tempo W%d %s"):format(Tempo.wave,spec))
      local r=trial(mode,rate)
      result.runs[#result.runs+1]=r
      status(("tempo %s ticks=%d reads=%d+%d elapsed=%.3f wall=%.3f"):format(
         spec,r.ticks,r.reads,r.privateReads,(r.battle.result or{}).duration or r.battle.elapsed or 0,r.wall))
   end
   return result
end}
end
