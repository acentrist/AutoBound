-- Exercise every spare family after the line has formed. No future draw,
-- gameplay callback or RNG is available to this VM.
local T,B=Expedition.transfer,Expedition.book
local function body(id,key,level,owner,marks)
   local root=B.forms[B.families[key]]
   local u={id=id,grade=root.grade,symbol=root.symbol,signature=root.signature,rank=owner and 3 or 1,
            level=level,owner=owner,traits={},imprints={}}
   for _,m in ipairs(marks or {})do
      u.imprints[#u.imprints+1]={id=m[1],level=m[2]}
   end
   return u
end
local function field()
   local hero=body(41,"W/prism",1743,"W09",{{"transfer",5},{"majesty",1},{"earthquake",1},
                                         {"lifesteal",5},{"volley",5}})
   local leader=body(32,"A/prism",58365,"A09",{{"transfer",4},{"majesty",5},{"relentless",5},
                                              {"execute",5},{"overlord",5}})
   local v={units={hero,leader},used=8,limit=8,harvest=true,guard=true,knight=true,bastion=true,
            seal=true,hammer=true,double=true,price=100,gold=350,grid="WDAMSWAHD",wave=1000}
   v.context=V.context(v.wave,{},false,{})
   for i=1,6 do
      v.units[i+2]=body(i+100,"A/advanced",16+i,"A03",{{"blind",5},{"earthquake",1}})
   end
   for i=1,4 do v.units[i+8]={id=200+i,follower=true}end
   return v,hero,leader
end
local function check(v,task,target)
   local t=V.roster(v)
   local a=F.supply(v,t)
   assert(a.task==task and a.target==target and not a.donor,task.." vs "..a.task)
   return t
end
local function allSpare()
   local n=0
   for key in pairs(B.families)do
      for trait=0,32 do
         local v,h,a=field()
         local d=body(999,key,1)
         if trait>0 then d.traits[1]={id=("%02d"):format(trait)}end
         v.units[13]=d;v.used=v.used+T.cost(d)
         local t=V.roster(v)
         local freeArcher=trait==14 and (key=="A/advanced"or key=="A/rare")
         assert(t.task=="support"and #t.archers==(freeArcher and 7 or 6)and t.hero==h and t.seraph==a,key.."/"..trait)
         local order=V.absorb(v,t,nil,true)
         if freeArcher then
            assert(not order and t.keep[d.id]=="support")
            assert(F.supply(v,t).task=="earthquake")
         else
            assert(order and order.victim==d.id,key)
            local host=(d.signature=="lifesteal"or d.signature=="transfer")and h or a
            assert(order.receiver==host.id,key.." unexpected host "..order.receiver)
            local op,slot=F.imprint(host,d,order.imprints,t.context)
            local out,yield=T.apply(host,d,op,slot)
            assert(yield.kind=="convert"and out.level>host.level,key.." overwrote a final imprint")
            for i,x in ipairs(host.imprints)do
               assert(x.id==out.imprints[i].id and x.level==out.imprints[i].level)
            end
         end
         n=n+1
      end
   end
   assert(n==31*33)
end
allSpare()
local v,h,a=field()
check(v,"support","A")
a.imprints[3].level=4
check(v,"relentless","D")
a.imprints[1].level=3
check(v,"transfer","M")
a.imprints[4].level=4
check(v,"execute","D")
v.units[8].imprints[1].level=1
check(v,"blind","A")
v.units[8].imprints[2]={id="brace",level=1}
check(v,"earthquake","W")
local w=body(999,"W/legendary",1)
v.units[13]=w;v.used=9
local team=V.roster(v)
local action=V.absorb(v,team,nil,true)
assert(action.victim==w.id and action.receiver==106)
local archer=v.units[8]
local op,slot=F.imprint(archer,w,action.imprints,team.context)
local result=T.apply(archer,w,op,slot)
assert(T.mark(result,"earthquake")==1 and T.mark(result,"blind")==1)
v.units[8]=result;v.units[13]=nil;v.used=8
check(v,"blind","A")
