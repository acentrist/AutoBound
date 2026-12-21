-- Contact fixtures keep the ordinary defender immobile and invulnerable
-- to defeat through added HP. Enemy movement and reinforcements run freely.
do
local function trial(kind,gap)
 local b,a=fixture("W","normal",1)
 for i=1,40 do b:update(1/60)end
 b.enemies={}
 assert(b:sandboxSpawnEnemy(kind,{}))
 local e=assert(b.enemies[1])
 a.hp=50000;a.maxhp=50000;a._baseMaxHP=50000
 a.x=300;a.y=220;e.x=300+gap;e.y=220
 local r={initial=take(e,"kind isBoss atkTicks atkPeriod hp maxhp dmg speed distance"),
     gap=gap,group={},hits={},sources={},totals={},peak=1,changes={}}
 local seen={[e]=1}
 local tick=0
 local function attach(watch)
    watch(A,"onHurt",function(field,u,v,n,o)
       if u==a then
          local key=v and v.kind or "other"
          r.sources[key]=(r.sources[key]or 0)+1
          local x=o and o.basicAttack and "basic"or o and o.skillDamage and "skill"or "other"
          addCount(r.totals,x)
          r.hits[#r.hits+1]={tick=tick,n=n,source=key,kind=x,projectile=not not(o and o.projectile)}
       end
    end)
 end
 local function run()
    local hp=a.hp
    for i=1,1200 do
       tick=i
       a.stunT=1
       b:update(1/60)
       if hp~=a.hp then
          if not r.first then r.first=i;r.distance=math.abs(e.x-a.x) end
          r.changes[#r.changes+1]={tick=i,n=hp-a.hp}
          hp=a.hp
       end
       for _,v in ipairs(b.enemies)do
          if not seen[v] then
             seen[v]=#r.group+2
             r.group[#r.group+1]={tick=i,kind=v.kind,hp=v.hp,dmg=v.dmg}
          end
       end
       r.peak=math.max(r.peak,#b.enemies)
       if b.mode~="battle" or b.gameOver then break end
    end
 end
 observed(attach,run)
 r.loss=50000-a.hp;r.finish=take(a,"hp maxhp _battleTaken _battleTakenShield")
 r.ticks=tick;r.state=b.mode
 return r
end
suites.enemy_contact=function()
 local out={}
 for _,kind in ipairs(field(1):getSandboxEnemyKinds())do
   local rec={};out[kind]=rec
   for _,gap in ipairs({32,100,250})do
      rec[tostring(gap)]=seeded(983,trial,kind,gap)
   end
 end
 return out
end
end
