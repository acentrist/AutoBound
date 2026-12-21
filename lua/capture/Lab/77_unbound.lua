-- Artificial assignments for catalog entries without a direct donor.
do
local function measureEntry(key,kind,id,level)
 local assigned={}
 if level>0 then
   local def=assert(C.imprint.definitions[id])
   assigned[1]={id=id,level=level,maxLevel=#def.levels,rarity="normal",stats=copy(def.levels[level].stats)}
 end
 local r,a=measureCombat(key,assigned,kind,360)
 local x={actor=r.actor,level=r.lv,ticks=r.ticks,net=r.netLoss,damage=r.damage,skill=r.skill,loss=r.hp-r.unit.hp,
          stored={},finish=take(r.unit,"hp maxhp _battleTaken _battleTakenShield _battleHealed _battleDeaths")}
 for i,t in ipairs(a.imprints or {})do x.stored[i]=slotInfo(t)end
 if a.skill then x.range=take(a.skill,"range radius maxTargets aoeRadius width height distance")end
 return x
end
suites.unbound_test=function()
 local out={}
 for _,key in ipairs(sortedKeys(module("data.awakening").units))do
    if module("data.awakening").units[key].grade=="prism"then
       for _,kind in ipairs({"single","crowd"})do
          local row={}
          out[key.."/"..kind]=row
          row.base=seeded(983,measureEntry,key,kind,nil,0)
          for _,id in ipairs({"fortify","amplify"})do
             row[id]=seq(1,5,function(lv)return seeded(983,measureEntry,key,kind,id,lv)end)
          end
       end
    end
 end
 return out
end
end
