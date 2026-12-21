-- Single-effect contacts at the natural gatekeeper HP. Use a supplied
-- battle time in this experiment only. Never set time in a campaign.
do
local function contact(c,key,t)
   local mark=key=="poison"or key=="ruin"
   local owner=mark and "W09"or key
   local b,list=late.scene({{owner,mark and key or nil}},1000,c)
   local x,e=list[1],late.single(b)
   local r={tag=key,owner=owner,wave=1000,entry=t,atk=1000,boss=late.enemies(e),
      scale=E.poisonScale(b),inputs={},defended={},hits={},transactions={},ticks=520}
   assert(e.isBoss and e.hp==e.maxhp)
   FX.protect(x,1e30)
   b._waveTimeAcc=t
   local i=0
   local function hooks(watch)
      watch(E,"modifyDamageToEnemy",function(field,target,source,n,opts)
         if field==b and target==e then
            local a=FX.event(i,n,opts)
            a.owner=source==x
            a.mult=Z.overtime.damageMul(b)
            a.time=b._waveTimeAcc
            r.inputs[#r.inputs+1]=a
         end
      end)
      watch(X,"notifyEnemyDamaged",function(target,source,n)
         if target==e then
            r.defended[#r.defended+1]={tick=i,n=n,owner=source==x}
         end
      end)
      watch(A,"afterDamage",function(field,source,target,n,opts)
         if field==b and target==e then
            local a=FX.event(i,n,opts)
            a.owner=source==x
            r.hits[#r.hits+1]=a
         end
      end)
   end
   observed(hooks,function()
      for j=1,r.ticks do
         i=j
         x.x=439;x.y=240;x.dmg=r.atk
         e.x=454;e.y=240
         if i==24 and not mark then x.skill.cdT=x.skill.cd;x.skill.ready=true end
         local hp,n,m=e.hp,#r.inputs,#r.hits
         b:update(1/60)
         if #r.inputs>n or #r.hits>m or e.hp~=hp then
            local p={tick=i,before=hp,after=e.hp,loss=hp-e.hp,ni=#r.inputs-n,nh=#r.hits-m}
            r.transactions[#r.transactions+1]=p
         end
         assert(b.mode=="battle" and x.hp>0 and e.hp>0,"Contact ended early")
      end
   end)
   r.final=e.hp;r.exit=b._waveTimeAcc
   return r
end
late.register("pulses",function(c)
   local out={}
   for _,key in ipairs({"W06","S02","S07","ruin","poison"})do
      for _,t in ipairs({0,300,416})do
         local id=key.."/"..t
         status("pulses "..id)
         love.event.pump()
         out[id]=seeded(2417,contact,c,key,t)
      end
   end
   return out
end)
end
