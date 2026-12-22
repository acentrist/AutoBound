-- Resolve intake on a detached roster using the game's own drop handler.
-- Donor is the dropped unit. The recipient stays in place.
local UIImp=module("ui.imprint")
local function lineup(spec)
 local b,ui=field(1)
 for _,def in ipairs(spec)do
  local sym,grade=def[1],def[2]
  b:spawn(sym,1,{grade=grade,rankOverride=def[3] or 1,subclass=def[4],subclassKey=def[4],subclassName=def[4]})
  local meta=b.rosterSpawnMeta[#b.rosterSymbols]
  meta.randomOption=nil;meta.randomOptions={}
  if sym=="Joker" then meta.rankOverride=def[3] or 1 end
 end
 assert(b:beginBattle(area(),{sandbox=true}))
 for _=1,30 do b:update(1/60) end
 return b,ui
end
local function offerVictim(b,a,v)
 b.absorbMode=true
 b:setRosterHeld(v,true)
 b:beginRosterLift(v)
 v.x=a.x;v.y=a.y
 b:dropRoster(v)
 return b.imprintModal
end
local function slotInfo(imp)
 return copy(take(imp,"id level maxLevel rarity stats"))
end
local function unitInfo(a)
 local r=take(a,"sym grade rank absorbLV _absorbLvApplied maxImprintSlots absorbEfficiencyBonus")
 r.stats=copy(a.stats)
 r.imprints={}
 for i,t in ipairs(a.imprints or {}) do r.imprints[i]=slotInfo(t) end
 return r
end
local function resolveVictim(b,a,v,action,slot,cancel)
 local m=assert(offerVictim(b,a,v),"No absorption offer")
 assert(m.absorber==a and m.victim==v,"Wrong absorption target")
 local p=m.preview
 local r=take(p,"maxSlots needsChoice convertAvailable convertBonus baseAbsorbLvGain bonusFromRandomOptions bonusFromVictimImprints bonusFromVictimLevel totalAbsorbLvGain")
 r.action=copy(p.action)
 r.pending=slotInfo(m.pending)
 b.imprintModal=nil
 b._imprintModalResolve={victim=v,absorber=a,slot=slot or m.chosenSlot,action=action,cancel=cancel}
 b:dropRoster(v)
 r.after=unitInfo(a)
 r.left=#b.rosterUnits
 return r
end
local function donorField()
 return lineup({{"W","prism"},{"A","normal"}})
end

local function donorTypes()
  local d={}
  for _,sym in ipairs(symbols) do
    for _,g in ipairs(sym=="Joker" and {"special"} or C.unitGrades.order) do
      local t=copy(UIImp.getImprintFromUnit({sym=sym,grade=g}))
      local id=assert(t.id)
      assert(not d[id],"More than one source for "..id)
      d[id]={sym,g}
    end
  end
  return d
end
local function intakeSequence(receiver,donors)
  local spec={receiver}
  for _,d in ipairs(donors) do spec[#spec+1]=d end
  local b,ui=lineup(spec)
  assert(#b.rosterUnits==#spec)
  local a=assert(b.rosterUnits[1])
  local rec={initial=unitInfo(a),steps={}}
  for j,donor in ipairs(donors) do
    local v=b.rosterUnits[2]
    assert(v.sym==donor[1] and v.grade==donor[2],"Unexpected donor order")
    for n=3,#b.rosterUnits do b.rosterUnits[n].x=800;b.rosterUnits[n].y=355 end
    a.x=155;a.y=265
    rec.steps[j]=resolveVictim(b,a,v)
  end
  return b,a,rec
end
suites.imprint_paths=function()
  local out={}
  local d=donorTypes()
  for _,id in ipairs(sortedKeys(d)) do
    local donor=d[id]
    local b,a,t=intakeSequence({"W","prism"},{donor,donor,donor,donor,donor,donor})
    t.sym=donor[1];t.grade=donor[2]
    out[id]=t
  end
  return out
end
suites.imprint_choices=function()
  local cases={}
  for _,grade in ipairs(grades) do
    local row={};cases[grade]=row
    local receiver={grade=="special" and "Joker" or "W",grade}
    for _,mode in ipairs({"replace","convert","cancel"}) do
      local spec={}
      local n=assert(C.imprint.slots[grade])
      for i=1,n do spec[i]={symbols[i],"normal"} end
      local b,a,t=intakeSequence(receiver,spec)
      local u=assert(a.imprints[n])
      local victimDeck=lineup({{"W","normal"},{"D","normal"}})
      local donor=victimDeck.rosterUnits[2]
      b.rosterUnits[2]=donor
      b.rosterSymbols[2]="D"
      b.rosterSpawnMeta[2]=victimDeck.rosterSpawnMeta[2]
      local before=unitInfo(a)
      local result=resolveVictim(b,a,donor,mode,n,mode=="cancel")
      row[mode]={before=before,result=result,slot=n}
    end
  end
  return cases
end
suites.absorb_inputs=function()
  local out={levels={},imprints={},traits={}}
  for _,grade in ipairs(grades)do
    local cases={}
    out.levels[grade]=cases
    local sym=grade=="special" and "Joker" or "A"
    for _,n in ipairs({1,2,3,4,5,6,7,8,9,10,15,16,28,29,30,31,59,60,61,99,100,101,199,200,201,299,300,1000})do
      local b=lineup({{"W","prism"},{sym,grade}})
      local a,v=b.rosterUnits[1],b.rosterUnits[2]
      v.absorbLV=n
      local r=resolveVictim(b,a,v)
      cases[#cases+1]={level=n,gain=r.totalAbsorbLvGain,bonus=r.bonusFromVictimLevel,
                        after=a.absorbLV,stats=copy(a.stats)}
    end
  end
  local b=lineup({{"W","prism"},{"A","prism"}})
  local a,v=b.rosterUnits[1],b.rosterUnits[2]
  v.absorbLV=10
  for lv=1,5 do
    v.imprints={}
    for count=1,5 do
      local t=copy(UIImp.getImprintFromUnit({sym=symbols[count],grade="normal"}))
      t.level=lv;t.maxLevel=5
      v.imprints[count]=t
      b.imprintModal=nil
      local p=offerVictim(b,a,v).preview
      out.imprints[#out.imprints+1]={level=lv,count=count,gain=p.totalAbsorbLvGain,
                                     bonus=p.bonusFromVictimImprints}
    end
  end
  for _,d in pairs(R.catalog) do
    if d.id=="12" or d.id=="13" or d.id=="18" then
      local t={};out.traits[d.id]=t
      local start=0
      for i,variant in ipairs(d.variants)do
        local amount=start+variant.chance/2
        local trait=R.rollForId(d.id,function()return amount end)
        local field=donorField()
        local u,v=field.rosterUnits[1],field.rosterUnits[2]
        v.randomOption=trait;v.randomOptions={trait}
        local change=resolveVictim(field,u,v)
        t[i]={value=trait.variant.value,gain=change.totalAbsorbLvGain,
              bonus=change.bonusFromRandomOptions,after=u.absorbLV}
        start=start+variant.chance
      end
    end
  end
  return out
end
suites.prism_five=function()
  local owners=module("data.awakening").units
  local rows={}
  for _,id in ipairs(sortedKeys(owners)) do
    local def=owners[id]
    if def.grade=="prism" then
      local donors={}
      for _,sym in ipairs({"A","W","S","M","D"}) do
        for _=1,5 do donors[#donors+1]={sym,"normal"} end
      end
      local b,a,t=intakeSequence({def.sym,def.grade,3,def.key},donors)
      assert(A.identity(a)==id,"Mismatched Prism owner")
      assert(b:beginBattle(area(),{}))
      local actor=assert(b.allies[1])
      t.actor=take(actor,"sym grade rank absorbLV maxImprintSlots hp maxhp dmg atkTicks atkPeriod")
      t.actor.skill=idOf(actor.primarySkillDef)
      t.actor.imprints={}
      for j,imp in ipairs(actor.imprints)do t.actor.imprints[j]=slotInfo(imp) end
      rows[id]=t
    end
  end
  return rows
end
