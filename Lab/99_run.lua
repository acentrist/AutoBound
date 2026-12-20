local function run()
  local f=assert(io.open(base.."results.jsonl.tmp","wb"))
  local function emit(k,val)
    assert(f:write(json({name=k,data=val}),"\n"))
  end
  emit("meta",{schema=1,stage=1,version=C.VERSION,hotfix=C.HOTFIX,love=love._version,luajit=jit and jit.version})
  local keys={}
  for k in next,suites do keys[#keys+1]=k end
  table.sort(keys)
  for _,k in ipairs(keys) do
    status("lab "..k)
    local ok,reason=pcall(function() emit(k,suites[k]()) end)
    if not ok then emit(k,{error=tostring(reason)}) end
  end
  emit("done",{count=#keys})
  assert(f:close())
  assert(os.rename(base.."results.jsonl.tmp",base.."results.jsonl"))
  status("measurements complete")
end
run()
return true
