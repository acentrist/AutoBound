-- Isolate rarity, branch and the fifth imprint. Both inventories follow
-- exactly the same *sequence* of LV gains so HP rounding is comparable.
-- Only the destination class is granted. No gear or random traits here.
do
local function blueprint(owner,level,extra,source,copies)
 local ids={"poison","lifesteal","block","relentless"}
 if extra then ids[5]=extra end
 copies=extra and (copies or 5)or 0
 local path={}
 for j=1,4 do
    for n=1,5 do path[#path+1]={id=ids[j],gain=1}end
 end
 for j=1,5 do
    -- A fifth signature normally gives +1. Before this transfer, feed its
    -- donor a Normal Archer so it has LV 2 with one LV 1 Normal imprint.
    -- Its +1 carried value matches a capped Normal conversion on the
    -- four-imprint branch. The recipient never inherits the donor's Volley.
    local prime=j<=copies and extra or nil
    path[#path+1]={id=prime or "relentless",gain=2,prime=prime}
 end
 if level==100 then
    for k=1,33 do path[#path+1]={id="relentless",gain=2}end
    path[#path+1]={id="poison",gain=3}
 else assert(level==31)end
 local levels={5,5,5,5}
 if extra then levels[5]=copies end
 local spec={owners={owner},sets={ids},levels=levels,gear={},layout="line"}
 local function prepare(types)
   local function train()
     local actors={copy(types[1])}
     for _,t in ipairs(path)do
        actors[#actors+1]=assert(source[t.id])
        if t.prime then actors[#actors+1]=source.volley end
     end
     local b,ui=lineup(actors)
     assert(#b.rosterUnits==#actors)
     local function transfer(a,v)
        local before=a.absorbLV
        for i,u in ipairs(b.rosterUnits)do u.x=600+4*i;u.y=315 end
        a.x=130;a.y=220
        local tx=resolveVictim(b,a,v)
        return a.absorbLV-before,tx
     end
     local head=b.rosterUnits[1]
     for i,t in ipairs(path)do
        local v=b.rosterUnits[2]
        if t.prime then
           assert(transfer(v,b.rosterUnits[3])==1)
           assert(v.absorbLV==2 and #v.imprints==1 and v.imprints[1].id=="volley")
        end
        local delta,p=transfer(head,v)
        assert(delta==t.gain and p.pending.id==t.id,"Unexpected level gain at "..i.." "..delta)
        assert(p.bonusFromVictimImprints==(t.prime and 1 or 0))
     end
     assert(#b.rosterUnits==1 and #head.imprints==#ids and head.absorbLV==level)
     for i,id in ipairs(ids)do assert(head.imprints[i].id==id and head.imprints[i].level==levels[i])end
     return {b=b,ui=ui}
   end
   local row=seeded(991,train)
   return row.b,row.ui
 end
 return spec,prepare,path
end
local function groups(sym,j)
 local other=sym..("0%d"):format(6+j)
 local owner=sym..("%02d"):format(8+j)
 local out={{"legend",other},{"prism",owner}}
 for _,id in ipairs({"volley","pierce","chill","revival","majesty","ruin","timeless","undying_soul"})do
    out[#out+1]={id,owner,id}
 end
 out[#out+1]={"majesty1",owner,"majesty",1}
 out[#out+1]={"soul1",owner,"undying_soul",1}
 return out
end

suites.grade_trials=function()
 return withGates({getEarlyBaseShieldEnabled=false,getComebackGuaranteedSpinEnabled=false,getBaseHPBonus=0,getMaxUnitBonus=3,getItemInventoryAdd=2},function()
    local out={cases={},plans={}}
    local source=donorTypes()
    for _,sym in ipairs({"W","A","S","M","H","D"})do
      for j=1,2 do
        for _,group in ipairs(groups(sym,j))do
           for _,input in ipairs({{25,31},{31,31},{35,31},{40,31},{40,100},{41,100},{45,100},{55,100}})do
              local w,lv=input[1],input[2]
              local k=table.concat({sym..j,group[1],lv},"/")
              local cfg,prepare,path=blueprint(group[2],lv,group[3],source,group[4])
              out.plans[k]={spec=cfg,path=path}
              local samples={}
              out.cases[k.."/"..w]=samples
              status("grade "..k.." "..w)
              for _,seed in ipairs({61,83,103,127})do
                 samples[#samples+1]=seeded(seed,formationTrial,cfg,w,lv,nil,seed,prepare)
              end
           end
        end
      end
    end
    return out
 end)
end
end
