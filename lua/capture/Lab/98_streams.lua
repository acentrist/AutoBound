-- Repeat short isolated W1 sequences within one application. Preserve
-- natural trait input in the first pair. The second pair passes a new
-- private generator to both random-option selectors on each start.
do
local function standard(pool,draw,rank,tier,q)
   local weights=({{70,25,5},{60,38,2},{40,50,10}})[rank or 1]
   local names={"common","rare","legend"}
   local sum,avail=0,{}
   for _,row in ipairs(pool)do avail[row.rarity]=true end
   for i,k in ipairs(names)do if avail[k]then sum=sum+weights[i]end end
   local v=draw()
   local p=v*sum
   for i,k in ipairs(names)do
      if avail[k]then
         if p<weights[i]then q.request=k;break end
         p=p-weights[i]
      end
   end
   -- Calibrate a point *inside* the requested interval with no draws
   -- from either experimental sequence. The second draw still selects
   -- among the original eligible options of that rarity.
   for i=1,100 do
      local x=(i-.5)/100
      local item=tier(pool,function()return x end,rank)
      if item.rarity==q.request then
         q.remapped=x
         local first=true
         return tier(pool,function(...)
            if first then first=false;return x end
            return draw(...)
         end,rank)
      end
   end
   error("Missing requested interval")
end
local function attempt(seed,fixed,offset,ordered)
 local a,l=math.random,love.math.random
 local opts=Journey.optionsFor("reference",44)
 opts.waves=10
 local d={name="reference",machine="nudge",mode="full",opts=opts,rows={}}
 local t={label=seed,ordered=ordered,private=fixed,offset=offset,rows={},options={}}
 local function run(build)
   local g=love.math.newRandomGenerator(71501+seed)
   if offset then g:random()end
   local function install(set)
      local pending
      local active
      local function watch(fn)
         return privateHandler(fn,getfenv(fn),function(v,has)
            if has and has("rarity common floor")then
               return function(pool,...)
                  pending.pool={}
                  for i,x in ipairs(pool)do pending.pool[i]=x.id end
                  local draw,rank=...
                  pending.step=rank or 1
                  local value
                  if ordered then value=standard(pool,draw,rank,v,pending)else value=v(pool,...)end
                  pending.tier=value and value.rarity
                  pending.selected=value and value.id
                  return value
               end
            end
            return v
         end)
      end
      local spawn=watch(R.rollForSpawn)
      local promote=watch(R.rollForSpawnExcluding)
      local function selectOption(skip,fn,grade,rank,...)
         local q={at=drawCountNow(),wave=#d.rows,kind=skip and "promotion"or "spawn",grade=grade,rank=rank,
                  source=fn==l and "love"or fn==a and "lua"or fn==math.random and "public"or type(fn),values={}}
         local function draw(...)
            local v
            if fixed then v=g:random(...)else v=fn(...)end
            q.values[#q.values+1]={v,...}
            return v
         end
         pending=q;active=q
         local result
         local src=(fixed or type(fn)=="function")and draw or fn
         if skip then result=promote(skip,src,grade,rank,...)else result=spawn(src,grade,rank,...)end
         active=nil
         q.after=drawCountNow()
         q.id=result and result.id
         q.value=result and result.variant and result.variant.value
         t.options[#t.options+1]=q
         return result
      end
      if not fixed then
         local src=math.random
         local function tap(...)
            local v=src(...)
            if active then active.values[#active.values+1]={v,...}end
            return v
         end
         set(math,"random",tap)
         set(love.math,"random",tap)
      end
      set(R,"rollForSpawn",function(...)return selectOption(nil,...)end)
      set(R,"rollForSpawnExcluding",selectOption)
   end
   return substituted(install,function()
      return Journey.series(d,build,opts)
   end)
 end
 Journey.profile("nudge","full",function(build)return seeded(seed,run,build)end)
 for i,r in ipairs(d.rows)do
    local v={calls=r.calls,wave=r.wave,boards={},roster=r.field,event=r.event,held=r.held,equipment=r.equipment,stock=r.stock,
             contract=r.contract and r.contract.after and r.contract.after.candidates}
    for j,s in ipairs(r.spins)do v.boards[j]={s.generated or false,s.prepared or false,s.drawStart,s.drawEnd}end
    t.rows[i]=v
 end
 t.count=d.randomCalls
 return t
end
suites.random_path=function()
 local out={}
 for rank=1,3 do
    local tier=dependencyOf(rank==1 and R.rollForSpawn or R.rollForSpawnExcluding,"rarity common floor")
    local xs={}
    out["tier/"..rank]=xs
    for i=1,100 do
       local n=0
       local function fixed()n=n+1;if n==1 then return(i-.5)/100 end;return .5 end
       local entry=tier(R.catalog,fixed,rank>1 and rank or nil)
       xs[i]={entry.rarity,entry.id,n}
    end
 end
 for _,seed in ipairs({137,563,947,1459})do
    for _,mode in ipairs({"a","b","c","d","shift","e","f"})do
       local key=seed.."/"..mode
       status("path "..key)
       out[key]=attempt(seed,mode~="a"and mode~="b",mode=="shift",mode=="e"or mode=="f")
    end
 end
 return out
end
end
