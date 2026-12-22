-- A visual trace of one controller request. The pointer never supplies input.
do
local current,sliding
local stats={targets=0,missing=0,native=0,sprite=0,errors=0}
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
         -- Some imprint buttons begin beyond the left side of the frame.
         -- The request is still held until the modal has finished sliding.
         if p.name=="intake"or p.name=="bulk_intake"then sliding=p;return end
         stats.missing=stats.missing+1
         stats.skipped=stats.skipped or {}
         local key=p.name or p.control.via
         stats.skipped[key]=(stats.skipped[key]or 0)+1
         current=nil
         return
      end
      sliding=nil
      local fromX,fromY=sample(t)
      current={id=p.id,start=t,duration=.14,x=fromX or ui.virtual.W*.5,y=fromY or ui.virtual.H*.5,
               tx=x,ty=y,dropX=a,dropY=b}
      stats.targets=stats.targets+1
      return
   end
   if p==sliding and step=="activate"then cue(p,r)end
   local s=current
   if not s or p.id~=s.id then return end
   if W.trace and p.control.via~="hammer"and step~="lift"then
      -- One opt-in frame per action type. The timed Hammer path stays light.
      pcall(W.inspectLayout,"pointer "..p.name)
   end
   if step=="focus"then
      local x,y=center(r)
      if not valid(x,y)then return end
      s.x,s.y=sample(t)
      s.tx,s.ty=x,y
      s.start=t;s.duration=.12
   elseif step=="lift"then
      if not valid(s.dropX,s.dropY)then current=nil;return end
      s.x,s.y,s.tx,s.ty=s.tx,s.ty,s.dropX,s.dropY
      s.start=t;s.duration=.14
   elseif step=="drop"or step=="activate"then
      if step=="activate"and type(r)=="table"and p.control.via~="symbol"then
         local x,y=center(r)
         if valid(x,y)then s.tx,s.ty=x,y end
      end
      s.x,s.y=s.tx,s.ty
      s.click=t
   end
end
function W.pointAt(...)
   if not pcall(cue,...)then current=nil;sliding=nil;stats.errors=stats.errors+1 end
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

-- Slotbound can draw its pointer on a canvas, in the final window pass,
-- or not at all. During a cue, defer only this exact texture and draw it
-- once on the finished frame. Focus changes never select a second icon.
local function decorate(g,image,x,y,scale,t)
   if g.getCanvas and g.getCanvas()then g.setCanvas()end
   g.origin()
   g.setScissor()
   if g.setShader then g.setShader()end
   g.translate(x,y)
   g.scale(scale)
   local click=current.click
   if click and t-click<.22 then
      local q=(t-click)/.22
      g.setColor(1,.83,.29,1-q)
      g.setLineWidth(1.2)
      g.circle("line",0,0,2+7*q)
   end
   local c=ui.cursor or {}
   local hx,hy=cursorHotspotX or c.hotspotX or 0,cursorHotspotY or c.hotspotY or 0
   g.setColor(1,1,1,1)
   g.draw(image,-hx,-hy)
end
function W.drawWithPointer(draw,...)
   local t=W.time()
   if sliding and sliding~=W.pending then sliding=nil end
   if sliding and sliding.delay<.25 then
      local ok,button=pcall(W.find,sliding.control.id)
      if ok and button then W.pointAt(sliding,button)end
   end
   if not current or W.done or W.inBattle or (W.inspectUntil and W.inspectUntil>t)then
      return draw(...)
   end
   local g=love.graphics
   local original,image=g.draw,cursorImage
   if not image or not original or not g.push or not g.pop then return draw(...)end
   local ok,x,y,scale=pcall(project,t)
   if not ok or not x then return draw(...)end
   local seen=false
   g.draw=function(texture,...)
      if not rawequal(texture,image)then return original(texture,...)end
      seen=true
   end
   local rendered,why=pcall(draw,...)
   g.draw=original
   if not rendered then error(why,0)end
   local pushed=pcall(g.push,"all")
   local shown=pushed and pcall(decorate,g,image,x,y,scale,t)
   if pushed then g.pop()end
   if not shown then stats.errors=stats.errors+1;current=nil
   elseif seen then stats.native=stats.native+1
   else stats.sprite=stats.sprite+1 end
end
end
