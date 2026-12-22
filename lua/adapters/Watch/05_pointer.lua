-- A visual trace of one controller request. The pointer never supplies input.
do
local current
local stats={targets=0,missing=0,native=0,sprite=0,overlay=0,errors=0}
if W.pointer then W.pointerStats=stats end

local function center(r)
   -- The spin control includes the entire vertical lever. Aim at its knob.
   if r.id=="spin"and not r.fy and r.h>2*r.w then
      return r.fx or r.x+r.w*.5,r.y+r.w/3
   end
   return r.fx or r.x+r.w*.5,r.fy or r.y+r.h*.5
end
local function unit(list,id)
   for _,r in ipairs(list)do
      if r.group=="unit"and W.knownId(r.id)==id then
         local x,y=center(r)
         return x,y,r.id
      end
   end
end
local function target(p,r)
   local method,v=p.control.via,p.info
   if method=="roster"then
      local x,y,u=unit(r,v.victim or v.id)
      if not u then return end
      if v.receiver then
         local a,b=unit(r,v.receiver)
         return x,y,a,b
      end
      -- The character anchor and its on-screen focus point differ.
      return x,y,x+(v.x-u.x),y+(v.y-u.y)
   elseif method=="hammer"then
      local g=lastLayout and lastLayout.grid
      if g then return g.x+(v.col-.5)*g.w/3,g.y+g.h*.5 end
   elseif method=="symbol"then
      local index=W.grid():find(v.target,1,true)
      if not index then return end
      local i=index-1
      return r.x+(i%3+.5)*r.w/3,r.y+(math.floor(i/3)+.5)*r.h/3
   else return center(r)end
end
local function valid(x,y)
   local v=ui.virtual
   return type(x)=="number"and type(y)=="number"and x>=0 and x<v.W and y>=0 and y<v.H
end
local function sample(t)
   local s=current
   if not s then return end
   local q=math.max(0,math.min(1,(t-s.start)/s.duration))
   q=q*q*(3-2*q)
   return s.x+(s.tx-s.x)*q,s.y+(s.ty-s.y)*q
end
local function cue(p,r,step)
   local t=W.time()
   if not step then
      local x,y,a,b=target(p,r)
      if not valid(x,y)then
         stats.missing=stats.missing+1
         stats.skipped=stats.skipped or {}
         local key=p.name or p.control.via
         stats.skipped[key]=(stats.skipped[key]or 0)+1
         current=nil
         return
      end
      local fromX,fromY=sample(t)
      current={id=p.id,start=t,duration=.14,x=fromX or ui.virtual.W*.5,y=fromY or ui.virtual.H*.5,
               tx=x,ty=y,dropX=a,dropY=b}
      stats.targets=stats.targets+1
      return
   end
   local s=current
   if not s or p.id~=s.id then return end
   if W.trace and p.control.via~="hammer"and step~="lift"then
      -- One opt-in frame per action type. The timed Hammer path stays light.
      pcall(W.inspectLayout,"pointer "..p.name)
   end
   if step=="lift"then
      if not valid(s.dropX,s.dropY)then current=nil;return end
      s.x,s.y,s.tx,s.ty=s.tx,s.ty,s.dropX,s.dropY
      s.start=t;s.duration=.14;s.dragging=true
   elseif step=="drop"or step=="activate"then
      if step=="activate"and type(r)=="table"and p.control.via~="symbol"then
         local x,y=center(r)
         if valid(x,y)then s.tx,s.ty=x,y end
      end
      s.x,s.y=s.tx,s.ty
      s.dragging=false;s.click=t
   end
end
function W.pointAt(...)
   if not pcall(cue,...)then current=nil;stats.errors=stats.errors+1 end
end

