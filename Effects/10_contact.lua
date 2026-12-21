-- Private contacts. Keep current HP high so a target can outlive its status.
-- Never use raised HP, fixed positions or prescheduled casts in an expedition.
local FX={}
do
function FX.protect(x,hp)
   x.hp=hp;x.maxhp=hp;x._baseMaxHP=hp
end
local labels={"bleed","burn","chill","blind","stun","earthquake","fear","shrink","bound",
   "bind","frost","freeze","frozen","glacial","silenc","seal","judgment","charm","wound",
   "deadly","bullet","marksman","damageTaken","vulner","amplif","shatter","penalty","slow",
   "bramble","prison","poison","root","weak","debuff","expose","mark","airborne","skyward","unity","necklace","hunt"}
function FX.relevant(e)
   local changes={}
   for k,v in pairs(e)do
      if type(k)=="string" and (type(v)=="table" or v==true or type(v)=="number" and v>0)then
         local name=k:lower()
         for _,term in ipairs(labels)do
            if name:find(term:lower(),1,true)then
               if type(v)=="table"then
                  local metrics={}
                  for a,x in pairs(v)do
                     if type(a)=="string" and (type(x)=="number"or type(x)=="boolean")then metrics[a]=x end
                  end
                  changes[k]=metrics
               else changes[k]=v end
               break
            end
         end
      end
   end
   return changes
end
function FX.sample(r,e,i)
   for k,v in pairs(FX.relevant(e))do
      local d=r.states[k]
      if not d then
         d={start=i,count=0,value=v}
         r.states[k]=d
      end
      d.count=d.count+1;d.last=i
      if type(v)=="number"then d.high=math.max(d.high or 0,v)end
   end
end
function FX.event(i,n,o)
   local x={tick=i,n=n}
   for k,v in pairs(o or{})do
      if type(k)=="string" and (v==true or type(v)=="number")then x[k]=v end
   end
   return x
end

function FX.contact(c,w,owner,mark,atk,cap)
   local b,l=late.scene({{owner,mark}},w,c)
   local x,e=l[1],late.single(b)
   local r={wave=w,owner=owner,mark=mark,atk=atk,cap=cap,kind=e.kind,boss=not not e.isBoss,
      original=late.enemies(e),states={},inputs={},hits={},losses={},hurts={},casts={},starts={},scale=E.poisonScale(b)}
   FX.protect(x,1e21);FX.protect(e,cap)
   local i=0
   local function hook(watch)
      watch(E,"modifyDamageToEnemy",function(field,t,u,n,o)
         if field==b and t==e then
            local event=FX.event(i,n,o)
            event.owner=u==x
            r.inputs[#r.inputs+1]=event
         end
      end)
      watch(A,"afterDamage",function(field,u,t,n,o)
         if field==b and t==e then r.hits[#r.hits+1]=FX.event(i,n,o)end
      end)
      watch(A,"onHurt",function(field,u,t,n,o)
         if field==b and u==x then r.hurts[#r.hurts+1]=FX.event(i,n,o)end
      end)
      watch(A,"enemySkillBegin",function(field,v)
         if field==b and v==e then r.casts[#r.casts+1]=i end
      end)
      watch(A,"skillBegin",function(u)
         if u==x then r.starts[#r.starts+1]=i end
      end)
   end
   observed(hook,function()
      for j=1,520 do
         i=j;x.x=439;x.y=240;x.dmg=atk;e.x=454;e.y=240
         if i==24 and not mark and x.skill then
            x.skill.cdT=x.skill.cd;x.skill.ready=true
         end
         local initial=e.hp
         b:update(1/60)
         if initial~=e.hp then r.losses[#r.losses+1]={tick=i,loss=initial-e.hp}end
         FX.sample(r,e,i)
         if b.mode~="battle"then break end
      end
   end)
   r.ticks=i;r.final=e.hp
   return r
end
end
