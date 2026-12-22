-- Only normal LÖVE events enter the game. All button presses span rendered frames.
do
local function point(p)
   local width,height=love.graphics.getDimensions()
   assert(type(p)=="table"and type(p.x)=="number"and type(p.y)=="number"
          and p.x>=0 and p.y>=0 and p.x<width and p.y<height,"Button outside the rendered window")
   return {x=math.min(width-1,math.floor(p.x+.5)),y=math.min(height-1,math.floor(p.y+.5))}
end
local function send(p,kind,...)
   local args={...}
   love.event.push(kind,...)
   W.record("input",{action=p.id,event=kind,args=args})
end
local function move(p,q)
   local to=point(q)
   local from=p.at or to
   send(p,"mousemoved",to.x,to.y,to.x-from.x,to.y-from.y,false)
   p.at=to
end
function W.release()
   local p=W.pending
   if not p or not p.pressed then return end
   local g=p.gesture
   if g.key then send(p,"keyreleased",g.key,g.key)
   else send(p,"mousereleased",p.at.x,p.at.y,g.button,false,1)end
   p.pressed=false
   p.up=W.frame
end
function W.issue(name,gesture,details,ack,guard,timeout,ready)
   W.check()
   assert(not W.inBattle and not (W.b and W.b.mode=="battle")and name~="speed","Combat input is disabled")
   assert(not W.done and not W.inspect and not W.pending and type(ack)=="function","Input not permitted")
   assert(type(name)=="string"and name:match("^[a-z_]+$"),"Invalid request name")
   local g
   if gesture.key then
      local k=gesture.key
      assert(k=="escape"or k=="return"or k=="space"or k:match("^[1-9]$"),"Invalid key")
      g={key=k}
   else
      local b=gesture.button or 1
      assert(b==1 or b==2,"Unsupported mouse button")
      g={from=point(gesture.from),button=b,to=gesture.to and point(gesture.to)}
   end
   local id=W.accepted+1
   local p={id=id,name=name,gesture=g,start=W.frame,issued=W.time(),deadline=W.time()+(timeout or 10),
            guard=guard,ready=ready,ack=ack}
   W.pending=p
   W.record("request",{action=id,name=name,gesture=g,info=details})
   W.status(name)
   if not g.key then move(p,g.from)end
end
function W.click(name,location,details,ack,guard,timeout,ready)
   return W.issue(name,{from=location},details,ack,guard,timeout,ready)
end
function W.poll()
   local p=W.pending
   if not p then return false end
   assert(W.time()<=p.deadline,"No receipt for "..p.name)
   local g=p.gesture
   if p.up then
      if W.frame<=p.up then return true end
      local result=p.ack()
      if result then
         assert(type(result)=="table","Missing receipt for "..p.name)
         W.record("accepted",{action=p.id,name=p.name,receipt=result})
         W.accepted=p.id;W.pending=nil
         W.waitSince=W.time()
      elseif W.trace and W.time()-p.issued>1.2 then
         W.inspectLayout("await "..p.name)
      end
   elseif p.pressed then
      local age=W.frame-p.down
      if age<1 then return true end
      if g.to and age<=4 then
         if W.trace and age==1 then W.inspectLayout("held "..p.name)end
         local f=age/4
         move(p,{x=g.from.x+(g.to.x-g.from.x)*f,y=g.from.y+(g.to.y-g.from.y)*f})
      else
         W.release()
      end
   elseif W.frame>p.start then
      if p.guard then assert(p.guard(),"Stale control for "..p.name)end
      if p.ready and not p.ready()then return true end
      if g.key then send(p,"keypressed",g.key,g.key,false)
      else send(p,"mousepressed",g.from.x,g.from.y,g.button,false,1)end
      p.pressed=true;p.down=W.frame
   end
   return true
end
end
