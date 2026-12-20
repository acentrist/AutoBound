-- Pick each legal first choice on each of its owners. Read the same choice at
-- every reachable stage, including after other abilities have been added.
local function awakenedUnit(def)
  return {sym=def.sym,grade=def.grade,rank=def.rank,subclass=def.key,
          subclassName=def.name,absorbLV=100}
end
local function firstDraw(n) return 1 end
local function eachChoice(owner,visit)
  local def=module("data.awakening").units[owner]
  local pool=A.pool(awakenedUnit(def))
  local seen={}
  for n=1,#pool do
    local unit=awakenedUnit(def)
    local offer=A.offer(unit,function(limit)return math.min(n,limit)end)
    for _,id in ipairs(offer) do
      if not seen[id] then
        local v=copy(unit)
        assert(A.choose(v,id))
        seen[id]=true
        visit(id,v)
      end
    end
  end
end
suites.awakening_parameters=function()
  local data=module("data.awakening")
  local out={}
  for _,owner in ipairs(sortedKeys(data.units)) do
    local cases={}
    out[owner]=cases
    eachChoice(owner,function(first,u)
      local row={};cases[first]=row
      local selected=first
      for j=1,3 do
        if j>1 then
          local offer=assert(A.offer(u,firstDraw))
          selected=offer[1]
          assert(A.choose(u,selected))
        end
        local rec={level=A.level(u,first),stage=A.stage(u),added=selected,params={}}
        local arrays=0
        for key,values in pairs(data.candidates[first].params or {}) do
          rec.params[key]=A.param(u,first,key,0)
          if type(values)=="table" then arrays=arrays+1 end
        end
        -- An unordered first parameter is ambiguous for multi-array abilities.
        if arrays<2 then rec.value=A.value(u,first) end
        row[j]=rec
      end
    end)
  end
  return out
end

suites.awakening_gate=function()
  local b=field(1)
  local option=b:getSandboxClassOptions("W",3)[1]
  addUnit(b,"W",3,option)
  assert(b:beginBattle(area(),{sandbox=true}))
  for _=1,30 do b:update(1/60) end
  local prior=assert(b.rosterUnits[1])
  local out={}
  for _,lv in ipairs({1,28,29,30,31,59,60,61,99,100,101,150,200,300}) do
    local unit=copy(prior)
    unit.absorbLV=lv
    for step=0,3 do
      local f=field(1)
      f.rosterUnits[1]=copy(unit)
      addUnit(f,"W",3,option)
      local row={owner=A.identity(unit),level=lv,stage=A.stage(unit),pending=A.eligible(unit)}
      row.started=f:beginBattle(area(),{})
      row.mode=f.mode
      if f.allies[1] then
        row.actor=take(f.allies[1],"maxhp dmg atkPeriod atkTicks rank grade absorbLV")
      end
      out[#out+1]=row
      if not row.pending then break end
      local offer=assert(A.offer(unit,firstDraw))
      row.next=offer[1]
      assert(A.choose(unit,row.next))
    end
  end
  return out
end
