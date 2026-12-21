-- Pure preparation choices. Each call takes today's board and roster, not a
-- game object or random generator. IDs are valid only for the current run.
do
local P={}
Expedition.policy=P
local grade={normal=1,advanced=2,special=2,rare=3,legendary=4,prism=5}
local carry={"majesty","lifesteal","earthquake","relentless","volley","poison","transfer","bash","brace","block","revival","shadow_clone","pierce"}
local recruit={"overlord","majesty","execute","relentless","transfer","earthquake","timeless","blind","lifesteal","volley"}
local control={"earthquake","blind","bash","relentless","volley","transfer"}
local knight={"majesty","earthquake","brace","lifesteal","bash","poison","shadow_clone","relentless","volley"}
local function count(u,key)
   if u then for _,m in ipairs(u.imprints)do if m.id==key then return m.level end end end
   return 0
end
P.count=count
local function rating(u)
   return (u.grade=="prism" and 20000 or 0)+grade[u.grade]*80+
      math.min(100,u.level)*10+u.rank*80+({A=10,W=9,S=6,M=8,D=7,H=3,Joker=5})[u.symbol]
end
local function owns(u,key)
   for _,v in ipairs(u.traits)do if v.id==key then return true end end
end
local function slots(u)
   if u.follower or owns(u,"14")then return 0 end
   return owns(u,"32")and 2 or 1
end
local function strength(u)
   return (u.grade=="prism"and u.symbol=="W"and 50000 or 0)+rating(u)+u.level
end
local function highest(list,value)
   local best,score
   for _,u in ipairs(list)do
      local w=value(u)
      if w and (not best or w>score)then best=u;score=w end
   end
   return best
end
-- Direct the next material order by the actual state of the control line.
-- A reserve competes with the last archer, so hold just one for this order.
local function objective(t)
   local a,h=t.seraph,t.hero
   if not t.ready or h.level<235 and h~=a then return "W","foundation"end
   local archers,area,blind=0,0,0
   for _,u in ipairs(t.paid)do
      if u~=h and u.symbol=="A"and (u.grade=="advanced"or u.grade=="rare")then
         archers=archers+1
         if count(u,"earthquake")>0 then area=area+1 end
         blind=blind+count(u,"blind")
      end
   end
   if archers<5 or blind<8 then return "A","archers"end
   if area<4 or (area<5 and not a)then return "W","earthquake"end
   if not a then return "A","seraph"end
   if count(a,"overlord")<3 then return "D","recruits"end
   if count(a,"majesty")<5 or area<5 then return "W","aura"end
   if blind<25 then return "A","blind"end
   if count(a,"overlord")<5 then return "D","power"end
   return "A","support"
end
function P.awaken(hand)
   local score={W11=8,W04=4,W01=6,W12=5,W27=5,W28=3,W02=4,W05=4,
      A08=8,A07=6,A11=5,A09=-3,A25=6,A24=4,A04=3}
   local best=1
   for i,id in ipairs(hand)do if (score[id]or 0)>(score[hand[best]]or 0)then best=i end end
   return best
