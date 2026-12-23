-- Gate physical play commands at LÖVE's per-process event dispatch.
-- Controller.runAction and Controller.clickAt call the game directly.
-- Leave pointer motion, focus, window events and quit on the original path.
do
local function battle()
   return not W.done and W.inBattle and W.b and W.b.mode=="battle" and not W.b.gameOver
      and not W.pending and not (pauseOverlayState and pauseOverlayState.active)
      and not (ui.pauseOverlayState and ui.pauseOverlayState.active) and W.surface()=="battle"
end
local function speedButton(x,y,button,touch)
   if button~=1 or touch or not battle()or not lastLayout or not lastLayout.right
      or not W.find("fastforward")then return false end
   local vx,vy=toVirtual(x,y)
   return __slotHitTestBattleFastForwardButton(lastLayout.right,vx,vy)
end
local function speedKey(key)
   return battle()and Controller.keyAction(key)=="fastforward"
end
local function allowed(check,...)
   -- A stale layout during a resize cannot authorize an input or abort play.
   local ok,yes=pcall(check,...)
   return ok and yes
end
local function blocked()
   -- Count intercepted commands only. Do not record keys, text or locations.
   W.muted.input=(W.muted.input or 0)+1
end
function W.filterInput(guard)
   local handlers=assert(love.handlers,"Missing LÖVE input dispatcher")
   local down,up=assert(handlers.mousepressed),assert(handlers.mousereleased)
   local press,release=assert(handlers.keypressed),assert(handlers.keyreleased)
   local mouse,keys=nil,{}
   function W.clearInput()
      mouse,keys=nil,{}
   end
   local motion=handlers.mousemoved
   if W.pointer and motion then
      guard(handlers,"mousemoved",function(x,y,dx,dy,...)
         if dx~=0 or dy~=0 then W.inspectUntil=W.time()+2 end
         return motion(x,y,dx,dy,...)
      end)
   end
   guard(handlers,"mousepressed",function(x,y,button,touch,...)
      if button==1 then mouse=nil end
      if W.prompt and button==1 and not touch then
         local answer=allowed(W.answerAt,x,y)
         if not answer then return blocked()end
         mouse=W.prompt
         mouse.answer=answer
         return down(x,y,button,touch,...)
      end
      if not allowed(speedButton,x,y,button,touch)then return blocked()end
      mouse=W.inBattle
      return down(x,y,button,touch,...)
   end)
   guard(handlers,"mousereleased",function(x,y,button,touch,...)
      if button~=1 then return end
      local pressed=mouse
      mouse=nil
      if pressed and pressed==W.prompt then
         if not touch and allowed(W.answerAt,x,y)==pressed.answer then
            return up(x,y,button,touch,...)
         end
         return
      end
      if pressed and pressed==W.inBattle and allowed(speedButton,x,y,button,touch)then
         return up(x,y,button,touch,...)
      end
   end)
   guard(handlers,"keypressed",function(key,scancode,repeated,...)
      if key=="f8"then
         if not repeated then W.stopKey=true end
         return
      end
      if key=="f9"then return end
      if repeated or not allowed(speedKey,key)then return blocked()end
      keys[key]=W.inBattle
      return press(key,scancode,repeated,...)
   end)
   guard(handlers,"keyreleased",function(key,...)
      local wave=keys[key]
      keys[key]=nil
      if wave and wave==W.inBattle and allowed(speedKey,key)then return release(key,...)end
   end)
   for _,event in ipairs({"wheelmoved","touchpressed","touchreleased","touchmoved",
            "gamepadpressed","gamepadreleased","gamepadaxis","joystickpressed","joystickreleased",
            "joystickaxis","joystickhat","textinput","textedited"})do
      if type(handlers[event])=="function"then guard(handlers,event,blocked)end
   end
end
end
