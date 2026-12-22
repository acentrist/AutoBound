-- Convert displayed inventory and roster records into policy inputs without modifying them.
do
local Core=Expedition.menus.coreIds
local B,T,V=Expedition.book,Expedition.transfer,Expedition.vanguard
local nextId=0
local identities=setmetatable({},{__mode="k"})
function W.knownId(u)return identities[u]end
W.branches={}
function W.id(u)
   local n=identities[u]
   if not n then nextId=nextId+1;n=nextId;identities[u]=n end
   return n
end
function W.lastId()return nextId end
function W.bindRoster(rows,detail,last)
   local list=W.b.rosterUnits
   assert(not W.started and nextId==0 and #list==#rows and #list==#detail and #list>0
          and last%1==0 and last<2^53,"Changed saved roster")
   local used={}
   for i,u in ipairs(list)do
      local id=rows[i].id
      assert(id%1==0 and id>0 and id<=last and not used[id]and not identities[u],"Invalid saved identity")
      used[id]=true;identities[u]=id
      W.branches[id]=detail[i].branch
   end
   nextId=last
end
function W.member(u)
   local id=W.id(u)
   if u.isShadowMinion then
      return {id=id,follower=true,kind=u.kind,tier=u.shadowTier,boss=u.isBossFollower,
              leaves=u.followerLeavesAtWave}
   end
   local v={id=id,symbol=assert(u.sym),grade=assert(u.grade),level=assert(u.absorbLV),
            rank=assert(u.rank),traits={},imprints={},awakened=#((u.awakening or {}).selected or {})}
   for i,m in ipairs(u.imprints or {})do v.imprints[i]={id=m.id,level=m.level}end
   for i,m in ipairs(u.randomOptions or {})do v.traits[i]={id=m.id,value=(m.variant or {}).value}end
   v.signature=T.signature(v)
   if v.rank>=2 then
      local observed=B.classes[u.subclassKey]or B.classes[u.subclass]
      assert(not observed or not W.branches[id]or observed==W.branches[id],"Selected class changed")
      local branch=observed or W.branches[id]
      if v.rank==2 then v.form=assert(branch,"Missing subclass")
      else
         local key=branch and B.forms[branch].children[1]
         v.owner=assert(key and B.forms[key].owner or u.owner,"Unknown rank three class")
      end
   end
   T.form(v)
   return v
end
function W.field()
   local b=assert(W.b)
   local f={units={},gear={},wave=W.wave,pressure=not not W.pressure}
   local raw,branches={},{}
   for i,u in ipairs(b.rosterUnits)do
      local x=W.member(u)
      assert(not raw[x.id],"Duplicate roster entry")
      f.units[i]=x;raw[x.id]=u
      if x.form then branches[x.id]=x.form end
   end
   for i,it in ipairs(ui._itemPurchased or {})do f.gear[i]={id=it.id,level=it.level}end
   return f,V.context(W.wave,f.gear,f.pressure,branches),raw
end
function W.grid()
   local code={}
   for _,row in ipairs(slot.grid or {})do
      for _,sym in ipairs(row)do code[#code+1]=sym=="Joker"and "J"or sym end
   end
   local s=table.concat(code)
   if #s==9 and not s:find("[^WASMDHJ]")then return s end
end
function W.inventory()
   local list,byId={},{}
   for _,r in ipairs(ui._equippedCoreRects or {})do
      local inst=r.inst
      if inst then
         local id=inst.id or (inst.def or {}).id
         assert(Expedition.menus.cores[id]and not byId[id],"Unrecognized core inventory")
         list[#list+1]=id
         byId[id]=r
      end
   end
   return list,byId
end
function W.coreButton(id)
   for i,r in ipairs(ui._equippedCoreRects or {})do
      local x=r.inst
      if x and (x.id or (x.def or {}).id)==id then return "core"..i end
   end
end
function W.core(id)
   local _,byId=W.inventory()
   return byId[id]
end
function W.equipped(id)return W.core(id)~=nil end
function W.level(id)
   for _,v in ipairs(ui._itemPurchased or {})do if v.id==id then return v.level end end
   return 0
end
function W.view()
   local v,c,raw=W.field()
   v.limit=W.limit;v.used=0
   for _,u in ipairs(v.units)do v.used=v.used+T.cost(u)end
   v.gold=coins;v.price=W.price();v.grid=assert(W.grid(),"Grid is in motion")
   v.harvest=true;v.guard=true;v.bastion=true;v.knight=true;v.spore=W.equipped(Core.SporeShroom)
   v.seal=W.equipped(Core.BloodlineSeal);v.double=W.equipped(Core.X2);v.hammer=W.equipped(Core.HammerOfFate)
   local model=T.copy(v);model.context=c
   return v,Expedition.pilot.roster(model),raw
end
function W.plan()
   local view,team=W.view()
   local choice=Expedition.pilot.supply(view,team)
   W.turn.plan=T.copy(choice)
   local ready
   W.turn.plan.ban,ready=Expedition.pilot.stamp(choice.ban,view.units)
   W.record("plan",{target=choice.target,task=choice.task,donor=choice.donor,bet=choice.bet,
                     paid=view.used,held=#view.units,ban=W.turn.plan.ban,fullBlind=ready})
   return choice
end
function W.startProfile()
   local b=assert(battlefield)
   assert((CurrentStage or stage)==1 and b.stage==1 and b.endless and (b.endless.stage or 1)==1
          and b.endless.seed and not b.sandboxMode,"Stage 1 Endless required")
   assert(b.wave and b.wave.id==0 and b.mode=="spin"and not b.gameOver and #b.rosterUnits==0,
          "Expected an empty field at W1")
   -- _nudgeEnabled is false until a settled board offers a shift.
   assert(W.nudgeChosen and not ui._blastEnabled,"Nudge machine required")
   local profile=W.profile
   assert(b.baseHP==profile.hp and coins==profile.gold and jungsu==profile.essence
          and coreFreeRerollsRemaining==profile.freeRedraws,
          "This strategy requires the reviewed starting profile")
   W.b=b;W.limit=profile.paidSlots;W.hp=b.baseHP;W.started=true;W.wave=1
   -- All six observed final slots charged 300 against a 350 base cost.
   W.lastDiscount=profile.lastDiscount
   W.waitSince=W.time()
   W.record("start",{wave=0,stage=1,empty=true,endless=true,hp=W.hp,machine="nudge",slots=W.limit,
                     favorites=ui._pickupCores,stone=(ui._boughtStone or {}).key,balance=W.paidBalance})
   W.status("Stage 1 Endless"..(W.paidBalance and " | "..W.paidBalance.." Originite left"or ""),true)
end
-- Only a boss follower due to retire may disappear on admission. Match
-- live fighters to the resulting roster, not to the pre-admission offsets.
function W.admission(units)
   local b=W.b
   local entered,ids,paid,live,positions={},{},{},{},{}
   for _,u in ipairs(units)do
      if u.follower and u.boss and u.leaves==W.wave then
         assert(W.wave%10==0 and u.tier=="boss","Unexpected follower expiry")
      else entered[#entered+1]=u end
   end
   assert(#entered==#b.rosterUnits,"Roster count changed on entry")
   for i,u in ipairs(b.rosterUnits)do
      ids[i]=W.id(u)
      assert(ids[i]==entered[i].id,"Roster identity changed on entry")
   end
   for _,actor in ipairs(b.allies or {})do
      local source=entered[actor.rosterIndex]
      if source and not live[source.id]then
         local expected=source.follower and "ENEMY_"..source.kind or source.symbol
         assert(actor.sym==expected,"Fighter identity changed on entry")
         live[source.id]=actor
      end
   end
   for _,u in ipairs(entered)do
      local actor=assert(live[u.id],"Missing admitted fighter")
      positions[#positions+1]={id=u.id,x=actor.x,y=actor.y}
      if not u.follower then paid[#paid+1]=actor end
   end
   return ids,paid,entered,positions
end
function W.lineup(entered)
   local data={phantom=0,seraph=0,overlord=0,followers=0,dual=0,paid=0}
   for _,u in ipairs(entered)do
      data.paid=data.paid+T.cost(u)
      if u.follower then data.followers=data.followers+1
      elseif u.owner=="W09"then data.phantom=math.max(data.phantom,u.level)
      elseif u.owner=="A09"then
         if u.level>data.seraph then
            data.seraph=u.level
            data.overlord=T.mark(u,"overlord")
         end
      elseif u.symbol=="A"and (u.grade=="advanced"or u.grade=="rare")
          and T.mark(u,"blind")>0 and T.mark(u,"earthquake")>0 then
         data.dual=data.dual+1
      end
   end
   return data
end
end
