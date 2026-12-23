-- Follow the game's title, Endless selection and Stage 1 machine screen.
do
local F=Expedition.pilot
local function menu()return assert(package.loaded["src.ui.mainmenu"])end
local function machines()return assert(package.loaded["src.ui.flow"]).machine_select end
local function upgrades()return assert(package.loaded["src.ui.upgrade"])end
local function shown(s)return s==true or type(s)=="table"and (s.open or s.active or s.visible)end
local function idle(s)return not s.phase or s.phase=="idle"end
local menuTimeout=25
-- Slotbound reuses exitConfirm for quitting and replacing a save. The
-- newRun payload identifies this particular request, even on the same panel.
local function confirmation()
   if phase~="menu"then return end
   local c=menu().exitConfirm
   if not (c and c.active)then
      assert(W.surface()~="confirm","Unrecognized menu confirmation")
      return
   end
   local run=c.newRun
   assert(not W.resume and c.action=="newrun"and type(run)=="table"and
          run.stage==1 and run.difficulty==3 and run.endless,"Unexpected new run confirmation")
   return run
end
function W.answerAt(x,y)
   if not W.prompt or confirmation()~=W.prompt.dialog then return end
   local targets,screen=W.targets()
   if screen~="confirm"then return end
   local vx,vy=toVirtual(x,y)
   local function inside(id)
      local r=W.find(id,targets)
      return r and vx>=r.x and vx<r.x+r.w and vy>=r.y and vy<r.y+r.h
   end
   local yes,no=inside("yes"),inside("no")
   if yes and not no then return "yes"end
   if no and not yes then return "no"end
end
function W.waitForChoice()
   local dialog=confirmation()
   local p=W.prompt
   if dialog then
      if not p then
         W.prompt={dialog=dialog}
         W.status("Replace the save? Click Yes to start a new run or No to cancel.",true)
      else assert(p.dialog==dialog,"Save confirmation changed")end
      return true
   end
   if not p then return false end
   W.prompt=nil
   if p.answer~="yes"then
      W.pause("New run cancelled")
      return true
   end
   -- Keep the delivered difficulty click until the machine screen arrives.
   -- The user may have taken longer than the normal menu timeout.
   W.waitSince=W.time()
   if W.pending then W.pending.deadline=W.waitSince+menuTimeout end
   W.status("New run confirmed",true)
   return true
end
local function entry(state,id)
   for i,v in ipairs(state.entries or {})do
      if v.id==id and not v.locked and not v.disabled then return i end
   end
end
local function screen()
   if phase=="spin"then return "field"end
   if phase~="menu"then return "fade"end
   local m,flow=menu(),package.loaded["src.ui.flow"]
   local a,e=flow.machine_select.state,flow.mode_select.state
   if shown(a)then
      if not idle(a)or (a.t or 0)<1.75 then return "nudge"end
      assert(a.stage==1 and a.endless and a.difficulty==3,"Expected Stage 1 Endless")
      return "nudge","machine"..assert(entry(a,"nudge"),"Nudge unavailable")
   end
   if shown(e)and e.phase~="parked"then
      if not idle(e)or e.panel and e.panel.offY~=0 then return "endless"end
      return "endless","mode"..assert(entry(e,"endless"),"Endless unavailable")
   end
   local s=m.stageSelect
   if shown(s)then
      if s.diffActive then
         if s.diffClosing or not idle(s)or math.abs(s.diffY or 0)>.5 or
            s.diffAppearProg and (s.diffAppearProg[2]or 0)<1 then return "difficulty"end
         assert(s.selectedStage==1 and s.endless,"Expected Stage 1 Endless confirmation")
         -- The save button is a sibling of new game. Yes on the next
         -- panel would replace this run. Check again just before dispatch.
         W.resumeShown=W.resumeShown or W.clock()
         if W.clock()<W.resumeShown+W.pacing.menuSettle then return "difficulty"end
         local save=m.getRunSave(1)
         if W.resume or save then
            W.validateResume(m,save)
            return "difficulty","save"
         end
         if W.find("save")then return "difficulty"end
         return "difficulty","diff2"
      end
      if not idle(s)or (s.pageSlideT or 0)>0 or math.abs(s.y or 0)>.5 then return "stage"end
      assert(s.endless and (s.stagePage or 1)==1,"Expected the first Endless stage page")
      assert(not s.unlockedStages or s.unlockedStages[1],"Stage 1 is locked")
      return "stage","stage1"
   end
   for i,v in ipairs(m.buttons or {})do
      if v.id=="play"and not v.disabled then return "title","menu"..i end
   end
   return "title"
end
local function onMachine()
   local name,id=screen()
   return name=="nudge"and id~=nil
end
-- During the slide from mode to stage the title is briefly visible again.
-- Similarly the departing difficulty panel reveals the previous stage page.
-- Acknowledge the destination only when its own control has been drawn.
local nextScreen={
   title={endless=true},endless={stage=true},stage={difficulty=true},
   difficulty={nudge=true},nudge={field=true}
}
local function arrived(from)
   local name,id=screen()
   if W.resume and from=="difficulty"then
      assert(name~="nudge","Resume opened a new game")
      if name~="field"then return end
   elseif not nextScreen[from][name]then return end
   if name=="field"then
      if not battlefield or not battlefield.endless or not ui
         or menuPlayTransition and menuPlayTransition.active then return end
   elseif not id or not W.find(id)then return end
   return name
