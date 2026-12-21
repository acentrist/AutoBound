-- Use the W1 W/Goblin pair at different wave numbers and clock readings
-- to separate overtime from normal progression. Keep actual damage and the
-- combat meter separate. Time is the game's accumulator in seconds.
do
suites.overtime=function()
 local x={}
 for _,w in ipairs({1,30,31,41,100})do
  local b=battle(w)
  local row={};x[tostring(w)]=row
  for _,mode in ipairs({"spin","battle","inactiveFlag","pause","absent","empty"})do
    local records={};row[mode]=records
    b.mode=(mode=="spin" or mode=="pause") and mode or "battle"
    if mode=="inactiveFlag" then b.endless.active=false end
    if mode=="absent" then b.endless=nil end
    if mode=="empty" then b.endless={} end
    for i,t in ipairs({0,59.99,60,60.001,66,100,200,415,416,500})do
     b._waveTimeAcc=t
     records[i]={t=t,enabled=E.isActive(b),app=Z.overtime.applies(b),active=Z.overtime.active(b),elapsed=Z.overtime.elapsed(b),mul=Z.overtime.damageMul(b),unramped=Z.overtime.unramped(b,100),heal=Z.overtime.healMul(b)}
    end
  end
 end
 return x
end
suites.overtime_hits=function()
 local out={}
 for _,w in ipairs({1,30,31,40,41,100})do
  local group={};out[tostring(w)]=group
  for _,t in ipairs({0,58,59.5,60,61,75,100})do
    local row={t=t,hits={}};group[#group+1]=row
    local b,a=fixture("W","normal",1,nil,{{"03",3}})
    combatSetup(b,a,1)
    local e=b.enemies[1]
    b.wave.id=w;b.endless.wave=w;b._waveTimeAcc=t
    e.dmg=6;e._baseDmg=6
    a.hp=23
    row.pre=take(a,"hp maxhp dmg atkPeriod _battleDamageDealt _battleTaken")
    row.enemy=take(e,"hp dmg atkPeriod")
    row.unramped=Z.overtime.unramped(b,100)
    for j=1,250 do
       local h,q,tk,dd=a.hp,e.hp,a._battleTaken,a._battleDamageDealt
       b:update(1/60)
       if h~=a.hp or q~=e.hp then row.hits[#row.hits+1]={j=j,hp=a.hp,dt=b._waveTimeAcc,loss=h-a.hp,damage=q-e.hp,taken=a._battleTaken-tk,meter=a._battleDamageDealt-dd,heal=a._battleHealed}end
       if a.hp<=0 or #row.hits>=5 then break end
    end
  end
 end
 return out
end

end
