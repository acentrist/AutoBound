-- Verify the bulk intake handler with private rosters. Identify the unit that
-- actually disappeared at each step independently of the visible modal.
do
local mass=Z.mass_absorb
local function occupied(a,count,grade,lv)
  a.imprints={}
  for j=1,count do
    local t=copy(UIImp.getImprintFromUnit({sym=symbols[j],grade=grade}))
    t.level=lv
    a.imprints[j]=t
  end
end
suites.mass_order=function()
  local sample={{"W","prism"},{"A","normal"},{"M","normal"},{"W","normal"},{"D","normal"},{"H","normal"},
                {"S","normal"},{"Joker","special"},{"W","rare"},{"A","prism"},{"M","legendary"},{"H","advanced"}}
  local out={ranks=map(grades,mass.gradeRank),constants=take(mass,"FASTEST_STEP FIRST_STEP HOLD_DELAY SPEEDUP VEIL_SECONDS"),flags={},groups={}}
  local b=lineup(sample)
  local a,v=b.rosterUnits[1],b.rosterUnits[2]
  for _,key in ipairs({"absorbLocked","isGuardianGolem","isShadowMinion","spawnHold","_camelProxy","_camelSeated",
                       "_held","dead","hp","locked","isSummon","isDead"})do
    local before=v[key]
    local item={};out.flags[key]=item
    for i,value in ipairs({false,true,0,1,-1})do
      v[key]=value
      item[i]=mass.eligible(b,a,v)
    end
    v[key]=before
  end
  out.self=mass.eligible(b,a,a)
  for test=1,96 do
    local row={units={},orders={}};out.groups[test]=row
    local names={}
    for i,u in ipairs(b.rosterUnits)do
      names[u]=i
      u.grade=test<=6 and sample[i][2] or grades[1+(test*17+i*7+test*i)%6]
      u.rank=test<3 and 1 or 1+(test+i*i+3*i)%3
      u.absorbLV=1+(test*i)%30
      u.x=test%7==0 and 300 or 50+(11*test+41*i*test)%800
      u.y=test%7==0 and 250 or 65+(37*test+53*i*i)%250
      u.absorbLocked=i>1 and (i+test)%5==0
      row.units[i]=take(u,"grade rank index x y absorbLV absorbLocked")
    end
    for sel=0,#b.rosterUnits do
      local ordered={}
      for i,u in ipairs(mass.victims(b,a,b.rosterUnits[sel]))do ordered[i]=assert(names[u])end
      row.orders[sel+1]=ordered
    end
  end
  return out
end
local function runBulk(test)
  local spec={{"W","prism"},{"A","normal"},{"M","normal"},{"W","normal"},{"D","normal"},{"H","normal"},
              {"S","normal"},{"Joker","special"},{"W","rare"},{"A","prism"}}
  local b,ui=lineup(spec);ui.battlefield=b
  local a=b.rosterUnits[1]
  local id,live={},{}
  local row={donors={},steps={},remaining={}}
  for i,u in ipairs(b.rosterUnits)do
    id[u]=i;live[u]=true
    u.x=80+70*i;u.y=255
    if (test=="locked" and i==8) or (test=="keepPrism" and i==10) then u.absorbLocked=true end
    if i>1 then
      row.donors[i-1]={id=i,sym=u.sym,grade=u.grade,locked=u.absorbLocked or false,
                      signature=UIImp.getImprintFromUnit(u).id,absorbLV=u.absorbLV,rank=u.rank}
    end
  end
  local n=({empty=0,one=1,partial=4})[test] or 5
  local grade=(test=="mixed"or test=="capped"or test=="keepPrism")and "normal"or "rare"
  occupied(a,n,grade,test=="capped"and 5 or 1)
  local v=b.rosterUnits[test=="selectedRare"and 9 or 2]
  local md=assert(offerVictim(b,a,v))
  row.initial=unitInfo(a)
  row.full=mass.slotsFull(a);row.count=mass.count(b)
  row.kind=md.preview.action.kind;row.first=id[md.victim]
  row.started=mass.press(b,"convert",true)
  if row.started then
    for tick=1,680 do
      local modal=b.imprintModal
      local selected=modal and id[modal.victim]
      local lv=a.absorbLV
      local n0=#b.rosterUnits
      mass.update(b,1/60,not(test=="release"and tick>=45))
      local h=b._absorbHold
      if #b.rosterUnits~=n0 then
        local active={}
        for _,u in ipairs(b.rosterUnits)do active[u]=true end
        local missing
        for u in pairs(live)do if not active[u]then assert(not missing);missing=id[u]end end
        live=active
        local change={tick=tick,selected=selected,removed=assert(missing),gain=a.absorbLV-lv,level=a.absorbLV,
                      count=#b.rosterUnits,imprints={}}
        for i,t in ipairs(a.imprints)do change.imprints[t.id]=t.level end
        if h then change.hold=take(h,"wait step taken")end
        row.steps[#row.steps+1]=change
      end
      if not h then row.stopped=tick;break end
    end
  end
  for i,u in ipairs(b.rosterUnits)do row.remaining[i]=assert(id[u])end
  row.final=unitInfo(a)
  return row
end
suites.mass_sequence=function()
 return map({"empty","one","partial","full","mixed","capped","selectedRare","locked","keepPrism","release"},runBulk)
end
end
