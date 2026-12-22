-- Use rectangles recorded by the normal draw code. A missing control is a wait,
-- never a reason to call a game handler or to pick a nearby button.
do
local function point(t,index)
   if type(t)~="table"then return end
   if index then t=t[index]end
   if type(t)~="table"or t.disabled or t.locked or t.visible==false or t.enabled==false then return end
   return W.center(t.rect or t)
end
function W.button(t,keys,index)
   if type(t)~="table"then return end
   for k in keys:gmatch("%S+")do
      local p=point(t[k],index)
      if p then return p end
   end
end
local function menu()
   return mainmenu or package.loaded["src.ui.mainmenu"]
end
local function shown(s)
   return s==true or type(s)=="table"and (s.open or s.active or s.visible)
end
local function screen()
   if phase=="spin"then return "field"end
   if phase~="menu"then return "fade"end
   local m=assert(menu(),"Missing title menu")
   if shown(m.confirm)then
      assert(type(m.confirm)=="table"and m.confirm.kind=="newRun","Unknown title confirmation")
      return "confirm",W.button(m.confirm,"yesRect acceptRect")
   end
   if shown(m.machineSelect)then return "nudge",W.button(m.machineSelect,"nudgeRect")end
   if shown(m.stageSelect)then return "stage",W.button(m.stageSelect,"cardRects stageRects",1)end
   if shown(m.modeSelect)then return "endless",W.button(m.modeSelect,"endlessRect")end
   return "title",W.button(m,"playRect newRunRect")
end
function W.title()
   local label,p=screen()
   if label=="field"then
      if not battlefield or not battlefield.endless or not ui or not ui._nudgeEnabled then
         return W.wait("Nudge Stage 1 field")
      end
      W.startProfile()
      return
   end
   if label=="fade"then return W.wait("title transition")end
   W.present(label)
   if not p then return W.wait(label.." button")end
   W.click("menu_"..label,p,{screen=label},function()
      local after=screen()
      if after~=label then return {screen=after}end
   end,function()return screen()==label end,15)
end
end