-- Invert the same window-to-game transform used by player hover. Sample
-- inside the viewport so even a clamped, letterboxed view can be mapped.
local function project(t)
   local x,y=sample(t)
   local w,h=love.graphics.getDimensions()
   local v=ui.virtual
   local scale=math.min(w/v.W,h/v.H)
   if scale<=0 then return end
   local cx,cy=w*.5,h*.5
   local sx,sy=scale,scale
   if type(toVirtual)=="function"then
      local dx,dy=v.W*scale*.25,v.H*scale*.25
      local l,u=toVirtual(cx-dx,cy-dy)
      local r,b=toVirtual(cx+dx,cy+dy)
      if r<=l or b<=u then return end
      sx,sy=2*dx/(r-l),2*dy/(b-u)
      x,y=cx+(x-(l+r)*.5)*sx,cy+(y-(u+b)*.5)*sy
   else
      x,y=cx+(x-v.W*.5)*sx,cy+(y-v.H*.5)*sy
   end
   if x>=0 and x<w and y>=0 and y<h then return x,y,math.min(sx,sy)end
end

-- Reposition only the native cursor image in the window pass. A canvas,
-- missing asset or unfamiliar draw signature leaves the original call intact.
local function hotspot()
   local c=ui.cursor or {}
   return cursorHotspotX or c.hotspotX or 0,cursorHotspotY or c.hotspotY or 0
end
local function nativeXY(g,x,y,angle,sx,sy,ox,oy)
   if (g.getCanvas and g.getCanvas())or (angle or 0)~=0 then return end
   if g.inverseTransformPoint then x,y=g.inverseTransformPoint(x,y)end
   local hx,hy=hotspot()
   return x+((ox or 0)-hx)*(sx or 1),y+((oy or 0)-hy)*(sy or sx or 1)
end
local function decorate(g,x,y,scale,t,native,image)
   g.origin()
   g.setScissor()
   g.translate(x,y)
   g.scale(math.max(1,math.min(4,scale)))
   local click=current.click
   if click and t-click<.22 then
      local q=(t-click)/.22
      g.setColor(1,.83,.29,1-q)
      g.setLineWidth(1.2)
      g.circle("line",0,0,2+7*q)
   end
   if not native then
      -- Slotbound can omit its own draw, e.g. when the physical mouse
      -- leaves the game. Use its loaded image and the same hotspot.
      if image and g.draw then
         local hx,hy=hotspot()
         g.setColor(1,1,1,1)
         if pcall(g.draw,image,-hx,-hy)then return "sprite"end
      end
      -- A small outlined arrow remains legible on both dark and light cards.
      g.setColor(.12,.08,.14,1)
      g.polygon("fill",0,0,1,11,5,7.6,11,7)
      g.polygon("fill",3,6,6,12,9,10.5,6,5)
      g.setColor(1,current.dragging and .65 or .88,.39,1)
      g.polygon("fill",1,1.9,1.8,8.8,4.3,6.6,8,6.1)
      g.polygon("fill",3.5,5,6.5,10.6,7.5,10,5,5)
      return "overlay"
   end
end
function W.drawWithPointer(draw,...)
   local t=W.time()
   if not current or W.done or W.inBattle or (W.inspectUntil and W.inspectUntil>t)
      or (current.click and t-current.click>.45 and not W.pending)then return draw(...)end
   local ok,x,y,scale=pcall(project,t)
   if not ok or not x then return draw(...)end
   local g=love.graphics
   local original,image=g.draw,cursorImage
   local native,drawn=false,false
   if original and image then
      g.draw=function(texture,...)
         if not rawequal(texture,image)then return original(texture,...)end
         drawn=true
         local a,b=...
         if type(a)=="number"and type(b)=="number"then
            local mapped,px,py=pcall(nativeXY,g,x,y,select(3,...))
            if mapped and px and py then
               native=true
               return original(texture,px,py,select(3,...))
            end
         end
         return original(texture,...)
      end
      local rendered,why=pcall(draw,...)
      g.draw=original
      if not rendered then error(why,0)end
   else draw(...)end
   if native then stats.native=stats.native+1 end
   if not g.push or not g.pop or (native and (not current.click or t-current.click>=.22))then return end
   if not pcall(g.push,"all")then return end
   local success,mode=pcall(decorate,g,x,y,scale,t,native,not drawn and image)
   g.pop()
   if not success then stats.errors=stats.errors+1;current=nil
   elseif mode then stats[mode]=stats[mode]+1 end
end
end
