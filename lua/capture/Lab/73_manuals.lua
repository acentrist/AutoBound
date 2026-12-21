-- Basic training manuals. The inventory and traits are explicit assignments.
-- A level above the shop cap represents a gear tier. Assignments here do not
-- certify that a particular actor can roll those traits or hold such a set.
do
local function manualForm(sym,grade,rank,branch)
 if rank==1 then return {grade=grade,rankOverride=rank}end
 local m=G.getPromotionOptions(spawnForm(sym,grade,1),2)[branch]
 local x=rank==2 and m or G.getPromotionOptions(spawnForm(sym,grade,2,m),3)[1]
 return {grade=grade,rankOverride=rank,subclass=x.id,subclassKey=x.id,subclassName=x.name}
end
local function entry(sym,grade,rank,branch,levels,reverse,options)
 local b,ui=field(1)
 local args=manualForm(sym,grade,rank,branch)
 local row={traits={},gear={},reads={},reverse=reverse}
 for i=1,6 do
    local idx=reverse and (7-i)or i
    local lv=tonumber(levels:sub(idx,idx))
    if lv>0 then
       local id=tostring(30+idx)
       local item=copy(assert(I.getById(id)))
       item.level=lv
       ui._itemPurchased[#ui._itemPurchased+1]=item
       row.gear[#row.gear+1]={id=id,level=lv}
    end
 end
 b:spawn(sym,1,args)
 local m=assert(b.rosterSpawnMeta[1])
 m.rankOverride=rank
 local list={}
 for key in options:gmatch("%d%d")do
    list[#list+1]=assert(R.rollForId(key,function()return .01 end),"Missing trait "..key)
 end
 m.randomOptions=list;m.randomOption=list[1]
 local function install(watch)
    watch(I,"levelValue",function(item,key)
       if type(item)=="table"and item.id then
           row.reads[item.id.."/"..key]=I.levelOf(item)
       end
    end)
 end
 observed(install,function()assert(b:beginBattle(area(),{}))end)
 local a=b.allies[1]
 row.actor=take(a,"sym rank grade hp maxhp atkTicks atkPeriod speed dmg distance")
 row.actor.owner=A.identity(a)
 for i,x in ipairs(a.randomOptions or {})do row.traits[i]=x.id end
 for _=1,4 do b:update(1/60)end
 row.after=take(a,"hp maxhp atkPeriod dmg atkTicks")
 return row
end
suites.manuals=function()
 local out={}
 local function observe(sym,g,rank,j,levels,reverse,traits)
    local part=rank==1 and "1"or rank==2 and "2."..j or "3."..j..".1"
    local key=table.concat({sym,g,part,levels,reverse and "rev"or "fwd",traits},"/")
    if not out[key] then out[key]=seeded(683,entry,sym,g,rank,j,levels,reverse,traits)end
 end
 for _,sym in ipairs(symbols)do
    for _,g in ipairs(sym=="Joker"and{"special"}or{"normal","advanced","rare","legendary","prism"})do
       for _,tr in ipairs({"none","26"})do
          for _,spec in ipairs({{1,0},{2,1},{2,2},{3,1},{3,2}})do
             observe(sym,g,spec[1],spec[2],"333333",false,tr)
          end
       end
    end
    if sym~="Joker"then
       for _,g in ipairs({"normal","prism"})do
          for _,tr in ipairs({"none","26","01","0126","02","0226","03","0326","32","2632","3226"})do
             local function run(id,rev)observe(sym,g,g=="normal"and 1 or 3,1,id,rev or false,tr)end
             run("000000")
             for lv=1,4 do
                local all=string.rep(tostring(lv),6)
                run(all)
                if tr=="none"or tr=="26"then
                   run(all,true)
                   for n=1,6 do run(string.rep("0",n-1)..lv..string.rep("0",6-n))end
                end
             end
             for _,code in ipairs({"123412","432143"})do run(code);run(code,true)end
          end
       end
    end
 end
 return out
end
end
