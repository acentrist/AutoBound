-- Pick the best revealed Omen candidate for the current lineup. Do not
-- assume that a card will roll a particular trait or be a successful donor.
do
local F,C,P=Expedition.pilot,Expedition.choices,Expedition.policy
local primary=F.recruitLevels
-- Both traits are spawn-only. A candidate never justifies waiting for a
-- second draw, or replacing a Seraph after training has begun.
local growth={["23"]=2,["24"]=1} -- Calculated Luck, Combat Experience
function F.archerGrowth(trait)
   return growth[trait] or 0
end
local function state(units)
   local s={archers=0,blind=0,earthquake=0,stored=0,prisms=0}
   -- A support can outlevel the recruiter. Use the same Overlord owner
   -- as the shop and doors. An unpromoted first Prism still counts.
   local leader=F.line(units).leader
   for _,u in ipairs(units)do
      if not u.follower and u.grade=="prism"then
         if u.symbol=="A"then
            s.prisms=s.prisms+1
            if not s.a or u.level>s.a.level then s.a=u end
         elseif u.symbol=="W"and (not s.w or u.level>s.w.level)then s.w=u
         elseif u.symbol=="D"then s.stored=s.stored+1 end
      end
   end
   s.a=leader or s.a
   s.ready=s.w and s.w.owner=="W09"and s.w.level>=95
   local prism=s.ready and s.prisms>=2
   for _,u in ipairs(units)do
      if not u.follower and u~=s.a and u.symbol=="A"and
         (prism and u.grade=="prism"or not prism and (u.grade=="advanced"or u.grade=="rare"))then
         s.archers=s.archers+1
         if P.count(u,"blind")<5 then s.blind=s.blind+1 end
         if P.count(u,"earthquake")<(prism and 5 or 1)then s.earthquake=s.earthquake+1 end
      end
   end
   s.capacity=P.count(s.a,"overlord")+s.stored
   return s
end
local function need(s,x,task)
   local sym,grade=x.sym,x.grade
   -- The final lineup has no open seat for another Prism. Prefer the
   -- missing signature only when the roster planner requested it.
   if task=="soul_split"and sym=="S"and grade=="legendary"then return 97,"soul_split"end
   if task=="lead_quake"and sym=="W"and grade=="legendary"then return 97,"lead_quake"end
   if task=="bash"and sym=="W"and grade=="advanced"then return 97,"bash"end
   if grade=="prism"then
      if sym=="W"and not s.w then return 96,"first W"end
      if sym=="A"and not s.a then return 95,"first A"end
      if sym=="D"and s.capacity<3 then return 94,"follower capacity"end
      if sym=="W"and s.a and P.count(s.a,"majesty")<primary.majesty then return 93,"majesty"end
      if sym=="D"and s.capacity<primary.overlord then return 92,"overlord"end
      if s.ready and sym=="A"and s.prisms<7 then return 91,"support"end
      return 90,"prism"
   end
   if grade=="legendary"then
      if sym=="W"and s.earthquake>0 then return 81,"earthquake"end
      return 80,"legendary"
   end
   if s.ready and sym=="A"then
      if grade=="advanced"and s.blind>0 then return 70,"blind"end
      if s.prisms<2 and (grade=="advanced"or grade=="rare")and s.archers<5 then return 69,"archer"end
   end
   if s.ready and s.a then
      if sym=="D"and grade=="rare"and P.count(s.a,"execute")<primary.execute then return 65,"execute"end
      if sym=="M"and grade=="normal"and P.count(s.a,"transfer")<primary.transfer then return 64,"transfer"end
      if sym=="D"and grade=="normal"and P.count(s.a,"relentless")<primary.relentless
         and (task=="relentless"or not F.quakeLead(s.a))then return 63,"relentless"end
   end
   return 0,"grade"
end
local function better(x,y)
   if x.sym~=y.sym or x.grade~=y.grade then return C.omen({x,y})==1 end
   if x.sym=="A"and x.grade=="prism"then
      local a,b=F.archerGrowth(x.trait),F.archerGrowth(y.trait)
      if a~=b then return a>b end
   end
   -- On identical families, prefer free capacity, then extra transfer levels
   -- and resources. Use an ordinary card before one that occupies two slots.
   local priority={["14"]=1,["12"]=2,["13"]=3,["18"]=4,["32"]=6}
   local a,b=priority[x.trait]or 5,priority[y.trait]or 5
   if a~=b then return a<b end
   return (x.trait or "")<(y.trait or "")
end
function F.omen(cards,units,task)
   local s=state(units)
   local pos,top,why
   for i,x in ipairs(cards)do
      if not x.locked then
         assert(Expedition.book.families[x.sym.."/"..x.grade],"Unknown Omen family")
         if x.trait then
            local n=tonumber(x.trait)
            assert(n and n>=1 and n<=32 and ("%02d"):format(n)==x.trait,"Unknown Omen trait")
         end
         local score,reason=need(s,x,task)
         if not pos or score>top or score==top and better(x,cards[pos])then
            pos,top,why=i,score,reason
         end
      end
   end
   return assert(pos,"No legal Omen card"),why
end
end
