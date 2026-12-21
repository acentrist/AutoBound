-- Compare the signature on a constructed, ranked donor with its actual drop.
-- Adding Fortify or Amplify to the donor is a synthetic retention control.
do
local function one(sym,g,rank,j,tag)
 local subclass
 if rank>1 then
    local p=G.getPromotionOptions(spawnForm(sym,g,1),2)[j]
    subclass=(rank==2 and p or G.getPromotionOptions(spawnForm(sym,g,2,p),3)[1]).id
 end
 local b=lineup({{"W","prism"},{sym,g,rank,subclass}})
 local a,v=b.rosterUnits[1],b.rosterUnits[2]
 local r=take(v,"sym rank grade absorbLV subclassKey maxImprintSlots")
 r.before=slotInfo(assert(UIImp.getImprintFromUnit(v)))
 r.source=A.identity(v)
 if tag~="none"then
    local d=C.imprint.definitions[tag]
    v.imprints={{id=tag,level=5,maxLevel=#d.levels,rarity="normal",stats=copy(d.levels[5].stats)}}
 end
 r.held={}
 for i,t in ipairs(v.imprints or{})do r.held[i]=slotInfo(t)end
 r.loaded=slotInfo(assert(UIImp.getImprintFromUnit(v)))
 a.x=205;v.x=495;a.y=251;v.y=251
 local t=resolveVictim(b,a,v)
 r.grant=t.pending
 r.after=t.after.imprints
 r.gain=t.totalAbsorbLvGain
 r.inherited=t.bonusFromVictimImprints
 r.beforeLevel=t.bonusFromVictimLevel
 r.action=t.action.kind
 return r
end
suites.ranked_source=function()
 local out={}
 for _,sym in ipairs(symbols)do
    for _,g in ipairs(sym=="Joker"and{"special"}or C.unitGrades.order)do
       for _,pr in ipairs({{1,0},{2,1},{2,2},{3,1},{3,2}})do
          local n,j=pr[1],pr[2]
          local code=sym.."/"..g.."/"..(n==1 and"1"or n==2 and"2."..j or"3."..j..".1")
          local row={}
          for _,id in ipairs({"none","fortify","amplify"})do
             row[id]=seeded(223,one,sym,g,n,j,id)
          end
          out[code]=row
       end
    end
 end
 return out
end
end

-- Measure contact loss for a grid of fixed enemy stats. Separately test
-- whether Amplify changes cast hit geometry when a skill can fire.
do
local function synthetic(id,level)
 if level==0 then return {} end
 local d=C.imprint.definitions[id]
 return {{id=id,level=level,maxLevel=#d.levels,rarity="normal",stats=copy(d.levels[level].stats)}}
end
local function mitigate(lv,n)
 local b,a,en=startProbe("W09",synthetic("fortify",lv),"single")
 local e=en[1]
 e.dmg=n;e._baseDmg=n
 local hp=a.hp
 a.stunT=10
 for j=1,110 do
   b:update(1/60)
   if a.hp<hp then
      return {raw=n,damage=e.dmg,loss=hp-a.hp,tick=j}
   end
 end
 return {raw=n,damage=e.dmg,loss=hp-a.hp}
end
suites.fortify_contact=function()
 local out={}
 for lv=0,5 do
    local row={}
    for n=1,101 do
       row[n]=seeded(983,mitigate,lv,n)
    end
    out[lv+1]=row
 end
 return out
end
local function areaHits(key,lv,offset,shape)
 local b,a,en=startProbe(key,synthetic("amplify",lv),"crowd")
 local idx={}
 local r={owner=key,skill=a.skill._skillDataId,hits={},targets={},offset=offset,layout=shape,
      properties=take(a.skill,"range maxTargets radius width height"),lv=lv}
 local t=0
 local function attach(watch)
   watch(A,"skillBegin",function(u)
      if u==a and not r.begin then r.begin=t end
   end)
   watch(A,"afterDamage",function(_,u,v,n,o)
      if u==a and not o.basicAttack and idx[v] then
         r.targets[idx[v]]=(r.targets[idx[v]]or 0)+n
         if #r.hits<20 then r.hits[#r.hits+1]={tick=t,id=idx[v],n=n}end
      end
   end)
 end
 local function cast()
   for j=1,270 do
      t=j
      a.x=300;a.y=240
      if t==8 then a.skill.cdT=a.skill.cd;a.skill.ready=true end
      for i,e in ipairs(en)do
         idx[e]=i
         e.x=333;e.y=240
         if i>1 then
            if shape=="width"then e.y=240+(i==3 and -1 or 1)*(offset+(i==4 and 10 or 0))
            else e.x=333+offset+10*(i-2)end
         end
         e.hp=30000;e.maxhp=50000;e._baseMaxHP=50000;e.stunT=1
      end
      b:update(1/60)
   end
 end
 observed(attach,cast)
 r.damage=a._battleDamageDealt;r.skillDamage=a._battleSkillDamageDealt
 local list={}
 for j=1,4 do list[j]=r.targets[j]or 0 end
 r.targets=list
 return r
end
suites.amplify_area=function()
 local out={}
 for _,key in ipairs({"W09","W10","A09","A10","S09","S10","H09","H10","M09","M10","D09","D10"})do
    for _,shape in ipairs({"width","depth"})do
       for _,gap in ipairs({16,32,48,64,80,96,112})do
          for _,lv in ipairs({0,5})do
             out[table.concat({key,shape,gap,lv},"/")]=seeded(983,areaHits,key,lv,gap,shape)
          end
       end
    end
 end
 return out
end
end
