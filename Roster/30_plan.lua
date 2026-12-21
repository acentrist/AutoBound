-- Compare holding with every affordable one-way transfer on the current
-- roster. A second step is searched only across an actual promotion gate.
do
local V,T,P,C,B=Expedition.vanguard,Expedition.transfer,Expedition.policy,Expedition.choices,Expedition.book
local min,max=math.min,math.max
local front={"majesty","earthquake","revival","lifesteal","block","brace","bash","shadow_clone","relentless",
             "blind","volley","transfer","execute","poison","timeless","chill","pierce","overdrive"}
local back={"majesty","earthquake","blind","transfer","bash","relentless","volley","skyward_strike",
            "execute","timeless","chain","poison","lifesteal","pierce"}
local seraph={"overlord","majesty","execute","relentless","transfer","earthquake","timeless","blind"}
local phantom={"majesty","lifesteal","earthquake","relentless","volley","poison","transfer","bash","brace"}
local function order(p)
   local u=p.u
   if u.grade=="prism"then
      if u.symbol=="A"then return seraph end
      if u.symbol=="W"then return phantom end
   end
   return p.ranged and back or front
end

local function rank(u,c)
   local actor=V.actor(u,c)
   return .52*actor.personal+.48*V.lookahead(u,c)+
          (u.grade=="prism"and u.symbol=="W"and 10000 or 0)
end

local function better(x,y)
   if not y then return true end
   if x.score~=y.score then return x.score>y.score end
   if x.receiver~=y.receiver then return x.receiver<y.receiver end
   if x.victim~=y.victim then return x.victim<y.victim end
   return false
end

local function eligible(t,d,mandatory)
   if d.follower or T.cost(d)==0 then return false end
   if t.protected[d.id] then return false end
   if d==t.reserve and not mandatory and not t.context.pressure then return false end
   return true
end

