-- Plan three legal Hammer of Fate stops from the current, circular reels.
-- No future random draws, added symbols or changes to the reel contents.
do
local H={}
Expedition.hammer=H
local symbols={"W","A","D","M","S","H"}
local function grid(a,b,c)
   return a[1]..b[1]..c[1]..a[2]..b[2]..c[2]..a[3]..b[3]..c[3]
end
local function windows(strip)
   local list,first={},{}
   local n=#strip
   for i=n,1,-1 do
      local x=strip:sub(i,i)
      local y=strip:sub(i%n+1,i%n+1)
      local z=strip:sub((i+1)%n+1,(i+1)%n+1)
      local key=x..y..z
      if not first[key]then
         first[key]=true
         list[#list+1]={x,y,z,stop=i}
      end
   end
   return list
end
local function reduce(list,key)
   local set,out={},{}
   for _,v in ipairs(list)do
      local mask,wild=0,0
      for j=1,3 do
         if v[j]==key or v[j]=="J"then mask=mask+2^(j-1)end
         if v[j]=="J"then wild=wild+2^(j-1)end
      end
      local k=mask+8*wild
      if not set[k]then
         local e={v[1],v[2],v[3],stop=v.stop,mask=mask,wild=wild}
         set[k]=e;out[#out+1]=e
      end
   end
   return out
end
local function score(a,b,c,sym)
   local score=0
   local function line(x,y,z)
      if (x==sym or x=="J")and(y==sym or y=="J")and(z==sym or z=="J")and
         (x==sym or y==sym or z==sym)then score=score+1 end
   end
   for i=1,3 do line(a[i],b[i],c[i])end
   line(a[1],b[2],c[3]);line(a[3],b[2],c[1])
   line(a[1],a[2],a[3]);line(b[1],b[2],b[3]);line(c[1],c[2],c[3])
   return score
end
function H.plan(strips,target)
   local lists={windows(strips[1]),windows(strips[2]),windows(strips[3])}
   local best,merit
   local function record(a,b,c,value,sym)
      if not merit or value>merit then
         merit=value
         best={stops={a.stop,b.stop,c.stop},intent=grid(a,b,c),symbol=sym,lines=score(a,b,c,sym)}
      end
   end
   for _,sym in ipairs(symbols)do
      local cols={}
      for i=1,3 do cols[i]=reduce(lists[i],sym)end
      for _,a in ipairs(cols[1])do
         for _,b in ipairs(cols[2])do
            for _,c in ipairs(cols[3])do
               local perfect=a.mask==7 and b.mask==7 and c.mask==7 and
                             (a.wild~=7 or b.wild~=7 or c.wild~=7)
               if perfect or sym==target then
                  local n=score(a,b,c,sym)
                  local value=perfect and (sym==target and 5000 or
                     ({D=4000,A=3000,W=3000,M=1000,S=1000,H=1000})[sym])or 0
                  record(a,b,c,value+n*50+math.min(a.stop,b.stop,c.stop)/2,sym)
               end
            end
         end
      end
   end
   return assert(best)
end
function H.play(slot,q,target)
   local strips={}
   for i=1,3 do
      local r=slot.reels[i]
      local strip=""
      for j=1,r.stripLen do strip=strip..r.strip[j]:sub(1,1)end
      strips[i]=strip
   end
   local plan=H.plan(strips,target)
   q.hammer=plan;plan.strips=strips;plan.actual={}
   local rest=3
   for tick=0,600 do
      if tick>0 then slot:update(1/60)end
      for i=1,3 do
         local m=slot.reels[i]
         if not plan.actual[i]and (-math.floor(m.pos)-1)%m.stripLen+1==plan.stops[i]then
            assert(slot:canHammerFateStop(i),"Hammer not ready")
            assert(slot:requestHammerFateStop(i),"Reel refused stop")
            plan.actual[i]={tick=tick,stop=m.stopIndex,pos=m.pos,shift=m.targetShift,
                            period=m.stripLen,speed=m.vmax,accel=m.accelTime}
            rest=rest-1
         end
      end
      if rest==0 then return end
   end
   error("Hammer stop timeout")
end
end