end
local function pick(a,up,i,key)
   local info={slot=i,key=key}
   if not a.pick then
      if up.getCoreFavorites()[i]==key then
         if up.isCoreFavoriteOn(i)then return false end
         return W.issue("menu_favorite_on","fav"..i,info,function()
            if up.isCoreFavoriteOn(i)and up.getCoreFavorites()[i]==key then return info end
         end,function()return onMachine()and not a.pick and not up.isCoreFavoriteOn(i)end)
      end
      return W.issue("menu_favorite_open","fav"..i,info,function()
         if a.pick and a.pick.slot==i and a.cands then return {slot=i,page=a.pick.page,key=key}end
      end,function()return onMachine()and not a.pick end)
   end
   local p=a.pick
   assert(p.slot==i,"Different favorite slot opened")
   local index
   for j,d in ipairs(a.cands)do if d.key==key then index=j;break end end
   assert(index,"Favorite unavailable in picker")
   local page=math.ceil(index/W.profile.favoritesPerPage)
   if page~=p.page then
      local step=page>p.page and 1 or -1
      info.page=p.page;info.next=p.page+step
      return W.issue("menu_favorite_page",step>0 and "favpage2"or "favpage1",info,function()
         if a.pick==p and p.page==info.next then return {slot=i,page=p.page}end
      end,function()return onMachine()and a.pick==p and p.page==info.page end)
   end
   info.page=page;info.cell=(index-1)%W.profile.favoritesPerPage+1
   return W.issue("menu_favorite_pick","favcell"..info.cell,info,function()
      if not a.pick and up.getCoreFavorites()[i]==key then return {slot=i,key=key}end
   end,function()return onMachine()and a.pick==p and p.page==page and a.cands[index].key==key end)
end
local function prepare()
   local a,up=machines().state,upgrades()
   if not W.favorites then
      local cores=assert(package.loaded["src.game.cores"])
      W.favoriteSlots=up.getCoreFavoriteSlots()
      W.favorites=F.favorites(cores.favoriteCandidates(),up.getCoreFavorites(),W.favoriteSlots)
   end
   for i=1,W.favoriteSlots do
      local key=W.favorites[i]
      if key and (not a.pick or a.pick.slot==i)and pick(a,up,i,key)then return true end
   end
   assert(not a.pick,"Unexpected rate-up picker")
   if W.skipStand then
      assert(not a.reserved,"A Stone is already reserved")
      return false
   end
   if W.standChecked then return false end
   local stone=assert(package.loaded["src.game.stone"])
   local state=machines().showsStones()and stone.standState()or "closed"
   if state~="open"or a.reserved or stone.purchase()then
      W.standChecked=true
      W.record("state",{stand=state,reserved=not not a.reserved})
      return false
   end
   local stock={}
   for i=1,up.getStoneStandSlots()do
      local d=a.offer and a.offer[i]
      if d and W.find("stone"..i)then
         stock[#stock+1]={id=d.id,key=d.key,pos=i,cost=stone.standPrice(d,battlefield,ui)}
      end
   end
   if #stock==0 then return W.wait("Stone stand inventory")end
   local amount=menu().getOriginiteAmount()
   local pos=F.stand(stock,amount,state)
   if not pos then
      W.standChecked=true;W.record("state",{stand="unaffordable"})
      return false
   end
   local v=stock[pos]
   return W.issue("menu_stand","stone"..v.pos,{stock=stock,pos=pos,balance=amount},function()
      if a.reserved==v.pos then
         local balance=menu().getOriginiteAmount()
         assert(balance==amount or balance==amount-v.cost,"Unexpected reservation balance")
         W.standChecked=true;W.reserved=v.key;W.expectedBalance=amount-v.cost
         return {id=v.id,key=v.key,pos=v.pos,balance=balance,reserved=v.cost}
      end
   end,function()
      return onMachine()and not a.reserved and stone.standState()=="open"and a.offer[v.pos].key==v.key
         and menu().getOriginiteAmount()==amount and stone.standPrice(a.offer[v.pos],battlefield,ui)==v.cost
   end)
end
function W.title()
   local label,id=screen()
   if label=="field"then
      if not battlefield or not battlefield.endless or not ui or menuPlayTransition and menuPlayTransition.active then
         return W.wait("Nudge Stage 1 field")
      end
      if W.resume then return W.startContinuation()end
      local got={}
      for _,key in ipairs(ui._pickupCores or {})do got[key]=true end
      for _,key in pairs(W.favorites or {})do assert(got[key],"Missing rate-up "..key)end
      if W.reserved then
         assert((ui._boughtStone or {}).key==W.reserved,"Missing reserved Stone")
         W.paidBalance=menu().getOriginiteAmount()
         assert(W.paidBalance==W.expectedBalance,"Stone balance after entry "..tostring(W.paidBalance))
      end
      W.startProfile()
      return
   end
   if label=="fade"then return W.wait("title transition")end
   assert(not W.resume or label~="nudge","Unexpected machine selection while resuming")
   W.present(label)
   if not id then return W.wait(label.." transition")end
   if label=="nudge"and prepare()then return end
   local resume=W.resume and label=="difficulty"
   return W.issue(resume and "menu_resume"or "menu_"..label,id,{screen=label},function()
      local after=arrived(label)
      if after then
         if resume then W.resumed=true end
         if label=="nudge"then W.nudgeChosen=true end
         return {screen=after}
      end
   end,function()local current,control=screen();return current==label and control==id end,menuTimeout)
end
end
