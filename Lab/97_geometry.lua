-- Use the game's virtual Stage 1 rectangle for the connected and late-wave
-- battles. Keep synthetic space for isolated range and interaction tests.
local StageField={}
do
local function config()
   local ui=_G.ui
   return {virtual=take(ui.virtual,"W H"),margin=ui.margin,scale=ui.scale,
           slot=take(ui.slot,"cols rows scale cellSize gutter panelPad bgOffsetX bgOffsetY"),
           nudgeButtons=take(ui.nudgeButtons,"gapAboveSpin offsetX offsetY")}
end
local function settings()
   return take(_G.ui.battle,"allySize32 enemyDetectXFrac enemyScale enemySpawnDelay judgementEnemySpawnDelay rangeEllipseYScale rosterScale suddenDeathWipeoutDelay unitScale")
end
local function compute(cfg)
   local layout=module("ui.screen").layout.compute(cfg)
   return take(layout.right,"x y w h")
end
function StageField.configure(b,ui,wide)
   local cfg=config()
   local rect=wide and area()or compute(cfg)
   b.area=copy(rect)
   ui.scale=cfg.scale
   ui.battle=ui.battle or {}
   for k,v in pairs(settings())do ui.battle[k]=v end
   return rect
end
function StageField.snapshot(b)
   return {rect=take(b.area,"x y w h"),bounds={b:getRosterClamp()}}
end
function StageField.place(layout,i)
   if layout=="zones"then
      local p=assert(({{386,197},{335,225},{279,197}})[i])
      return p[1],p[2]
   end
   local p=i-1
   if layout=="protect"then
      if i==1 then return 386,209 end
      p=p-1
      return 315-36*math.floor(p/3),176+33*(p%3)
   end
   return 351-48*math.floor(p/3),176+33*(p%3)
end
suites.field_map=function()
   local cfg=config()
   local update=dependencyOf(love.update,"spawnWinningLineUnits jackpotPrismStep winSeq")
   local enter=dependencyOf(update,"onBattleStart __slotCanStartBattleNow BattleStartGuard")
   local result={config=cfg,battle=settings(),rect=compute(cfg),
                 layout=identifiers(module("ui.screen").layout.compute)("virtual left right slot grid"),
                 dispatch=identifiers(update)("right lastLayout battlefield"),
                 entry=identifiers(enter)("battlefield beginBattle"),variants={}}
   local function example(name,c,props,wide)
      local b,ui=field(1)
      b.sandboxMode=false
      b.area=wide and area()or compute(c)
      ui.battle=props;ui.scale=c.scale
      local r=StageField.snapshot(b)
      r.points={}
      for i,pair in ipairs({{0,0},{2000,2000},{300,220},{500,220},{330,110},{330,290}})do
         local x,y=b:clampToRosterArea(pair[1],pair[2])
         r.points[i]={pair[1],pair[2],x,y}
      end
      result.variants[name]=r
   end
   example("field",cfg,settings())
   example("defaults",cfg,{})
   example("wide",cfg,settings(),true)
   local v=copy(cfg)
   v.scale=1
   example("unscaled",v,settings())
   v.virtual={W=1280,H=720}
   example("large",v,settings())
   return result
end
end
