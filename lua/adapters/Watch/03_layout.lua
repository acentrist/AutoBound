-- Local, opt-in diagnostics for controls supplied by the preceding draw.
do
function W.wait(label,deadline)
   if not W.waitSince then W.waitSince=W.time()end
   if W.trace then W.inspectLayout("wait "..label)end
   W.status(label)
   assert(W.time()-W.waitSince<=(deadline or 18),"Waiting for "..label)
   return true
end
function W.enter(tag)
   if not W.waitSince then W.waitSince=W.time()end
   W.stage=tag
end
function W.present(label)
   W.enter(label)
   W.status(label)
   if W.trace then W.inspectLayout(label)end
end
-- A small text-only failure record is also useful when tracing is off.
-- Do not copy the save, profile, live objects or graphics into the record.
function W.blocked()
   local p,b=W.pending,W.b
   local report={wave=W.wave,frame=W.frame,task=W.task,phase=phase,stage=W.stage}
   if p then
      report.pending={name=p.name,control=p.control,issued=p.start,delivered=p.up,move=p.move}
      report.unmatched=p.unmatched
   end
   local ok,list,screen=pcall(W.targets)
   if ok then
      report.screen=screen
      local ids={}
      for _,v in ipairs(list)do
         if type(v.id)=="string"and v.id:match("^[%w_]+$")and #v.id<=48 and W.find(v.id,{v})then
            ids[#ids+1]=v.id
         end
      end
      report.controls=ids
   end
   if b then
      report.mode=b.mode
      report.roster=#(b.rosterUnits or {})
      report.arrivals=#(b.rosterSymbols or {})
      report.absorb=not not b.absorbMode
      report.locked=not not uiLocked
      report.coinPopups=not not ui._coinPopupsActive
      report.spinCounters=W.turnCounterWait
      report.nudge=not not ui._nudgeEnabled
      report.lastNudge=ui._nudgeUsedWaveId
      if p and p.name=="nudge"and W.nudgeState then
         report.nudgeBefore=p.nudgeBefore
         report.nudgeAfter=p.nudgeAfter
         report.nudgeTorch=p.torch
         report.nudgeTimeout=W.nudgeState()
      end
      report.selector=ui._manualCoreTargetingKey
      report.deferred=not not ui._deferredCoreSelect
      local h=ui._coreSelect
      if h and h.active then
         report.core={mode=h.mode,confirm=not not h._discardConfirm}
      end
   end
   W.file("blocked.json",W.json(report),"wb")
end
-- Diagnostics are local, opt-in and never copied into published evidence.
local function keys(t)
   local out={}
   if type(t)=="table"then
      for k,v in pairs(t)do
         if type(k)=="string"and k:match("^[%a_][%w_]*$")and type(v)~="function"and #k<=70 then
            out[#out+1]=k
         end
      end
   end
   table.sort(out)
   return out
end
local allowed={}
for k in ("x y w h width height left top right bottom cx cy sx sy scale scaleX scaleY offsetX offsetY W H "
          .."active enabled visible locked disabled selected page index pos state phase mode id key kind button "
          .."stage stageIndex timer time t col row x1 y1 x2 y2 amount rank level count targetRank "
          .."rect hit hitbox slots cards choice buttons cost value speed direction action name_en slot offerIdx "
          .."canClaim pressed completed failed _manualCoreTargetingKey _oldCrownTargetSym _banStampPendingSym "
          .."group order done inst def pick cands favs reserved endless _pickupCores _uiManualReady _itemPurchased "
          .."_coinPopupsActive resolving applied mode options hoveredIndex pressedIndex _manualCoreTargetingKey "
          .."preview pending victim absorber chosenSlot _discardConfirm rerollCost _btnRects _cardPos "
          .."_bloodlinePendingSym _armed _x2Armed _held _absorbAim sym grade rank stateKey"):gmatch("%S+")do
   allowed[k]=true
end
local function useful(k)
   if allowed[k]then return true end
   local s=k:lower()
   return s:find("rect")or s:find("slot")or s:find("layout")or s:find("mode")or s:find("quest")
          or s:find("btn")or s:find("button")or s:find("select")or s:find("speed")or s:find("stage")
          or s:find("confirm")or s:find("intro")or s:find("inventory")or s:find("modal")or s:find("card")
          or s:find("nudge")or s:find("hammer")or s:find("equipped")or s:find("owned")or s:find("toggle")
          or s:find("absorb")or s:find("hit")or s:find("shop")or s:find("stone")or s:find("spin")
          or s:find("start")or s:find("menu")or s:find("battle")or s:find("door")or s:find("roster")
          or s:find("offer")or s:find("choice")or s:find("lever")or s:find("splash")or s:find("transition")
          or s:find("reel")or s:find("speed")or s:find("drag")or s:find("cooldown")or s:find("panel")
          or s:find("victory")or s:find("section")or s:find("machine")or s:find("endless")or s:find("target")
end
local function view(t,depth,seen)
   if type(t)~="table"or depth<0 or seen[t]then return end
   seen[t]=true
   local out={}
   for raw,v in next,t do
      local k=tostring(raw)
      local s=k:lower()
      if (type(raw)=="number"and raw<=32 or type(raw)=="string"and k:match("^[_%a][_%w]*$")
          and (depth<3 or useful(k)))and not (s:find("save")or s:find("record")or s:find("steam")
          or s:find("friend")or s:find("profile")or s:find("best")or s:find("user")or s:find("assets")
          or s:find("achievement")or s:find("report")or s:find("path")or s:find("image"))then
         if type(v)=="table"then
            out[k]=view(v,depth-1,seen)
         elseif type(v)=="boolean"then out[k]=v
         elseif type(v)=="number"and math.abs(v)<1e12 then out[k]=v
         elseif type(v)=="string"and #v<=48 and v:match("^[%a%d%._%-]+$")and
            (allowed[k]or k:lower():find("state")or k:lower():find("mode"))then out[k]=v end
      end
   end
   if next(out)then return out end
end
local seen,shots={},0
function W.inspectLayout(label,force)
   if not W.trace or (not force and (shots>=95 or seen[label]))then return end
   shots=shots+1;seen[label]=true
   local w,h=love.graphics.getDimensions()
   local main=package.loaded["src.ui.mainmenu"]
   local snap={id=shots,width=w,height=h,phase=phase,stage=stage,difficulty=difficulty,
               uiKeys=keys(ui),battleKeys=keys(battlefield),menuKeys=keys(main),slotKeys=keys(slot)}
   local function add(k,t,depth)snap[k]=view(t,depth or 4,{})end
   if Controller and Controller.bridge then
      snap.context=W.surface()
      local ok,targets=pcall(W.targets)
      if ok then add("targets",targets,2)end
   end
   add("virtual",(ui and ui.virtual)or virtual,2)
   add("menu",main);add("ui",ui);add("battle",battlefield);add("slot",slot)
   local flow=package.loaded["src.ui.flow"]
   if type(flow)=="table"then
      add("modes",flow.mode_select)
      add("machines",flow.machine_select)
      add("doors",flow.abyss_doors)
   end
   add("transition",menuPlayTransition,2)
   add("nudgeBtns",nudgeBtns,2)
   add("intro",StartupSplash,2)
   add("spinHitRectDrag",spinHitRectDrag,2)
   add("mainmenu",mainmenu);add("scrollIntroAnim",scrollIntroAnim,2);add("waveTimer",waveTimer,2)
   add("layout",lastLayout,3)
   add("imprint",package.loaded["src.ui.imprint"],3)
   add("drag",drag,2)
   if W.pending then
      local p=W.pending
      snap.pending={id=p.id,name=p.name,control=p.control,move=p.move,up=p.up}
   end
   if ui then
      add("section",ui.battlefieldSections,2)
      add("control",ui._coreSelect,3)
      add("stones",ui._stoneQuestCardHitAreas,3)
      add("equipped",ui._equippedCoreRects,4)
      snap.favorites=ui._pickupCores;add("purchased",ui._boughtStone,2)
      snap.money={gold=coins,essence=jungsu,credits=freeSpinCredits,left=spinsLeft,paid=paidSpinsInWave,spins=spinsInWave,total=spinCount,locked=uiLocked}
   end
   if battlefield then
      add("units",battlefield.rosterUnits,3)
      add("class",battlefield.classSelect,3)
      add("awakening",battlefield.awakeningModal,3)
      add("intake",battlefield.imprintModal,3)
   end
   local more={}
   for k,v in pairs(_G)do
      if type(k)=="string"and useful(k)and not k:lower():find("save")then
         if type(v)=="number"or type(v)=="boolean"then more[k]=v
         elseif type(v)=="table"then more[k]="table"end
      end
   end
   snap.globals=more
   W.traceState(label,snap)
   local file=W.root..("layout-%02d.png"):format(shots)
   if love.graphics.captureScreenshot then
      love.graphics.captureScreenshot(function(data)
         local image=data:encode("png")
         local f=assert(io.open(file,"wb"))
         assert(f:write(image:getString()));assert(f:close())
      end)
   end
end
end
