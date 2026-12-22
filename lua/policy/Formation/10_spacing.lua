-- Keep the simulated formation as the reference. In an input session, leave
-- room to select each body again without moving a teammate out of the way.
do
local F=Expedition.pilot
local area=Expedition.deployment
local radius,clearance,step=area.radius,18,2
local edge=math.floor(radius/step)*step
local function inside(x,y)
   return x>=area.left and x<=area.right and y>=area.top and y<=area.bottom
end
local offsets={}
for x=-edge,edge,step do
   for y=-edge,edge,step do
      local distance=x*x+y*y
      if distance<=radius*radius then offsets[#offsets+1]={x=x,y=y,d=distance}end
   end
end
table.sort(offsets,function(a,b)
   if a.d~=b.d then return a.d<b.d end
   if a.x~=b.x then return a.x>b.x end
   return a.y<b.y
end)
local function front(a,b)
   if a.x~=b.x then return a.x>b.x end
   if a.y~=b.y then return a.y<b.y end
   if a.role~=b.role then return a.role<b.role end
   return a.id<b.id
end

-- Minimize displacement and the squared shortfall to later targets. First
-- protect clearance to positions already fixed. If the disk is too crowded,
-- keep the largest possible gap to earlier positions within that disk.
function F.spread(roles)
   local order,used,out={},{},{}
   for i,a in ipairs(roles)do
      assert(type(a.id)=="number"and not used[a.id]and type(a.role)=="string","Invalid formation owner")
      assert(inside(a.x,a.y),"Outside the Stage 1 deployment area")
      order[i],used[a.id]=i,true
   end
   table.sort(order,function(i,j)return front(roles[i],roles[j])end)
   local cap=clearance*clearance
   for _,i in ipairs(order)do
      local a=roles[i]
      local gap,score=-1,math.huge
      for _,p in ipairs(offsets)do
         local x,y=a.x+p.x,a.y+p.y
         local penalty=p.d*10000
         if gap==cap and penalty>=score then break end
         if inside(x,y) then
            local nearest=cap
            for j,b in ipairs(roles)do
               if j~=i then
                  local q=out[j]or b
                  local dist=(x-q.x)^2+(y-q.y)^2
                  if dist<cap then
                     if out[j]then nearest=math.min(nearest,dist)
                     else
                        local lack=100*clearance-math.floor(math.sqrt(10000*dist)+.5)
                        penalty=penalty+lack*lack
                     end
                  end
               end
            end
            if nearest>gap or nearest==gap and penalty<score then
               gap,score=nearest,penalty
               out[i]={id=a.id,role=a.role,x=x,y=y}
            end
         end
      end
   end
   return out
end
end
