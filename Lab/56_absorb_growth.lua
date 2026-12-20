suites.absorb_growth=function()
 -- One large input, compared offline against many small inputs.
 local out={}
 for k,d in pairs(module("data.awakening").units)do
  if d.grade=="prism" or k=="W01" then
   local row={};out[k]=row
   for _,count in ipairs({1,2,3,6,10,15,28,29,30,31,40,59,60,99,100,199,200,201,300,500,1000})do
    local b=lineup({{d.sym,d.grade,3,d.key},{"W","normal"}})
    local a,v=b.rosterUnits[1],b.rosterUnits[2]
    v.absorbLV=math.max((count-1)*3,1)
    local base=copy(a.stats)
    local t=resolveVictim(b,a,v)
    local after=copy(a.stats)
    row[#row+1]={n=count,base=base,after=after,lv=a.absorbLV}
   end
  end
 end
 return out
end
suites.absorb_conversion=function()
 local out={}
 for _,s in ipairs({"normal","advanced","rare","legendary","prism","special"})do
  local b,u=lineup({{"W","normal"},{s=="special"and"Joker"or"A",s}})
  local a,v=b.rosterUnits[1],b.rosterUnits[2]
  local d={};out[s]=d
  local insert=lineup({{"W","normal"},{"W","normal"}})
  resolveVictim(insert,insert.rosterUnits[1],insert.rosterUnits[2])
  a.imprints[1]=insert.rosterUnits[1].imprints[1]
  local x=resolveVictim(b,a,v,"convert",1)
  d.r=x
 end
 return out
end
