local function collectLab()
  local f=assert(io.open(base.."results.jsonl.tmp","wb"))
  local function emit(k,val)
    assert(f:write(json({name=k,data=val}),"\n"))
    assert(f:flush())
  end
  -- Emit one finished sequence at a time. The result is still a single
  -- JSONL record. The stream stays temporary until all suites finish.
  local function stream(k,suite)
    assert(f:write('{"name":',quote(k),',"data":{'))
    local sep=""
    local function save(key,value)
      local ok,chunk=pcall(json,value)
      if not ok then
        status("record error "..key.." "..tostring(chunk):sub(1,240))
        chunk=json({error=tostring(chunk)})
      end
      assert(f:write(sep,quote(key),":",chunk))
      assert(f:flush())
      sep=","
    end
    local ok,err=pcall(suite,save)
    if not ok then
      status("suite error "..k.." "..tostring(err):sub(1,240))
      save("error",tostring(err))
    end
    assert(f:write("}}\n"))
    assert(f:flush())
  end
  local catalog=assert(io.open(base.."tables.tsv","rb"))
  local digest=love.data.hash("sha256",assert(catalog:read("*a")))
  assert(catalog:close())
  emit("meta",{schema=2,stage=1,version=C.VERSION,hotfix=C.HOTFIX,love=love._version,
               luajit=jit and jit.version,catalog_sha256=love.data.encode("string","hex",digest)})
  local keys={}
  for k in next,suites do keys[#keys+1]=k end
  table.sort(keys)
  for _,k in ipairs(keys) do
    status("lab "..k)
    if k=="road" then
       stream(k,suites[k])
    else
       local ok,reason=pcall(function() emit(k,suites[k]()) end)
       if not ok then
          status("suite error "..k.." "..tostring(reason):sub(1,240))
          emit(k,{error=tostring(reason)})
       end
    end
  end
  emit("done",{count=#keys})
  assert(f:close())
  assert(os.rename(base.."results.jsonl.tmp",base.."results.jsonl"))
  status("measurements complete")
end
-- A detached object can still reference shared achievement or reporting
-- handlers through require(). Suppress those dispatches across all suites,
-- including lower-level battlefield operations with their own environment.
local function run()
  local reportKey="src.game.run_report"
  local previous=package.loaded[reportKey]
  local function isolate(set)
    -- endBattle can dispatch the global Endless recorder even when the
    -- battlefield object is private. Never enter the result recorder. The
    -- decorators also cache discoveries, so give them an empty local store.
    set(E,"noteDefeat",nothing)
    local discovery={seen={tribes={},elites={},gatekeepers={}}}
    local function isolateDiscovery(v,has)
      if has and has("seen tribes elites gatekeepers")then
        return privateHandler(v,getfenv(v),function(source)
          assert(type(source)=="table","Changed discovery storage")
          return discovery
        end)
      end
      return v
    end
    for _,key in ipairs({"decorateBoss","decorateWave","markTribesSeen"})do
      dependencyOf(E[key],"seen tribes elites gatekeepers")
      set(E,key,privateHandler(E[key],getfenv(E[key]),isolateDiscovery))
    end
    local achievements=module("game.achievements")
    for key,fn in pairs(achievements)do
      if type(key)=="string" and type(fn)=="function"and (key:match("^on%u")or key=="unlock")then
        set(achievements,key,nothing)
      end
    end
    package.loaded[reportKey]=setmetatable({note=nothing,noteSpawn=nothing},{__index=function()return nothing end})
  end
  local ok,err=pcall(substituted,isolate,collectLab)
  package.loaded[reportKey]=previous
  if not ok then error(err)end
end
run()
return true
