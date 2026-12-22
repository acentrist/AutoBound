-- Evaluate conditions on fresh quest copies, without binding the live HUD.
local function questInput(w,machine)
  return {wave=w,endless=true,machine=machine,finalWave=30,roster={},difficulty=3,
          initial=w==1,coins=1000,essence=20}
end
local function matchQuest(d,setup)
  local features={units=8,rank1=4,rank2=4,coins=5000,familyCount=6,maxSame=5,
                  evenLV=0,tiers={2,2,2}}
  local ending={deaths=0,hp=1,top="W",recruits=4}
  local uses={shop=0,blast=0,nudge=0}
  if setup then setup(features,ending,uses) end
  return Q.matches(copy(d),features,ending,uses,{counts=uses}) and true or false
end
suites.quest_matrix=function()
  local data={}
  for id,source in pairs(Q.byId) do
    local row={};data[id]=row
    for _,machine in ipairs({"blast","nudge"}) do
      local d=copy(source)
      local result={assignment={},conditions={},progress={}}
      row[machine]=result
      for _,w in ipairs({1,2,5,9,10,11,19,20,24,29,30,31,39,40,41,45,49,50,51,99,100,120,121,501}) do
        local t=questInput(w,machine)
        d=copy(source)
        Q.assign(d,t)
        local query=take(d,"assignedWave deadline machine target")
        query.cycleEnd=Q.cycleEnd(t)
        result.assignment[#result.assignment+1]=query
      end
      d=copy(source)
      Q.assign(d,questInput(41,machine))
      local function group(n,values,apply)
        local cases={};result.conditions[n]=cases
        for _,v in ipairs(values) do
          local matched=matchQuest(d,function(f,e,a) apply(f,e,a,v) end)
          cases[#cases+1]={input=v,matched=matched}
        end
      end
      local counts={0,1,2,3,4,5,6}
      result.baseline=matchQuest(d)
      for _,k in ipairs({"units","rank1","rank2","evenLV","familyCount","maxSame"}) do
        group(k,counts,function(f,e,a,v) f[k]=v end)
      end
      group("coins",{0,499,500,1199,1200,1999,2000},function(f,e,a,v) f.coins=v end)
      group("hp",{0,0.499,0.5,0.699,0.7,0.799,0.8,1},function(f,e,a,v) e.hp=v end)
      group("deaths",{0,1,2},function(f,e,a,v) e.deaths=v end)
      group("recruits",{0,1,2,3},function(f,e,a,v) e.recruits=v end)
      group("tiers",{0,1,2},function(f,e,a,v) f.tiers={};for j=1,v do f.tiers[j]=1 end end)
      group("top",{false,true},function(f,e,a,v) if not v then e.top=nil end end)
      for _,k in ipairs({"shop","nudge","blast"}) do
        group(k,{0,1},function(f,e,a,v) a[k]=v end)
      end
      for _,n in ipairs({-1,0,d.target-1,d.target,d.target+1}) do
        local x=copy(d)
        x:setProgress(n)
        local v=take(x,"current completed failed")
        v.input=n
        x:addProgress(1)
        v.afterAdd=take(x,"current completed failed")
        x:resetRoundProgress()
        v.afterReset=take(x,"current completed failed")
        result.progress[#result.progress+1]=v
      end
    end
  end
  return data
end
