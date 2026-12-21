-- One dedicated, fresh Slotbound process. No access to stored runs.
-- Keep the original callbacks for dependency resolution before wrapping update.
Run.original=assert(love.update)
Run.now=love.timer.getTime
Run.frame=0
Run.step=0
Run.data={waves=Run.waves,steps=Run.steps,policy=Run.policy,entries=0,actions=0,
          admission=1,suppressed=assert(practiceWrites)}
function Run.record(kind,values)
   local event={kind=kind,frame=Run.frame,step=Run.step,data=values}
   Run.data.entries=Run.data.entries+1
   local f=assert(io.open(base.."practice.jsonl","ab"))
   assert(f:write(json(event),"\n"));assert(f:close())
end
function Run.finish(reason,detail)
   if Run.finished then return end
   Run.finished=true
   local capture=assert(io.open(base.."tables.tsv","rb"))
   local digest=love.data.hash("sha256",assert(capture:read("*a")))
   assert(capture:close())
   local journal=assert(io.open(base.."practice.jsonl","rb"))
   local fingerprint=love.data.hash("sha256",assert(journal:read("*a")))
   assert(journal:close())
   Run.data.journal=love.data.encode("string","hex",fingerprint)
   local f=assert(io.open(base.."results.jsonl.tmp","wb"))
   local function line(name,data)assert(f:write(json({name=name,data=data}),"\n"))end
   line("meta",{schema=2,stage=1,version=C.VERSION,hotfix=C.HOTFIX,love=love._version,
      luajit=jit.version,catalog_sha256=love.data.encode("string","hex",digest)})
   Run.data.reason=reason;Run.data.detail=detail
   Run.data.frames=Run.frame;Run.data.updates=Run.step
   Run.data.elapsed=Run.now()-Run.began
   line("practice",Run.data);line("done",{count=1})
   assert(f:close())
   assert(os.rename(base.."results.jsonl.tmp",base.."results.jsonl"))
   status("practice "..reason.." "..(detail or ""))
end
function Run.inspect()
   -- Names and types only. No saved objects, player identifiers or function bodies.
   local function names(m)
      local a={}
      if type(m)~="table"then return a end
      for k,v in pairs(m)do
         if type(k)=="string"and type(v)=="function"then a[#a+1]=k end
      end
      table.sort(a)
      return a
   end
   local info={phase=tostring(phase),modules={},actions={},battle=type(battlefield),
               select=type(ui and ui._coreSelect),playerSlot=type(slot),active=not not (battlefield and E.isActive(battlefield))}
   local access=assert(E.isUnlocked)
   local terms=identifiers(access)
   info.gate={parameters=require("jit.util").funcinfo(access).params,uses={}}
   for _,key in ipairs({"isStageCleared","isDifficultyCleared","isEditionLocked","isUnlocked",
      "isUnlockNodeOwned","mainmenu","menu","stage","difficulty","isFullEdition","isEndlessUnlocked"})do
      if terms(key)then info.gate.uses[#info.gate.uses+1]=key end
   end
   for _,m in ipairs({"save","game.run_save","game.run_report","game.achievements","game.endless",
      "game.machines","game.stone","ui.flow","ui.mainmenu"})do
      info.modules[m]=names(package.loaded["src."..m])
   end
   local keys={"spin","title","shop","class","item","select","confirm","stone","action","starting",
      "reward","pickup","battle","menu","resume","door","endless","checkpoint","manual","grant","newgame"}
   for _,name in ipairs(names(_G))do
      for _,k in ipairs(keys)do
         if name:lower():find(k,1,true)then
            info.actions[#info.actions+1]=name
            break
         end
      end
   end
   return info
end
Run.began=Run.now()
