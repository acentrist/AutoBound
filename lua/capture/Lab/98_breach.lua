-- Empty roster. Compress travel by seeding the first formation at x=60.
-- For controlled counts, reindex the W1 Goblin fixture after the first tick.
-- Always inspect the private battlefield before any outer game-over handler.
-- Controlled upgrade predicates for the private fixture. Do not read or
-- change the progression tree. Restore original getters even after an error.
local function withGates(flags,func)
 local up=module("ui.upgrade")
 local original,calls={},{}
 for k in pairs(flags)do assert(type(up[k])=="function","Unknown upgrade flag "..k)end
 local function activate(k,answer)
   original[k]=up[k];calls[k]=0
   up[k]=function()calls[k]=calls[k]+1;return answer end
 end
 for k,v in pairs(flags)do activate(k,v)end
 local ok,result=pcall(func,calls)
 for k,v in pairs(original)do up[k]=v end
 if not ok then error(result) end
 return result
end

do
local function leakTest(w,n,hp,shield,guarantee)
 local actual=n==nil
 local x=60
 local b,ui=field(actual and w or 1)
 b.baseHP=hp
 b._earlyBaseShieldUsed=shield or false
 b._comebackGuaranteedSpinUsed=guarantee or false
 assert(b:beginBattle(area(),{}))
 b:update(1/60)
 if not actual then
   for i=2,n do b:sandboxSpawnEnemy("Goblin",{})end
   b.wave.id=w
   b.endless.wave=w
 end
 local r={mode=b.mode,initial=b.baseHP,count=#b.enemies,shield=b._earlyBaseShieldUsed,guarantee=b._comebackGuaranteedSpinUsed,last=0,log={}}
 for j,e in ipairs(b.enemies)do e.x=x;e.y=70+j*38 end
 for i=1,2900 do
   local count=#b.enemies
   local hp=b.baseHP
   local bx=b.baseDamageBuffer
   b:update(1/60)
   if count~=#b.enemies or hp~=b.baseHP or bx~=b.baseDamageBuffer or b.mode~="battle" or i==1 then
     r.log[#r.log+1]={i=i,hp=b.baseHP,n=#b.enemies,buffer=b.baseDamageBuffer,timer=b.baseDamageTimer,
         shield=b._earlyBaseShieldUsed,guarantee=b._comebackGuaranteedSpinUsed,broke=b._waveEnemyBreached}
   end
   if b.mode~="battle" or #r.log>=16 then r.last=i;break end
 end
 r.finish=take(b,"baseHP mode _waveTimeAcc _comebackGuaranteedSpinPending _comebackGuaranteedSpinUsed _earlyBaseShieldUsed")
 return r
end

suites.breach_counts=function()
 return map({1,2,3,4,6,7,8,9,11,21,29,31,41,99,101},function(w)
   return seq(1,7,function(n)return leakTest(w,n,7)end)
 end)
end
suites.breach_flags=function()
 return map({1,11,31},function(w)
   local out={}
   for _,shield in ipairs({false,true})do
     for _,guarantee in ipairs({false,true})do
       for _,h in ipairs({1,2,3,6,7,8,9,10,20})do
         for n=1,4 do out[#out+1]=leakTest(w,n,h,shield,guarantee) end
       end
     end
   end
   return out
 end)
end
suites.empty_roster=function()
 return seq(1,41,function(w)return leakTest(w,nil,7)end)
end

-- Clear only the pending flag between waves to test whether a new one is issued.
-- No slot call consumes the flag in this detached scenario.
suites.consecutive_breaches=function()
 local q={}
 for _,n in ipairs({1,2})do
  local b,ui=field(1)
  local run={};q[tostring(n)]=run
  for w=1,4 do
   b.endless.wave=w
   local row={};run[w]=row
   row.ok=b:beginBattle(area(),{})
   row.w=b.wave.id
   row.pre=take(b,"baseHP _earlyBaseShieldUsed _comebackGuaranteedSpinUsed _comebackGuaranteedSpinPending")
   b:update(1/60)
   if w==1 and n==2 then b:sandboxSpawnEnemy("Goblin",{})end
   row.n=#b.enemies
   for _,e in ipairs(b.enemies)do e.x=60 end
   for j=1,300 do
    b:update(1/60)
    if b.mode~="battle"then break end
   end
   row.post=take(b,"baseHP _earlyBaseShieldUsed _comebackGuaranteedSpinUsed _comebackGuaranteedSpinPending mode")
   if b.baseHP<=0 then break end
   b._comebackGuaranteedSpinPending=false
  end
 end
 return q
end
local preset={getEarlyBaseShieldEnabled=true,getComebackGuaranteedSpinEnabled=true,getBaseHPBonus=2}
for _,key in ipairs({"breach_counts","breach_flags","empty_roster","consecutive_breaches"})do
 local run=suites[key]
 suites[key]=function()return withGates(preset,run)end
end
suites.breach_upgrades=function()
 local out={}
 for _,shield in ipairs({false,true})do
  for _,lever in ipairs({false,true})do
   for _,hpBonus in ipairs({0,1,2})do
    local flags={getEarlyBaseShieldEnabled=shield,getComebackGuaranteedSpinEnabled=lever,getBaseHPBonus=hpBonus}
    for _,w in ipairs({1,4,6,31})do
      local x={wave=w,shield=shield,lever=lever,hpBonus=hpBonus};out[#out+1]=x
      withGates(flags,function(calls)
        x.initial=field(w).baseHP
        x.calls=calls
        x.after=leakTest(w,2,x.initial).finish
        x.after._waveTimeAcc=nil
      end)
    end
   end
  end
 end
 return out
end
end
