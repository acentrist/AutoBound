-- Resolve a fresh three-card shop request with saturated groups removed.
do
local function marketScan()
 local original,loveR=math.random,love.math.random
 local function draw(n,w,point,gear)
   local v={}
   local function stub(a,b)
      local high=b or a
      local low=b and a or 1
      v[#v+1]=high and high-low+1 or 0
      local value=point[#v] or 0
      if high then return low+math.floor(value*(1+high-low))end
      return value
   end
   math.random=stub;love.math.random=stub
   local ok,result=pcall(I.offer,n,w,gear,nil,1,false)
   math.random=original;love.math.random=loveR
   if not ok then error(result)end
   return result,v
 end
 local function group(w,sold)
    local gear={}
    for _,id in ipairs(stageItems())do
       local q=I.getById(id)
       if sold:find(q.rarity,1,true)then
          local t=copy(q);t.level=t.maxLevel
          gear[#gear+1]=t
       end
    end
    local r={wave=w,sold=sold,capped=#gear,frequency={},changes={},high={},low={},calls={}}
    local prev
    for j=1,1000 do
       local t=draw(1,w,{(j-.5)/1000},gear)
       local tier=t[1]and t[1].rarity or "none"
       if prev~=tier then r.changes[#r.changes+1]={i=j,tier=tier};prev=tier end
       addCount(r.frequency,tier)
    end
    for k,value in pairs({low=0,high=.999999})do
       local t,v=draw(3,w,{value,value,value,value,value,value},gear)
       r.calls[k]=v
       for i,q in ipairs(t)do r[k][i]=q.id end
    end
    return r
 end
 local out={}
 for _,w in ipairs({1,4,5,10,11,14,15,20,21,41,100,1000})do
    for _,sold in ipairs({"","C","U","R","L","CU","CR","CL","UR","UL","RL","CUR","CUL","CRL","URL","CURL"})do
       out[#out+1]=group(w,sold)
    end
 end
 return out
end
suites.shop_bands=marketScan
end
