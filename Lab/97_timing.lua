-- Cross field size and startup timing. The first real spawn and the first
-- HP changes are separate observations. No manual damage on either side.
do
local function test(w,mode,hz)
 local b,ui=field(w)
 b.sandboxMode=false;b.endless.seed=44
 local wide=mode=="wide"or mode=="original"
 local rect=StageField.configure(b,ui,wide)
 if mode=="defaults"or mode=="original"then
    ui.battle={}
    ui.scale=1
 elseif mode=="nodef"then
    ui.battle.enemySpawnDelay=nil
    ui.battle.judgementEnemySpawnDelay=nil
 elseif mode=="zero"then
    ui.battle.enemySpawnDelay=0
    ui.battle.judgementEnemySpawnDelay=0
 elseif mode=="half"then
    ui.battle.enemySpawnDelay=.5
    ui.battle.judgementEnemySpawnDelay=.5
 elseif mode=="both"then
    ui.battle.enemySpawnDelay=1
    ui.battle.judgementEnemySpawnDelay=1
 elseif mode=="slow"then
    ui.battle.enemySpawnDelay=3
    ui.battle.judgementEnemySpawnDelay=3
 elseif mode=="wipe"then
    ui.battle.suddenDeathWipeoutDelay=5
 end
 local r={wave=w,hz=hz,mode=mode,geometry=StageField.snapshot(b),profile=take(ui.battle,
      "enemySpawnDelay judgementEnemySpawnDelay suddenDeathWipeoutDelay"),calls={}}
 b:spawn("W",1,{grade="normal"})
 b.rosterSpawnMeta[1].randomOptions={};b.rosterSpawnMeta[1].randomOption=nil
 local tick=0
 local function attach(watch)
   for _,k in ipairs({"noteSpawn","decorateWave"})do
      watch(E,k,function(s,e)
         if s==b and #r.calls<8 then
            r.calls[#r.calls+1]={tick=tick,key=k,kind=type(e)=="table"and e.kind or nil}
         end
      end)
   end
 end
 local function simulate()
   assert(b:beginBattle(rect,{}))
   local a=assert(b.allies[1])
   local x1,x2,y1,y2=unpack(r.geometry.bounds)
   a.x=math.floor((x1+x2)/2);a.y=math.floor((y1+y2)/2)
   a.hp=a.maxhp
   r.actor=take(a,"sym hp dmg x y distance maxhp")
   r.source=E.tableWave(b,w)
   for i=1,hz*18 do
      tick=i
      b:update(1/hz)
      if #b.enemies>0 and not r.entry then
         r.entry=tick
         r.clock=b._waveTimeAcc
         r.enemy=take(b.enemies[1],"kind x y dmg maxhp hp distance")
      end
      if not r.taken and a.hp<a.maxhp then r.taken=tick end
      if not r.damage and (a._battleDamageDealt or 0)>0 then r.damage=tick end
      if b.gameOver or b.mode~="battle"or r.entry and (mode~="native"and mode~="wide"or r.taken and r.damage) then break end
   end
 end
 observed(attach,simulate)
 r.stop=tick
 return r
end
suites.field_timing=function()
 local out={}
 for _,w in ipairs({1,5,10,15,25,30,31,35,40,41,45,55,65,100,175,200})do
    for _,mode in ipairs({"native","wide","defaults","original","nodef","zero","half","both","slow","wipe"})do
       local extra=mode=="native"or mode=="half"or mode=="zero"or mode=="slow"
       for _,hz in ipairs(extra and{30,60,120}or{60})do
          local name=w.."/"..mode.."/"..hz
          out[name]=seeded(779,test,w,mode,hz)
       end
    end
 end
 return out
end
end

do
local function wipe(w,kind,t,hz)
 local b,ui=field(w)
 b.sandboxMode=false;b.endless.seed=44
 local rect=StageField.configure(b,ui)
 if t~="native"then ui.battle.suddenDeathWipeoutDelay=t end
 local tick=0
 local r={wave=w,kind=kind,hz=hz,delay=ui.battle.suddenDeathWipeoutDelay,initial=b.baseHP,changes={}}
 if kind~="empty"then
    b:spawn("W",1,{grade="normal"})
    b.rosterSpawnMeta[1].randomOptions={};b.rosterSpawnMeta[1].randomOption=nil
 end
 b.onWaveEnd=function(t)
    r.out=take(t,"waveId allyDeaths kills victory duration coins gold");r.out.tick=tick
 end
 assert(b:beginBattle(rect,{}))
 r.sudden=b.suddenDeathWave==true
 local a=b.allies[1]
 if a then
    a.x=314;a.y=209
    if kind=="weak"then a.hp=1 end
 end
 local last={}
 local function snap()
   local q={allies=#b.allies,enemies=#b.enemies,hp=b.baseHP,mode=b.mode,
            judge=not not b.judgeTransition,breach=not not b._waveEnemyBreached,
            dead=a and a.hp<=0 or false,over=not not b.gameOver}
   local diff=false
   for k,v in pairs(q)do if last[k]~=v then diff=true end end
   if diff then
      if #r.changes<32 then
          q.tick=tick;q.clock=b._waveTimeAcc
          r.changes[#r.changes+1]=q
      end
      last=q
   end
   if q.enemies>0 and not r.entry then r.entry=tick end
   if q.breach and not r.leak then r.leak=tick end
   if q.dead and not r.death then r.death=tick end
   if q.hp<r.initial and not r.hit then r.hit=tick end
 end
 snap()
 for j=1,40*hz do
   tick=j;b:update(1/hz);snap()
   if b.gameOver or b.mode~="battle"then break end
 end
 r.last=tick;r.final=b.baseHP
 return r
end
suites.wipe=function()
 local out={}
 for _,w in ipairs({1,5,10,15,25,35,45,55,65,105})do
    for _,kind in ipairs({"empty","weak","warrior"})do
       for _,t in ipairs({"native",0,1,5})do
         for _,hz in ipairs(w==5 and{30,60,120}or{60})do
            local key=table.concat({w,kind,t,hz},"/")
            out[key]=seeded(779,wipe,w,kind,t,hz)
         end
       end
    end
 end
 return out
end
end
