-- Cost-sensitive alternatives to a three-Prism formation. Every arm shares
-- owners, awakening choices, layout, level and opposing seed labels.
do
local function team(name,gear)
 local cheap="poison volley relentless lifesteal block"
 local active=name=="major"or name=="anchor"or name=="support"
 local revival=name=="revive"or name=="anchor"or name=="support"
 local front=name=="cheap"and cheap or
     ((active and "majesty"or"brace").." poison chill block "..(revival and "revival"or"lifesteal"))
 local back=name=="support"and"poison chill volley relentless revival"or cheap
 local r={owners={"W09","A09","M09"},sets={{},{},{}},layout="line",gear={}}
 for i,text in ipairs({front,back,back})do
    for k in text:gmatch("%S+")do r.sets[i][#r.sets[i]+1]=k end
 end
 for k in gear:gmatch("%d%d")do r.gear[#r.gear+1]=k end
 return r
end
suites.trios=function()
 return withGates({getEarlyBaseShieldEnabled=false,getComebackGuaranteedSpinEnabled=false,getBaseHPBonus=0,
       getMaxUnitBonus=3,getItemInventoryAdd=2},function()
   local out={cases={},teams={}}
   local cache=imprintSeeds()
   for _,name in ipairs({"cheap","plain","major","revive","anchor","support"})do
      for _,gear in ipairs({"none","02","06","14","44","0206","020614313744","013234384453"})do
         local key=name.."-"..gear
         local cfg=team(name,gear)
         out.teams[key]=cfg
         for _,w in ipairs({100,150})do
            local label=key.."/"..w.."/100"
            status("trio "..label)
            local cases={}
            out.cases[label]=cases
            for _,seed in ipairs({367,389,431,463,487,521})do
               cases[#cases+1]=seeded(seed,formationTrial,cfg,w,100,cache,seed)
            end
         end
      end
   end
   -- Allocate identical scarce copies to different units. Unequal totals
   -- provide no-Majesty, low-budget and full-budget controls.
   local kinds=donorTypes()
   for n=1,5 do
      local donors={}
      for i=1,n do donors[i]=kinds.majesty end
      local _,u=intakeSequence({"A","prism"},donors)
      assert(u.imprints[1].id=="majesty"and u.imprints[1].level==n)
      cache["majesty"..n]=copy(u.imprints[1])
   end
   for _,label in ipairs({"000","100","111","500","050","005","221","212","122","311","131","113","555"})do
      local key="share"..label
      local cfg={owners={"W09","A09","M09"},layout="line",gear={},sets={},shares={}}
      for n=1,3 do
         local count=tonumber(label:sub(n,n))
         local list={"poison","lifesteal","block","relentless"}
         cfg.shares[n]=count
         if count>0 then list[5]="majesty" end
         cfg.sets[n]=list
      end
      out.teams[key]=cfg
      for _,w in ipairs({65,80,100,150})do
         local k=key.."/"..w.."/100"
         status("trio "..k)
         local rows={};out.cases[k]=rows
         for _,seed in ipairs({367,389,431,463,487,521})do
            rows[#rows+1]=seeded(seed,formationTrial,cfg,w,100,cache,seed)
         end
      end
   end
   return out
 end)
end
end
