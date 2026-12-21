-- Optional sampling. The profiler is always stopped before returning.
do
local function top(samples)
   local out={}
   for label,n in pairs(samples)do out[#out+1]={label=label,n=n}end
   table.sort(out,function(a,b)
      if a.n==b.n then return a.label<b.label end
      return a.n>b.n
   end)
   for i=#out,31,-1 do out[i]=nil end
   return out
end
function Tempo.sample(fn)
   local available,p=pcall(require,"jit.profile")
   local profile={active=false,states={},count=0}
   local frames,stacks={},{}
   if available then
      local function record(thread,samples,state)
         profile.count=profile.count+samples
         addCount(profile.states,state,samples)
         -- Function names only. Keep machine-specific paths out of the report.
         local names=p.dumpstack(thread,"f;",8):gsub("[^;]*[/\\]","")
         addCount(frames,names:match("^[^;]+")or "unknown",samples)
         addCount(stacks,names,samples)
      end
      profile.active=pcall(p.start,"fi2",record)
   end
   local ok,r=pcall(fn)
   if profile.active then p.stop()end
   if not ok then error(r)end
   profile.top=top(frames)
   profile.stacks=top(stacks)
   r.profile=profile
   return r
end
-- Record only method names in the speed module. A getter reference alone
-- does not establish that a battle calls the function or respects its value.
function Tempo.info()
   local api={}
   for k,v in pairs(Z.battle_speed or{})do
      if type(k)=="string"and type(v)=="function"then api[#api+1]=k end
   end
   table.sort(api)
   return {jit={jit.status()},speedAPI=api}
end
end
