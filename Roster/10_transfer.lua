-- Pure roster arithmetic. A supplied identity refers to one physical body.
-- A rank threshold unlocks an option. It never grants a trait or an awakening.
do
local B=assert(Expedition.book)
local T={}
Expedition.transfer=T

function T.family(u)
   return assert(B.families[u.symbol.."/"..u.grade],"Unknown family")
end

function T.form(u)
   assert(not u.follower,"A follower cannot transfer")
   local root=T.family(u)
   local key=u.form
   if not key then
      if u.rank==1 then key=root
      elseif u.rank==2 then key=B.classes[u.class]
      elseif u.rank==3 then key=B.owners[u.owner]end
   end
   local f=assert(B.forms[key],"Missing branch identity for "..root)
   assert(f.symbol==u.symbol and f.grade==u.grade and f.rank==u.rank,"Form mismatch")
   return f
end

function T.trait(u,k)
   for _,tr in ipairs(u.traits or {})do
      if tr.id==k then return tonumber(tostring(tr.value or ""):match("%d+"))or 1 end
   end
   return 0
end

function T.cost(u)
   if u.follower or T.trait(u,"14")>0 then return 0 end
   return T.trait(u,"32")>0 and 2 or 1
end

function T.capacity(u)
   return assert(B.slots[u.grade])
end

function T.signature(u)
   local key=B.forms[T.family(u)].signature
   assert(not u.signature or u.signature==key,"Donor signature changed")
   return key
end

function T.mark(u,id)
   for j,m in ipairs(u.imprints)do if m.id==id then return m.level,j end end
   return 0
end

function T.inheritance(v)
   assert(v.level>0 and math.floor(v.level)==v.level and #v.imprints<=T.capacity(v))
   local total=0
   for _,m in ipairs(v.imprints)do
      assert(m.level>=1 and m.level<=5 and math.floor(m.level)==m.level)
      local grade=assert(m.rarity or B.grades[m.id],"Unknown stored rarity")
      total=total+m.level+assert(B.inherited[grade])
   end
   return total,math.floor(v.level/3),T.trait(v,"12")
end

function T.copy(u)
   local x={}
   for k,v in pairs(u)do x[k]=v end
   return x
end

-- Enumerate only the choices that actually open a prompt. For each one
-- construct an order understood by Journey.consume and the replay adapter.
-- The empty order always selects conversion on a full, distinct hand.
function T.requests(a,d)
   assert(a.id~=d.id and not a.follower and not d.follower,"Illegal participants")
   local tag=T.signature(d)
   if #a.imprints<T.capacity(a) or T.mark(a,tag)>0 then return {{order={}}}end
   local actions={{request="convert",order={}}}
   for i,old in ipairs(a.imprints)do
      local order={tag}
      for j,m in ipairs(a.imprints)do
         if i~=j then order[#order+1]=m.id end
      end
      actions[#actions+1]={request="replace",slot=i,removed=old.id,order=order}
   end
   return actions
end

-- The user request can be nil, replace(slot) or convert. The automatic
-- conversion on a sixth copy occurs even when there was no prompt.
function T.apply(a,d,request,slot)
   assert(not (a.follower or d.follower) and a.id~=d.id,"Illegal participants")
   local tag=T.signature(d)
   local n,index=T.mark(a,tag)
   local imprints={}
   local limit=T.capacity(a)
   assert(#a.imprints<=limit and n>=0 and n<=5)
   for j,m in ipairs(a.imprints)do imprints[j]=m end
   local kind
   if n>0 or #imprints<limit then
      assert(not request and not slot,"Unexpected prompt")
      if n==5 then kind="convert"
      elseif n>0 then
         kind="upgrade"
         imprints[index]=T.copy(imprints[index])
         imprints[index].level=n+1
      else
         kind="insert"
         imprints[#imprints+1]={id=tag,level=1}
      end
   elseif request=="replace"then
      assert(imprints[slot],"Invalid replacement")
      kind="replace"
      imprints[slot]={id=tag,level=1}
   else
      assert(request=="convert" and not slot,"Unresolved prompt")
      kind="convert"
   end
   local retained,levels,lunch=T.inheritance(d)
   local increase=1+retained+levels+lunch
   local bonus=kind=="convert"and assert(B.conversion[d.grade])or 0
   local u=T.copy(a)
   u.level=a.level+increase+bonus
   u.imprints=imprints
   return u,{signature=tag,kind=kind,held=retained,body=levels,lunch=lunch,
             preview=increase,conversion=bonus,net=increase+bonus,
             gold=T.trait(d,"18"),essence=T.trait(d,"13"),freed=T.cost(d)}
end

function T.promoted(u,key)
   local f=T.form(u)
   local nextForm=assert(B.forms[key])
   assert(nextForm.parent==f.code and u.level>=nextForm.minimum,"Promotion not available")
   local x=T.copy(u)
   x.form=key;x.rank=nextForm.rank;x.owner=nextForm.owner;x.class=nil
   return x
end

-- Enumerate only the successors permitted by the current branch. This
-- projects the measured base class and retains today's attached traits.
function T.reachable(u)
   local f=T.form(u)
   local out={}
   local function visit(x,form)
      local more=false
      for _,key in ipairs(form.children)do
         local child=B.forms[key]
         if x.level>=child.minimum then
            visit(T.promoted(x,key),child);more=true
         end
      end
      if not more then out[#out+1]=x end
   end
   visit(u,f)
   return out
end

function T.stats(u)
   local f=T.form(u)
   local n=math.max(0,u.level-1)
   local full=math.min(n,29)
   local g=full+0.5*math.max(0,n-29)
   local speed=full+0.5*math.min(170,math.max(0,n-29))+0.1*math.max(0,n-199)
   -- This is a class baseline. Actual HP rounds at each transfer.
   return {hp=f.hp*(1+0.015*g),attack=f.attack*(1+0.010*g),rate=(1+0.005*speed)/f.period,
           reach=f.reach,ranged=f.reach>=100}
end
end
