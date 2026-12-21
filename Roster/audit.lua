-- Offline assertions on past intakes and all directed form pairs.
do
local T,B=Expedition.transfer,Expedition.book
function checkTransfers(sample)
   for i,x in ipairs(sample)do
      local a,info=T.apply(x.before,x.victim,x.request,x.slot)
      local b=x.after
      assert(a.level==b.level and a.id==b.id and #a.imprints==#b.imprints,"Level/count drift "..i)
      assert(info.signature==x.tag and info.held==x.fromDonorImprints and info.body==x.fromDonorLevel and
             info.lunch==x.extra and info.preview==x.preview and info.gold==x.gold and info.essence==x.gain,
             "Transfer accounting "..i)
      for j,y in ipairs(a.imprints)do
         assert(y.id==b.imprints[j].id and y.level==b.imprints[j].level,"Slot drift "..i)
      end
   end
end

function checkGraph(list)
   local count=0
   local function unit(f,id)
      return {id=id,symbol=f.symbol,grade=f.grade,level=f.minimum,form=f.code,rank=f.rank,
              imprints={},traits={}}
   end
   for _,code in ipairs(list)do
      local f=assert(B.forms[code])
      local u=unit(f,1)
      assert(T.form(u)==f and T.cost(u)==1 and T.capacity(u)==f.slots)
      assert(T.stats(u).ranged==(f.reach>=100))
      for _,other in ipairs(list)do
         local g=assert(B.forms[other])
         local v=unit(g,2)
         local a,r=T.apply(u,v)
         assert(#u.imprints==0 and #v.imprints==0 and a.level==u.level+1+math.floor(g.minimum/3))
         assert(r.signature==g.signature and a.imprints[1].level==1)
         local copies={}
         for j=1,4 do a=T.apply(a,v)end
         for _,x in ipairs(a.imprints)do copies[x.id]=x.level end
         local b,s=T.apply(a,v)
         assert(a.imprints[1].level==5 and copies[g.signature]==5 and s.kind=="convert")
         assert(b.level==a.level+1+math.floor(g.minimum/3)+B.conversion[g.grade])
         for _,p in ipairs(T.reachable(b))do
            assert(p.rank>=u.rank and p.level==b.level and T.form(p).family==f.family)
         end
         count=count+1
      end
   end
   assert(count==155*155,"Missing directed pairs")
end
end
