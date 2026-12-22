-- Absorb a donor which previously absorbed other units. The signature
-- offered to the new recipient and the level value of previous imprints
-- are distinct. Both follow the installed offer and drop handlers.
do
local function collect(b)
 local a,v=b.rosterUnits[1],b.rosterUnits[2]
 a.x=135;a.y=180
 local sample={donor=take(v,"sym grade rank absorbLV"),held={},before=a.absorbLV}
 for j,i in ipairs(v.imprints or {})do
    sample.held[j]=take(i,"id level rarity")
 end
 local p=resolveVictim(b,a,v)
 sample.signature=p.pending.id
 sample.preview=p.totalAbsorbLvGain
 sample.bonus=p.bonusFromVictimImprints
 sample.level=p.bonusFromVictimLevel
 sample.final=a.absorbLV
 sample.left=p.left
 sample.received=take(a.imprints[1],"id level rarity")
 return sample
end
local function chain(donors)
 local spec={{"W","prism"},{"A","prism"}}
 for _,donor in ipairs(donors)do spec[#spec+1]=donor end
 local b=lineup(spec)
 local u=b.rosterUnits[2]
 for j=1,#donors do
    for i,x in ipairs(b.rosterUnits)do x.x=850;x.y=350 end
    u.x=145;u.y=210
    resolveVictim(b,u,b.rosterUnits[3])
 end
 return collect(b)
end
suites.carry_value=function()
 local input=donorTypes()
 local out={chains={},swaps={},sets={}}
 for _,id in ipairs(sortedKeys(input))do
    local rows={};out.chains[id]=rows
    local instances={}
    for n=1,5 do
       instances[n]=input[id];rows[n]=chain(instances)
    end
 end
 -- Isolate the stored rarity and level on one ID, then repeat using
 -- each other source grade. Most off-diagonal cases are artificial.
 local ids={"brace","bash","self_destruct","shrink","earthquake","majesty"}
 for _,key in ipairs(ids)do
    local source=input[key]
    for _,rarity in ipairs(grades)do
       for _,lv in ipairs({1,3,5})do
          local b=donorField()
          local v=b.rosterUnits[2]
          local imp=copy(UIImp.getImprintFromUnit({sym=source[1],grade=source[2]}))
          imp.rarity=rarity;imp.level=lv
          v.imprints={imp};v.absorbLV=10
          table.insert(out.swaps,collect(b))
       end
    end
 end
 -- Five mixed inherited imprints, including at least one high-rarity
 -- input. Positions deliberately change across input sets.
 for _,order in ipairs({{"brace","bash","self_destruct","earthquake","majesty"},
               {"majesty","ruin","poison","lifesteal","revival"},
               {"timeless","undying_soul","colossus_descent","majesty","ruin"},
               {"shrink","transfer","pierce","revival","overlord"}})do
   for n=1,5 do
     local list={}
     for _,id in ipairs(order)do for i=1,n do list[#list+1]=input[id]end end
     table.insert(out.sets,chain(list))
   end
 end
 return out
end
end