end
function P.roster(v)
   local team={paid={},followers={},archers={},saved={},keep={},free=v.limit}
   for _,u in ipairs(v.units)do
      local group=u.follower and team.followers or team.paid
      group[#group+1]=u
   end
   local function lock(u,reason)
      if u and not team.keep[u.id]and slots(u)<=team.free then
         team.free=team.free-slots(u)
         team.keep[u.id]=reason
         return u
      end
   end
   local hero=highest(team.paid,function(u)
      if u.grade=="prism"and (u.symbol=="A"or u.symbol=="D") then return end
      local melee=u.symbol=="W"or u.symbol=="D"
      return strength(u)+(v.guard and melee and u.grade~="prism"and 140 or 0)
   end)
   local seraph=highest(team.paid,function(u)
      if u.grade=="prism"and u.symbol=="A"then return u.level end
   end)
   if v.successor then
      seraph=assert(highest(team.paid,function(u)
         if u.id==v.successor and u.grade=="prism"and u.symbol=="A"then return 1 end
      end),"Missing successor")
      hero=seraph
   elseif seraph and (not hero or hero.grade~="prism"and seraph.level>=hero.level)then hero=seraph end
   team.hero=lock(hero or team.paid[1],"carry")
   team.seraph=hero==seraph and seraph or lock(seraph,"seraph")
   team.ready=hero and (hero.grade=="prism"and hero.level>=95 or hero.level>=280)or false
   team.harvest=v.harvest
   team.guard=v.guard
   team.bastion=v.bastion
   team.knight=v.knight
   if v.harvest and hero and hero.level<31 then
      local previous=highest(team.paid,function(u)
         if u~=hero and u.level>=20 then return u.level end
      end)
      lock(previous,"guard")
   end
   local function donor(sym)
      local d=highest(team.paid,function(u)
         if not team.keep[u.id]and u.symbol==sym and u.grade~="prism"and u.level==1 and slots(u)<=team.free then
            return 10-grade[u.grade]-slots(u)
         end
      end)
      team.saved[sym]=lock(d,"seal")
   end
   if not seraph then
      local need=3
      for _,u in ipairs(team.paid)do
         if u.symbol=="D"and u.grade=="prism"and need>0 and lock(u,"overlord")then need=need-1 end
      end
   end
   if v.bastion then
      team.target,team.task=objective(team)
      if team.task~="support"then donor(team.target)end
   elseif hero and (not team.ready or not v.harvest and count(hero,"majesty")<2)then donor("W")end
   if team.ready and not v.bastion then
      if count(seraph,"overlord")<3 and (seraph or not v.harvest)then donor("D")end
      if not seraph then donor("A")end
      if not team.saved.W and not seraph and not team.saved.A and not team.saved.D then donor("W")end
   end
   local enough=team.ready and 7 or v.harvest and hero and hero.level>=(v.guard and 55 or 30)and 2 or 0
   local archers={}
   for _,u in ipairs(team.paid)do
      if u.symbol=="A"and (u.grade=="advanced"or u.grade=="rare")and not team.keep[u.id]then
         archers[#archers+1]=u
      end
   end
   local function value(u)
      return u.level+100*count(u,"earthquake")+40*count(u,"blind")+5*count(u,"bash")+
         (u.grade=="advanced"and 3 or 0)-40*slots(u)
   end
   table.sort(archers,function(a,b)
      local x,y=value(a),value(b)
      return x>y or x==y and a.id<b.id
   end)
   for _,u in ipairs(archers)do
      if #team.archers<enough and lock(u,"support")then team.archers[#team.archers+1]=u end
   end
   if v.bastion and hero and count(hero,"earthquake")>0 then
      local unarmed=false
      for _,u in ipairs(team.archers)do
         if count(u,"earthquake")==0 then unarmed=true end
      end
      if not unarmed and #team.archers<5 then
         for _,u in ipairs(team.paid)do
            if u.signature=="earthquake"and team.free>1 then lock(u,"earthquake")end
         end
      end
   end
   return team
end
-- Only used by the explicit comparison arms. Both reach the same decision
-- after trimming, before placement. Requiring a previous kill or recruit here
-- would systematically exclude the cases with severe competition.
function P.handoff(t)
   local a,h=t.seraph,t.hero
   if not a or not h or a==h or h.owner~="W09"or a.owner~="A09"then return end
   if count(a,"overlord")<1 or a.level<95 then return end
   local m=count(a,"majesty")
   if m==0 or m+1<count(h,"majesty")then return end
   return {receiver=a.id,victim=h.id,reason="handoff",imprints=recruit}
end
function P.match(t,sym)
   local d=t.saved[sym]or highest(t.paid,function(u)
      if not t.keep[u.id]and u.symbol==sym and u.grade~="prism"and u.level==1 then
         return -rating(u)
      end
   end)
   return d and d.id
end
function P.spin(v,t)
   local target="W"
   if v.harvest then
      if t.target then target=t.target
      elseif t.ready then
         if not t.seraph then target="A"
         elseif count(t.seraph,"overlord")<3 then target="D"
         elseif #t.archers<5 then target="A"
         else target="W"end
      end
      local bet=v.spore and v.gold>=v.price+350 and v.used<=v.limit and 2 or 1
      return {target=target,task=t.task,donor=P.match(t,target),bet=bet,ban={"S","W","M","H","A","D"}}
   end
   if t.ready then
      local function viable(sym)
         return t.saved[sym]and v.grid:find(sym,1,true)and v.seal and v.double and v.gold>=v.price+200
      end
      if viable("D")then target="D"
      elseif viable("A")then target="A"
      elseif not t.saved.W then
         if t.saved.D then target="D"
         elseif not t.seraph then target="A"
         elseif count(t.seraph,"overlord")<3 then target="D"
         elseif count(t.seraph,"majesty")<5 or #t.archers>=5 then target="W"
         else target="A"end
      end
   end
   local d=t.saved[target]
   return {target=target,donor=d and d.id,ban={"S","H","M","W","A","D"}}
end
local function recipient(t,d)
   local key=d.signature
   local hero,b=t.hero,t.seraph
   if b and key=="overlord"then return b,recruit end
   if b and key=="majesty"and (t.harvest or count(hero,key)>=2 or count(b,key)==0)then return b,recruit end
   if b and (key=="execute"or key=="relentless"or key=="transfer"and count(b,key)<4)then
      return b,recruit
   end
   if key=="earthquake"or key=="blind"or key=="bash"then
      local a=highest(t.archers,function(u)
         local n=count(u,key)
         if key=="earthquake"and n>0 or n>=5 then return end
         if key=="bash"and u.grade=="advanced"and count(u,"blind")>0 then return end
         return -n*5000+math.min(u.level,25)*10+count(u,"earthquake")
      end)
      if a and (key~="earthquake"or count(hero,key)>0 or hero==b)then return a,control end
   end
   if b and b.level<31 and t.ready then return b,recruit end
   local weak=highest(t.archers,function(u)
      if u.level<(u.grade=="advanced"and 14 or 18)then return -u.level end
   end)
   if weak and (t.ready or not t.harvest)and (key=="brace"or key=="self_destruct"or key=="overdrive"or key=="pierce")then
      return weak,control
   end
   if t.knight and hero.grade~="prism"and hero~=b then return hero,knight end
   if hero==b or t.bastion and b and t.ready and hero.level>680 and key~="lifesteal"and
      (key~="transfer"or count(b,"transfer")<4)then return b,recruit end
   return hero,carry
end
function P.absorb(v,t,donor,deploy)
   if not t.hero then return end
   local candidates={}
   for _,u in ipairs(t.paid)do
      if u~=t.hero and (u.id==donor or not donor and not t.keep[u.id])then
         candidates[#candidates+1]=u
      end
   end
   local floor=t.ready and 0 or t.harvest and not t.guard and t.hero.level>=15 and 2 or 4
   if t.knight and not t.ready and t.hero.level>=12 then floor=6 end
   local d=highest(candidates,function(u)
      if t.knight and not t.ready and u.signature=="earthquake"and count(t.hero,u.signature)==0 then return 5000 end
      if t.knight and t.hero.grade~="prism"and u.signature=="brace"and count(t.hero,"brace")<5 then return 3000 end
      return -rating(u)
   end)
   if not d then return end
   if not donor and v.used<= (deploy and floor or v.limit)then
      if not (deploy and t.knight and not t.ready and d.signature=="earthquake"and count(t.hero,d.signature)==0)then return end
   end
   local a,order=recipient(t,d)
   assert(a and a~=d and not d.follower)
   return {victim=d.id,receiver=a.id,imprints=order,reason=donor and "reserve"or deploy and "train"or"capacity"}
end
function P.position(t,u,index)
   if u.follower then return 390,({210,176,242,195})[1+(index-1)%4]end
   if t.guard and not t.ready and u~=t.seraph then
      local ranged=u.symbol=="M"or u.symbol=="A"or u.symbol=="Joker"
      if u==t.hero then return ranged and 319 or 373,209 end
      return ranged and 306 or 390,176+33*((index-1)%3)
   end
   if u==t.hero and u~=t.seraph then return 380,209 end
   if u==t.seraph then return 362,209 end
   if t.keep[u.id]=="support"then
      return 357-40*math.floor((index-1)/3),176+33*((index-1)%3)
   end
   return 295-20*math.floor((index-1)/3),183+24*((index-1)%3)
end
end
