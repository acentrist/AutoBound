-- Only this suite runs in expedition mode. Lab/99_run.lua still supplies its
-- discovery, achievement and score isolation and the catalog fingerprint.
do
local function expedition()
   local file=assert(io.open(base.."waves.jsonl","wb"))
   local results={}
   for spec in Expedition.spec:gmatch("[^,]+")do
      local policy,seed,waves=spec:match("^([a-z][a-z0-9]*):(%d+):(%d+)$")
      local cfg={policy=assert(policy),label=tonumber(seed),waves=tonumber(waves)}
      assert(cfg.waves>0 and cfg.waves<=1000,"Invalid horizon")
      local driver=Expedition.new(file,#results+1,cfg)
      local function run()
         local opts=Journey.optionsFor("focus",44)
         opts.waves=cfg.waves
         opts.battleLimit=Expedition.battleLimit
         if policy=="verify" then
            assert(cfg.waves<=90,"Reference is limited to 90 waves")
            local reference={name="focus",machine="nudge",mode="full",opts=opts,rows={}}
            Journey.profile("nudge","full",function(build)
               return seeded(cfg.label,Journey.series,reference,build,opts)
            end)
            driver:emit("reference",reference)
         elseif policy~="focus" then
            assert(Expedition.configure,"Unsupported policy")(driver,opts,cfg)
         end
         local data={name=policy,machine=opts.machine or "nudge",mode="full",opts=opts,rows={}}
         Journey.profile(data.machine,data.mode,function(build)
            return seeded(cfg.label,Journey.series,data,build,opts,driver)
         end)
         driver.calls=data.randomCalls
      end
      local ok,err=xpcall(run,debug.traceback)
      local result=driver:result()
      if not ok then
         result.error=tostring(err);result.tick=driver.tick
         status("expedition error "..result.error:sub(1,600))
         if driver.wave then
            driver.wave.partial=true
            pcall(driver.emit,driver,"partial",driver.wave)
         end
      end
      driver:emit("end",result)
      results[#results+1]=result
      if not ok then break end
   end
   assert(file:close())
   return results
end
suites={expedition=expedition}
end
