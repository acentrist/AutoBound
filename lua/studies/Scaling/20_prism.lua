-- Change only one input between contacts. The two proportional HP
-- settings keep the target at 60% to avoid conditioning on an HP gate.
do
local q=Scaling
local settings={
   {"reference",1e8,6e7,1000},
   {"both_hp",1e10,6e9,1000},
   {"max_hp",1e10,6e7,1000},
   {"current_hp",1e8,9e7,1000},
   {"attack",1e8,6e7,2000},
}
local function contact(owner,keys,picks,w,v,form)
   -- Provide a partner for conditional bonuses, mirror spells and extra
   -- spear casts. Its attacks remain separate from the owner's trace.
   local helper=owner:match("^[DA]")and"W02"or"A01"
   local b=q.roster({form or owner,helper})
   b.rosterUnits[1].awakening=copy(picks)
   local actors,e=q.start(b,w)
   local u,a=actors[1],actors[2]
   if form then assert(u.rank==form.rank,"Rank drift "..owner)else q.active(u,owner,keys)end
   local r={owner=owner,choices=keys,helper=helper,wave=w,condition=v[1],atk=v[4],
            kind=e.kind,boss=not not e.isBoss,stage=A.stage(u)or 0,skills=skillIds(u)}
   FX.protect(e,v[2]);e.hp=v[3]
   FX.protect(u,1e6);FX.protect(a,1e6)
   b._waveTimeAcc=0
   return q.trace(b,e,u,a,r,540,function(i)
      u.x=433;u.y=240;u.dmg=v[4]
      a.x=422;a.y=240;a.dmg=101
      e.x=454;e.y=240;e.stunT=3;e.blindT=3
      if i==24 then q.ready(u)end
      if i==144 then q.ready(a)end
   end)
end

local function measure(emit,group,owner,slot,keys,form)
   local picks
   if not form then picks=q.picks(owner,keys)end
   for _,w in ipairs({1,1000})do
      for _,v in ipairs(settings)do
         if group=="prism"or v[1]=="reference"or v[1]=="both_hp"or v[1]=="attack"then
            local key=group.."/"..owner.."/"..slot.."/"..w.."/"..v[1]
            emit(key,contact,owner,keys,picks,w,v,form)
         end
      end
   end
end

function q.prisms(emit)
   local covered={}
   for _,owner in ipairs(sortedKeys(module("data.awakening").units))do
      local def=module("data.awakening").units[owner]
      if def.grade=="prism"then
         local pool=copy(A.pool(awakenedUnit(def)))
         table.sort(pool)
         local plans={{}}
         -- Cover each owner/effect pair at stage III in as few hands as
         -- possible. Overlap the final group when the pool is uneven.
         for j=1,#pool,3 do
            local k=math.min(j,#pool-2)
            plans[#plans+1]={pool[k],pool[k+1],pool[k+2]}
         end
         for slot,keys in ipairs(plans)do
            for _,k in ipairs(keys)do covered[k]=true end
            measure(emit,"prism",owner,slot,keys)
         end
      end
   end

   -- Use a new non-Prism class only once unless it has more than three
   -- effects still outstanding. Fill the hand using its legal pool.
   for _,owner in ipairs(sortedKeys(module("data.awakening").units))do
      local def=module("data.awakening").units[owner]
      if def.grade~="prism"then
         local pool=copy(A.pool(awakenedUnit(def)))
         table.sort(pool)
         local due={}
         for _,key in ipairs(pool)do
            if not covered[key]then due[#due+1]=key;covered[key]=true end
         end
         local slot=0
         for j=1,math.max(1,#due),3 do
            local seen,keys={},{}
            local function add(key)
               if not seen[key]and #keys<3 then keys[#keys+1]=key;seen[key]=true end
            end
            for k=j,math.min(j+2,#due)do add(due[k])end
            for _,key in ipairs(pool)do add(key)end
            slot=slot+1
            measure(emit,"class",owner,slot,keys)
         end
      end
   end

   -- Rank two has its own skill set. Only Joker also has a rank-one skill.
   visitForms(function(code,sym,grade,rank,choice)
      if rank==2 or (rank==1 and sym=="Joker")then
         measure(emit,"form",code,1,{},{sym=sym,grade=grade,rank=rank,key=choice and choice.id})
      end
   end)
end
end
