-- Replace the two public draw functions during one private battle only.
local drawCountNow
local function seeded(seed,f,...)
 local a,l=math.random,love.math.random
 local rng=love.math.newRandomGenerator(seed)
 local count=0
 local parent=drawCountNow
 drawCountNow=function() return count end
 local function nextNumber(...)
    count=count+1
    return rng:random(...)
 end
 math.random=nextNumber;love.math.random=nextNumber
 local ok,r=pcall(f,...)
 drawCountNow=parent
 math.random=a;love.math.random=l
 if not ok then error(r)end
 r.seed=seed;r.randomCalls=count
 return r
end