local function locations(t)
   local frontLine,rear={},{}
   for _,u in ipairs(t.paid)do
      local p=V.actor(u,t.context)
      local side=p.ranged and rear or frontLine
      side[#side+1]=p
   end
   local function compare(a,b)
      if a.wall~=b.wall then return a.wall>b.wall end
      return a.id<b.id
   end
   table.sort(frontLine,compare);table.sort(rear,compare)
   local xy={}
   local function place(line,x,step)
      for i,p in ipairs(line)do
         local col=math.floor((i-1)/3)
         local row=(i-1)%3+1
         xy[p.id]={x+step*col-(row==1 and 0 or 6),({209,176,242})[row]}
      end
   end
   place(frontLine,394,-29);place(rear,304,-26)
   return xy
end

local function reserve(v,t)
   local c=t.context
   if not v.seal or #t.paid<2 then return end
   local best,top
   for _,u in ipairs(t.paid)do
      if u~=t.hero and not t.protected[u.id] and u.level==1 and T.cost(u)>0 and
         (u.grade=="normal"or u.grade=="advanced")and (u.symbol=="W"or not v.hammer)then
         local p=V.actor(u,c)
         local pts=({W=125,A=52,S=50,M=38,H=30,D=20})[u.symbol] or 0
         local val=pts-p.personal*.55+(u.grade=="normal"and 16 or 0)
         if not best or val>top then best,top=u,val end
      end
   end
   return best
end

-- A promotion can take several waves. Keep one affordable future protector
-- through that interval if its projected front line improves on today's.
-- A new candidate must compete with already trained defenders as well.
local function apprentice(t,room)
   if #t.paid<2 or t.hero and t.hero.symbol=="W"and t.hero.grade=="prism"then return end
   local c=t.context
   local function protection(p)
      if p.ranged then return 0 end
      return p.wall*(1+math.min(.5,p.sustain)+.25*min(.4,p.control))
   end
   local high=0
   for _,u in ipairs(t.paid)do high=max(high,protection(V.actor(u,c)))end
   local best,score
   for _,u in ipairs(t.paid)do
      if not t.protected[u.id] and u.rank<3 and T.cost(u)<=room then
         local x=T.copy(u)
         x.level=max(x.level,B.ranks[u.grade]["3"])
         local p=V.actor(V.project(x,c,t.paid),c)
         local wall=protection(p)
         local gap=x.level-u.level
         local value=(wall-high)*math.exp(-gap/20)+.15*p.personal
         if wall>high*1.08 and (not score or value>score)then score=value;best=u end
      end
   end
   if best then
      t.apprentice=best
      t.protected[best.id]=true
      t.keep[best.id]="guard"
   end
end

function V.roster(v)
   local c=assert(v.context)
   local t={paid={},followers={},saved={},keep={},archers={},context=c,protected={},target="W",task="foundation"}
   local best,anchor
   for _,u in ipairs(v.units)do
      if not u.follower then
         if u.rank==2 and not u.form then u.form=c.classes[u.id]end
         if u.owner=="W09" and u.level>=28 then anchor=true end
         t.paid[#t.paid+1]=u
         local score=rank(u,c)
         if not best or score>best or score==best and u.id<t.hero.id then t.hero=u;best=score end
      else t.followers[#t.followers+1]=u end
   end
   table.sort(t.paid,function(a,b)return a.id<b.id end)
   if anchor then
      local late=P.roster(v)
      late.late=true;late.context=c
      -- Once Phantom reaches the nominal threshold, the late policy can
      -- otherwise consume the whole team before a single controller arrives.
      if late.ready and not late.seraph and #late.archers==0 and late.hero.level<235 then
         local backup,top
         for _,u in ipairs(t.paid)do
            if not late.keep[u.id] and T.cost(u)<=late.free then
               local p=V.actor(u,c)
               local value=p.personal*(1+p.sustain)
               if not top or value>top then backup,top=u,value end
            end
         end
         if backup then
            late.keep[backup.id]="guard"
            late.free=late.free-T.cost(backup)
            late.backup=backup
         end
      end
      if not late.ready then late.positions=locations(late)end
      return late
   end
   -- Keep one future W and A, plus one D for the first Overlord, without
   -- hoarding copies or exceeding the actual deployment limit.
   local used=0
   for _,symbol in ipairs({"W","A","D"})do
      local key,high
      for _,u in ipairs(t.paid)do
         if u.symbol==symbol and u.grade=="prism"and (not high or u.level>high)then
            key=u;high=u.level
         end
      end
      if key and used+T.cost(key)<=v.limit then
         used=used+T.cost(key)
         t.protected[key.id]=true
         t.keep[key.id]=symbol=="W"and"carry"or symbol=="A"and"seraph"or"overlord"
         if symbol=="A"then t.seraph=key end
      end
   end
   apprentice(t,v.limit-used)
   if t.hero then t.keep[t.hero.id]="carry"end
   local d=reserve(v,t)
   if d then
      t.reserve=d;t.saved[d.symbol]=d;t.keep[d.id]="seal"
      t.target=d.symbol
   end
   t.positions=locations(t)
   t.base=V.power(c,t.paid)
   return t
end

function V.spin(v,t)
   if t.late then return P.spin(v,t)end
   return {target=t.target,donor=t.reserve and t.reserve.id,task=t.task,bet=1,
           ban={"S","M","H","W","A","D"}}
end

function V.position(t,u,n)
   if t.positions and not u.follower then return unpack(assert(t.positions[u.id]))end
   if u==t.backup then return V.actor(u,t.context).ranged and 309 or 392,209 end
   return P.position(t,u,n)
end

-- Return the best continuation under the observed class branch. New class
-- traits are unknown and are evaluated only when the hand is actually offered.
local function paths(u,d,c,roster,visit)
   local priorities=order(V.actor(u,c))
   local op,slot=C.imprint(u,T.signature(d),priorities,T.capacity(u))
   local function branch(request,index,weights)
      local x,g=T.apply(u,d,request,index)
      visit(V.project(x,c,roster,d),g,weights)
   end
   branch(op,slot,priorities)
   if op=="replace"and d.grade~="prism"then branch("convert",nil,{})end
end

local function metric(c,list,a,d,x)
   local p=V.actor(x,c)
   local power=V.power(c,list,a,d,x)
   local potential=V.lookahead(x,c)-p.personal
   local gain=x.level-a.level
   local bonus=.12*min(150,potential)+.018*min(p.personal,220)*min(4,gain)
   if x.rank>a.rank then bonus=bonus+(c.pressure and 15 or 8)end
   if x.grade=="prism"and x.symbol=="W"then bonus=bonus+42 end
   if x.grade=="prism"and x.symbol=="A"and d.signature=="overlord"then bonus=bonus+120 end
   -- Do not give up a ready protector just to acquire cheap levels.
   local penalty=d.rank>=2 and 12+.12*V.actor(d,c).personal or 0
   if d.grade=="rare"or d.grade=="legendary"then penalty=penalty+min(24,.20*V.lookahead(d,c))end
   return power+bonus-penalty,power
end

local function without(list,remove)
   local out={}
   for _,u in ipairs(list)do if u~=remove then out[#out+1]=u end end
   return out
end

function V.absorb(v,t,donor,deploy)
   if t.late then return P.absorb(v,t,donor,deploy)end
   local c=t.context
   local must=v.used>v.limit
   if not donor and not must and not deploy then return end
   if #t.paid<2 then return end
   local best
   local function record(a,d,x,priority,score,power,depth,nextDonor)
      if a==t.apprentice then score=score+min(80,t.base*.105)end
      if not must and not donor then
         if #t.paid==2 and (x.rank==a.rank or power<t.base*1.12)then return end
         local costly=d.grade=="rare"or d.grade=="legendary"or d.rank>=2
         if costly and power<t.base*1.055 then return end
         if d==t.reserve then
            if x.rank==a.rank or power<t.base*1.02 then return end
            score=score-3
         end
      end
      local y={victim=d.id,receiver=a.id,imprints=priority,reason=donor and "reserve"or deploy and "train"or"capacity",
               score=score,power=power,depth=depth,level=x.level,rank=x.rank,form=T.form(x).code,
               follow=nextDonor}
      if v.review then v.review[#v.review+1]=y end
      if better(y,best)then best=y end
   end
   for _,d in ipairs(t.paid)do
      if (donor and donor==d.id and not t.protected[d.id] or not donor and eligible(t,d,must))then
         for _,a in ipairs(t.paid)do
            if a~=d then
               paths(a,d,c,t.paid,function(x,g,priority)
                  local score,power=metric(c,t.paid,a,d,x)
                  -- Never trim a small team solely on speculative future value.
                  local required=donor or must or v.used>5 and d.level==1 and d.grade=="normal"
                  if required or power>t.base*1.01 or x.rank>a.rank and power>=t.base*.965 then
                     record(a,d,x,priority,score,power,1)
                  end
                  if not donor and not must and deploy and #t.paid>=4 and a.rank<3 and x.rank==a.rank then
                     local goal=B.forms[T.form(a).children[1]].minimum
                     for _,d2 in ipairs(t.paid)do
                        if d2~=a and d2~=d and eligible(t,d2,false)then
                           local held,levels,lunch=T.inheritance(d2)
                           if x.level+1+held+levels+lunch+B.conversion[d2.grade]>=goal then
                              paths(x,d2,c,without(t.paid,d),function(y)
                                 if y.rank>a.rank then
                                    local nextScore,final=metric(c,without(t.paid,d2),a,d,y)
                                    local costly=d2.grade=="rare"or d2.grade=="legendary"or d2.rank>=2
                                    if final>=t.base*(costly and 1.055 or .98)then
                                       record(a,d,y,priority,nextScore-4,final,2,d2.id)
                                    end
                                 end
                              end)
                           end
                        end
                     end
                  end
               end)
            end
         end
      end
   end
   if best and not must and not donor and (best.power<t.base*.85 or best.score<=t.base)then return end
   return best
end
end
