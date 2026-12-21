-- Selection here is a declared experimental input. Keep one strong
-- receiver, select on current traits only and never inspect a future draw.
do
local weight={normal=1,advanced=2,rare=3,special=3,legendary=4,prism=5}
local function quality(u)
   local level=math.min(100,u.absorbLV)
   return (u.grade=="prism"and 20000 or 0)+weight[u.grade]*80+level*10+(u.rank or 1)*80+
          (({A=10,W=9,S=6,M=8,D=7,H=3,Joker=5})[u.sym])
end
local function pick(b,avoid,sign,filter)
   local v,best
   for _,u in ipairs(b.rosterUnits)do
      if u~=avoid and (not filter or filter(u))then
         local x=sign*quality(u)
         if not v or x>best then v,best=u,x end
      end
   end
   return v
end
-- The experimental training arms start to differ only when a Prism is
-- available. For all other receivers keep the original imprint preferences.
local cheap={{"W","brace"},{"A","volley"},{"S","pierce"},{"D","relentless"},{"M","transfer"}}
local function progress(a)
   local t={}
   for _,imp in ipairs(a.imprints or {})do t[imp.id]=imp.level end
   return t
end
local function nextSymbol(s,a,opts)
   local level=progress(a)
   local code=gridString(s.slot.grid)
   local target,best
   for _,p in ipairs(cheap)do
      local sym,k=p[1],p[2]
      if (level[k]or 0)<5 then
         local donor=pick(s.b,a,-1,function(u)return u.sym==sym and u.grade~="prism" and u.absorbLV==1 end)
         local score=(donor and 100 or 0)+(code:find(sym)and 10 or 0)+(level[k]or 0)
         if not best or score>best then best=score;target=sym end
      end
   end
   return target or opts.target
end
local function receiverPlan(opts,a)
   if opts.train and a.grade=="prism"then
      local plan=copy(opts)
      plan.imprints={}
      for i,p in ipairs(cheap)do plan.imprints[i]=p[2]end
      return plan
   end
   return opts
end
-- Count only offers presented to a Prism on this path. Among eligible
-- Prisms prefer a credit to a conversion, then fewer lost levels, then
-- the more developed matching slot. Break ties in roster order.
local function frequent(s,victim)
   local seen=s.signatureCounts or {}
   s.signatureCounts=seen
   local tag=UIImp.getImprintFromUnit(victim).id
   seen[tag]=(seen[tag]or 0)+1
   local best,receiver,drop
   for _,u in ipairs(s.b.rosterUnits)do
      if u~=victim and u.grade=="prism"then
         local rank,lowest,level
         local held=u.imprints or {}
         for _,imp in ipairs(held)do
            if imp.id==tag then level=imp.level end
            local n=seen[imp.id]or 0
            if not rank or n<rank or n==rank and imp.level<lowest.level then
               rank=n;lowest=imp
            end
         end
         local old,score
         if level then score=level==5 and 5 or 101+level
         elseif #held<5 then score=101
         elseif seen[tag]>rank then score=101-10*lowest.level;old=lowest.id
         else score=0 end
         if not best or score>best then best=score;receiver=u;drop=old end
      end
   end
   local order={}
   if drop then
      order[1]=tag
      for _,imp in ipairs(receiver.imprints)do
         if imp.id~=drop then order[#order+1]=imp.id end
      end
   end
   return assert(receiver),{imprints=order}
end
local function consume(s,opts,rec,victim)
   local b=s.b
   local a=pick(b,victim,1)
   if not a then return end
   if not victim then
      victim=pick(b,a,-1,function(u)return u~=s.hold end)or pick(b,a,-1)
   end
   if not victim then return end
   if opts.split and a.absorbLV>=opts.split and not(opts.train and a.grade=="prism")then
      local alt=pick(b,victim,1,function(u)return u~=s.hold and u.absorbLV<opts.split end)
      if alt then a=alt end
   end
   if s.hold==victim then s.hold=nil end
   local plan
   if opts.train=="frequency"and a.grade=="prism"then a,plan=frequent(s,victim)
   else plan=receiverPlan(opts,a)end
   Journey.consume(s,plan,a,victim,rec.steps)
   s.update(1/60)
   return true
end
function Journey.trim(s,opts,rec,limit)
 local b=s.b
 while b:getOwnedUnitCount()>limit do
    assert(consume(s,opts,rec))
 end
end
function Journey.reserve(s,opts,rec)
 if not opts.save then return end
 local b=s.b
 local a=pick(b,nil,1)
 local target=opts.target
 if opts.train=="rotate"and a and a.grade=="prism"then
    target=nextSymbol(s,a,opts)
    rec.planReceiver=Journey.identity(s,a)
    rec.planSlots=progress(a)
    rec.planGrid=gridString(s.slot.grid)
    rec.planDonors={}
    for _,u in ipairs(b.rosterUnits)do
       if u~=a and u.grade~="prism"and u.absorbLV==1 then rec.planDonors[u.sym]=true end
    end
    rec.nextTarget=target
 end
 s.target=target
 local v=pick(b,a,-1,function(u)return u.sym==target and u.grade~="prism" and u.absorbLV==1 end)
 if v then
    rec.reserve=Journey.identity(s,v)
    s.hold=v
 end
end
function Journey.redeem(s,opts,rec)
 if not s.hold then return end
 rec.redeem=Journey.identity(s,s.hold)
 assert(consume(s,opts,rec,s.hold))
end
end

do
local function inventory(ui)
   local out={}
   for i,x in ipairs(ui._itemPurchased)do
      out[i]={id=x.id,level=x.level}
   end
   return out
end
Journey.inventory=inventory
local function shop(s,opts,rec)
 local b,ui,env=s.b,s.ui,s.env
 local items=opts.items
 if not items or env.jungsu<2 then return end
 local first=not ui._itemOffers
 local rows={initial=env.jungsu,previous=inventory(ui),deals={},first=first,actions={}}
 rec.shop=rows
 Journey.panel(s,function(t,b,p,idle,press)
   if first then p._itemOffers=nil end
   rows.visit=Journey.visit(t,b,p,idle,press)
   local function hand()
      local page=Journey.marketState(p)
      page.used=not not b._shopDiscountUsed
      rows.deals[#rows.deals+1]=page
   end
   hand()
   for j=1,10 do
      local buy,card
      local worth=0
      for i,v in ipairs(p._itemOffers)do
         if not p._itemShopPurchased[i]then
            local level=0
            for _,held in ipairs(p._itemPurchased)do if held.id==v.id then level=held.level end end
            if (level>0 or #p._itemPurchased<t.getItemInventoryCapacity())and level<v.maxLevel then
               local cost=t.__slotShopDiscountFor(v.prices[level+1])
               for n,k in ipairs(items)do
                  if k==v.id and 100-n>worth and t.jungsu>=(opts.keep or 0)+cost then
                     buy=i;card=v.id;worth=100-n
                  end
               end
            end
         end
      end
      if buy then
         p.hitTestItemShopSlots=function()return {kind="sell",index=buy}end
      elseif j<=2 and (p._freeRerollPending or (p._itemRerollCost<=2 and t.jungsu>=5))then
         p.hitTestItemShopSlots=function()return {kind="reroll",index=1},"reroll"end
      else break end
      idle.hitTestItemShopSlots=p.hitTestItemShopSlots
      local a={id=card,pos=buy,start=t.jungsu,deal=#rows.deals,price=p._itemRerollCost,free=p._freeRerollPending}
      rows.actions[j]=a
      press(550,420,1)
      a.left=t.jungsu
      a.shop=inventory(p)
      if not buy then hand()
      else assert(p._itemShopPurchased[buy],"Failed item purchase "..card.." at "..a.start)end
   end
   rows.stock=Journey.marketState(p)
 end,true)
 rows.final=env.jungsu;rows.current=inventory(ui)
end
Journey.shop=shop
end

do
local function hasCore(k)
 return K.isOwned(assert(K.getById(k)))
end
local function allowed(s,k)
 local d=assert(K.getById(k))
 return K.isOwned(d)and s.env.isManualCoreUsable(d,K)
end
function Journey.arm(s,row,w,opts)
 local slot,env,ui=s.slot,s.env,s.ui
 local target=opts.target
 local n=env.spinsInWave+1
 if env.spinsLeft<=0 or env.freeSpinCredits==0 and env.coins<row.price then return end
 local ctx=spinFixture(slot,ui,w,n)
 ctx.isPaidSpin=env.freeSpinCredits==0
 if allowed(s,"12")and row.grid:find(target)then
   row.crown=K.selectOldCrownSymbol(target,ctx)
 end
 if allowed(s,"04")and (not opts.banAt or n>=opts.banAt)then
    for _,key in ipairs(opts.banOrder or ordinary)do
       if key~=target and row.grid:find(key)and K.selectBanStampSymbol(key,ctx)then
          row.ban=key;break
       end
    end
 end
 if opts.double and n==opts.double and allowed(s,"07")and env.coins>=row.price+200 then
     row.double=K.setX2Armed(true,ctx)
 end
end
-- Use only visible cells. Average over a hypothetical uniform incoming
-- symbol to prioritize the best direction for a single nudge.
local function score(slot,col,direction)
 local sum=0
 for _,sym in ipairs(ordinary)do
    local grid=copy(slot.grid)
    if direction==1 then
       grid[3][col]=grid[2][col];grid[2][col]=grid[1][col];grid[1][col]=sym
    else
       grid[1][col]=grid[2][col];grid[2][col]=grid[3][col];grid[3][col]=sym
    end
    for _,line in ipairs(slot:evaluateGrid(grid))do
       if line<6 or line==5+col then sum=sum+1 end
    end
    if S.isJackpotGrid(grid)then sum=sum+100 end
 end
 return sum
end
function Journey.assist(s,r,w,opts,stage)
 local slot,env,ui=s.slot,s.env,s.ui
 if S.isJackpotGrid(slot.grid)then return end
 if s.machine=="blast"then
   local target=opts.target
   local row
   if not M.blastable(slot.grid,target)then
      if allowed(s,"41")then
         local code=gridString(slot.grid)
         for i=1,3 do
            local line=code:sub(3*i-2,3*i)
            if line:match("[^J]")==target and M.blastableRow(slot.grid,i)then row=i;break end
         end
      end
      if not row then return end
   end
   if row then K.hot_chili.setArmed(true,w)end
   local usable,why=env.canUseBlastNow()
   if usable then
      local ok,reason=slot:startBlast(target,{waveId=w,row=row})
      if ok then
         ui._blastUsedWaveId=w
         if row then K.hot_chili.consume(w)end
         r.blast=row or target
         stage("blast")
      else r.reason=reason or "declined"end
   else r.reason=why end
   if row then K.hot_chili.setArmed(false,w)end
   return
 end
 if not ui._nudgeEnabled then return end
 local col,direction,best
 for x=1,3 do
   local ok,why=s.nudge(x)
   if ok then
      for d=1,(hasCore("36")and -1 or 1),-2 do
         local t=score(slot,x,d)
         if not best or t>best then col,direction,best=x,d,t end
      end
   else r.reason=why end
 end
 if not col then return end
 if best<6 and (env.spinsLeft>0 and env.coins>=s.price())then return end
 local ok,reason=slot:nudgeColumn(col,{waveId=w,spentNudge=true,direction=direction,cycle=false})
 if ok then
    ui._nudgeUsedWaveId=w;ui._nudgeUsedSpinWaveId=w;ui._nudgeUsedSpinIndex=env.spinsInWave
    r.reel=col;r.direction=direction;r.score=best
    stage("nudge")
 else r.reason=reason or "declined"end
end
end

do
local function cards(s)
 local r={}
 local st,ui=s.stone,s.ui
 for index=1,3 do
    local d=st.cardStone(ui,index)
    if d then
        local id=ui._stoneQuests[d.key]
        local q=id and Q.get(id)
        r[index]={id=d.id,quest=id,owned=ui._ownedStones[index],details=q and take(q,"id completed current target failed assignedWave completedWave")}
    else r[index]=false end
 end
 return r
end
Journey.cards=cards
function Journey.rewards(s,opts,r)
 local st,slot,ui,b,env=s.stone,s.slot,s.ui,s.b,s.env
 local before=Journey.snapshot
 r.board=cards(s)
 r.stones={}
 if not opts.claim then return end
 for i=1,3 do
    local d=st.cardStone(ui,i)
    local id=d and ui._stoneQuests[d.key]
    local quest=id and Q.get(id)
    if quest and quest.completed and ui._ownedStones[i]==0 and st.canActivate(ui,b,slot)then
       local a={stone=d.id,quest=id,index=i,before=before(s)}
       r.stones[#r.stones+1]=a
       a.used=st.useCard(i,d)
       if a.used then
          a.activated=before(s)
          for j=1,150 do
             s.update(1/60)
             if ui._stoneActivated.phase=="active"then
                a.started=s.start(false);a.tick=j;break
             end
          end
          assert(a.started,"Stone start failed")
          for j=1,35 do slot:update(.1)end
          assert(slot.result.checked and slot.result.isStoneSpin,"No stone spin")
          a.draw=s.drain()
          if slot.result.stonePack.pick then
             local m=assert(b.classSelect)
             assert(m.stonePick)
             local pos=1
             local rank={normal=1,advanced=2,special=3,rare=3,legendary=4,prism=5}
             for j,card in ipairs(m.options)do
                if rank[card.mercCandidate.grade]>rank[m.options[pos].mercCandidate.grade]then pos=j end
             end
             a.omen=pos
             assert(m.onMercContractSelect(m.options[pos].mercCandidate))
             b.classSelect=nil
          end
          for j=1,10 do s.tick(1/60)end
          -- Stone grants can open a promotion immediately. Capture the
          -- joined body before those choices change its class or traits.
          Journey.members(s,a,a.before.count)
          Journey.choices(s,opts,r.steps)
          s.update(1/60)
          a.after=before(s)
          Journey.resolveCores(s,opts,r.hands)
       end
    end
 end
end
end

do
function Journey.door(s,opts,r)
 local b,ui,env=s.b,s.ui,s.env
 local menu=assert(E.doorOffer(b,ui))
 local depth=b.endless.doorDepth
 local event={cards={},depth=depth,hands={},before=Journey.snapshot(s)}
 r.door=event
 local score
 for i,c in ipairs(menu.doors)do
    event.cards[i]=take(c,"body gear reward")
    for j,role in ipairs(opts.door or {"core","gold","essence","fate"})do
       if c.reward==role and (not score or j<score)then
          score=j;event.pos=i
       end
    end
 end
 local selected=assert(E.chooseDoor(b,event.pos))
 event.grant=selected.reward
 local function bind(v)
   if v==Q then return Q end
   error("New door dependency")
 end
 env.__slotGrantBonusCoreChoice=privateHandler(_G.__slotGrantBonusCoreChoice,env,bind)
 local reward=privateHandler(_G.__slotEndlessDoorReward,env,bind)
 event.received=reward(selected)
 event.after=Journey.snapshot(s)
 Journey.resolveCores(s,opts,event.hands)
 event.final=Journey.snapshot(s)
 event.held=Journey.owned()
 assert(not b.endless.doorDepth,"Door still active")
end
end

-- Build a well trained bench for later-boundary controls. All
-- donors and recipient bodies have no acquisition cost in this fixture.
do
function Journey.setup(s,opts,data)
 local fixture=opts.control
 if not fixture then return end
 local b,env=s.b,s.env
 local log={steps={},basis=Journey.snapshot(s)}
 data.setup=log
 local sources=donorTypes()
 local function spawn(sym,grade)
    b:spawn(sym,1,{grade=grade})
    local i=#b.rosterSymbols
    local meta=b.rosterSpawnMeta[i]
    meta.randomOption=nil;meta.randomOptions={}
    for j=1,6 do s.tick(1/60)end
    return assert(b.rosterUnits[i])
 end
 -- These are grants, with costs and initial class traits excluded.
 for _,sym in ipairs({"W","A","M"})do
    local a=spawn(sym,"prism")
    for _,id in ipairs({"majesty","ruin","poison","lifesteal","revival"})do
       local source=assert(sources[id])
       for n=1,5 do
          local v=spawn(source[1],source[2])
          Journey.consume(s,opts,a,v,log.steps)
       end
    end
    local v=spawn("W","normal")
    v.absorbLV=3*72
    Journey.consume(s,opts,a,v,log.steps)
    assert(a.rank==3 and a.absorbLV==100 and A.stage(a)==3,"Missing bench promotion")
    assert(#a.imprints==5)
    for _,t in ipairs(a.imprints)do assert(t.level==5,"Unfinished bench imprint")end
 end
 log.field=Journey.roster(s)
 local ids={"08","11","16","18","20","23","30"}
 for _,id in ipairs(ids)do K.select(copy(K.getById(id)),b)end
 env.coreSelectionsMade=7
 env.scrollIntroAnim.spinCountdown=1
 log.held=Journey.owned()
 log.start=Journey.snapshot(s)
end
end

do
local function attachMembers(s,record,offset)
 local members={}
 for i=offset+1,#s.b.rosterUnits do members[#members+1]=Journey.describe(s,s.b.rosterUnits[i])end
 record.joined=members
end
Journey.members=attachMembers
function Journey.snapshot(s)
 local b,env=s.b,s.env
 local q=take(env,"spinCount spinsLeft freeSpinCredits paidSpinsInWave spinCost coins jungsu spinsInWave coreSelectionsMade coreFreeRerollsRemaining")
 q.hp=b.baseHP;q.terminal=b.gameOver==true;q.mode=b.mode
 q.pending=b._comebackGuaranteedSpinPending==true
 q.count=#b.rosterUnits;q.slots=b:getOwnedUnitCount()
 q.door=b.endless.doorDepth;q.finished=b.wave.id
 q.wait=env.scrollIntroAnim.spinCountdown
 return q
end
function Journey.spin(s,opts,rec)
 local b,env,slot=s.b,s.env,s.slot
 local w=rec.wave
 s.update(1/60)
 local q={before=Journey.snapshot(s),grid=gridString(slot.grid),price=s.price(),blink=s.blink.active,stages={}}
 rec.spins[#rec.spins+1]=q
 Journey.arm(s,q,w,opts)
 if s.armHammer then s.armHammer(s,q,w,opts)end
 q.mirror=K.isOwned(K.getById("08"))
 q.bloodline=K.isOwned(K.getById("15"))
 q.sealBefore=Journey.seal()
 local buildGrid=slot.buildResultGrid
 slot.buildResultGrid=function(self,...)
    local g=buildGrid(self,...)
    q.generated=gridString(g)
    return g
 end
 q.drawStart=drawCountNow()
 q.ok=s.start(false)
 q.drawEnd=drawCountNow()
 q.sealAfter=Journey.seal()
 slot.buildResultGrid=buildGrid
 q.admitEssence=env.jungsu
 q.balance=env.coins
 if q.ok then
    q.prepared=gridString(slot.pendingGrid)
    q.paid=env.lastSpinWasPaid
    q.charged=env.lastPaidSpinCost
    q.forced={}
    local mods=slot._coreSpinMods
    for _,c in ipairs(mods.forceCells)do q.forced[#q.forced+1]={3*(c.row-1)+c.col,c.symbol}end
    for _,c in ipairs(mods.forceJokerCells)do q.forced[#q.forced+1]={3*(c.row-1)+c.col,"J"}end
 end
 q.comeback=b._comebackGuaranteedSpinPending==true
 q.waveOne=slot._wave1GuaranteeArmed==true
 if not q.ok then return false end
 q.special=take(slot._hiddenLuckSpinContext or {},"eligible wave1GuaranteeArmed specialGuaranteed waveSpinIndex prospectiveLossStreak prospectiveLuckDebt")
 q.pity=slot._winPityForcedThisSpin==true
 q.force=slot.forceWinOnce==true
 q.mods=modifierSummary(slot._coreSpinMods)
 q.spore=slot._coreSpinMods.sporeSymbol
 if q.armedHammer then s.stopHammer(slot,q,opts.target)end
 local function settle(key)
   for i=1,35 do slot:update(.1)end
   if key=="draw"then Journey.reveal(s,q,q.before.spinCount)end
   assert(slot.result.checked and not slot.spin.active,"Unfinished slot")
   local part=s.drain()
   part.phase=key;q.stages[#q.stages+1]=part
   Journey.cascade(s,q.stages)
   for _=1,5 do s.tick(1/60)end
   s.update(1/60)
   return part
 end
 local function stage(key)
   local r=settle(key)
   if slot._witchTorchPending then
      s.continue()
      r=settle(key.."Torch")
      assert(not slot._witchTorchPending)
   end
   return r
 end
 stage("draw")
 Journey.assist(s,q,w,opts,stage)
 Journey.choices(s,opts,rec.steps)
 Journey.resolveCores(s,opts,rec.hands)
 q.after=Journey.snapshot(s)
 attachMembers(s,q,q.before.count)
 return true
end
function Journey.battle(s,opts,rec)
 local b,env=s.b,s.env
 s.update(1/60)
 local state=Journey.snapshot
 rec.field=Journey.roster(s)
 rec.equipment=Journey.inventory(s.ui)
 rec.pre=state(s)
 rec.blink=s.blink.active
 rec.can=env.__slotCanStartBattleNow()
 s.request(true)
 rec.armed=env.waveTimer.manualStart
 rec.geometry=StageField.snapshot(b)
 rec.entered=s.enter(copy(s.rect))
 rec.admitted=take(b.area,"x y w h")
 rec.start=state(s)
 rec.actors=#b.allies
 rec.shield=b._earlyBaseShieldUsed==true
 assert(rec.entered,"Admission failed")
 rec.source=E.tableWave(b,rec.wave)
 rec.hosts=copy(E.waveTribes(b,rec.wave))
 local actors={}
 local ledger=#s.receipts
 rec.guests={}
 rec.fighters={}
 for _,u in ipairs(b.allies)do
    if u.rosterIndex and rec.field[u.rosterIndex] and not actors[u.rosterIndex]then
       actors[u.rosterIndex]=u
       local d=take(u,"sym grade rank hp maxhp dmg atkPeriod absorbLV x y")
       d.id=rec.field[u.rosterIndex].id
       if u.isShadowMinion then d.follower=true end
       rec.fighters[u.rosterIndex]=d
    else
       rec.guests[#rec.guests+1]=take(u,"sym grade rank hp maxhp dmg atkPeriod x y isDecoyDummy isStructure isTower isGuardianGolem")
    end
 end
 local coin=b.onCoinEvent
 rec.credits={}
 b.onCoinEvent=function(entry)
    local a=entry.source
    local cell=type(a)=="table"and a.rosterIndex and rec.field[a.rosterIndex] or nil
    rec.credits[#rec.credits+1]={amount=entry.amount,owner=cell and cell.id}
    return coin(entry)
 end
 local finish=b.onWaveEnd
 b.onWaveEnd=function(evt)
   rec.event=take(evt,"duration waveId allyDeaths victory")
   rec.settle=state(s)
   rec.loot=b._endlessGold or 0
   rec.income={}
   for i=ledger+1,#s.receipts do rec.income[#rec.income+1]=s.receipts[i]end
   finish(evt)
 end
 for tick=1,opts.battleLimit or 10800 do
    s.tick(1/60)
    if b.gameOver or b.mode~="battle"then rec.ticks=tick;break end
 end
 b.onWaveEnd=finish
 b.onCoinEvent=coin
 rec.payments={}
 for i=ledger+1,#s.receipts do rec.payments[#rec.payments+1]=s.receipts[i]end
 for i,u in pairs(actors)do
    rec.fighters[i].result=take(u,"hp alive _battleDeaths _battleKills _battleDamageDealt _battleTaken _battleHealed _battleSkillDamageDealt")
 end
 rec.close=state(s)
 rec.shieldAfter=b._earlyBaseShieldUsed==true
 assert(rec.ticks,"Battle timeout")
end
function Journey.series(data,build,opts,driver)
 local s=build(opts)
 local b,env=s.b,s.env
 local state=Journey.snapshot
 s.rect=StageField.configure(b,s.ui,opts.wide)
 data.geometry=StageField.snapshot(b)
 data.limit=s.info.getMaxUnitBonus+5
 if opts.control then Journey.setup(s,opts,data)end
 data.initial=state(s);data.map=b.endless.seed;data.difficulty=b.difficulty
 data.cores=Journey.owned()
 data.choices=copy(K.favoriteSet())
 if driver then driver:begin(s,data)end
 for k=1,opts.waves do
    local w=b.wave.id+1
    local r={wave=w,spins={},steps={},hands={},open=state(s)}
    data.rows[k]=r
    if driver then driver:open(s,r)end
    r.calls={open=drawCountNow()}
    s.phase="open"
    r.sealOpen=Journey.seal()
    s.update(1/60)
    Journey.choices(s,opts,r.steps)
    if s.stone then Journey.rewards(s,opts,r)end
    r.sealAfterStones=Journey.seal()
    if w<=3 and opts.contract then r.contract=Journey.hire(s,{},opts.target)end
    Journey.shop(s,opts,r)
    r.calls.shop=drawCountNow()
    -- Only postpone a planned first-draw transfer on the one wave in
    -- which a pending Comeback Lever would overlap Bloodline Seal.
    local plan=opts
    if driver then plan=driver:plan(s,r,opts)end
    if opts.train=="rotate"then
       plan=copy(opts);plan.target=s.target or opts.target;r.target=plan.target
    end
    if opts.deferLever and s.hold and b._comebackGuaranteedSpinPending and K.isOwned(K.getById("15"))then
       plan=copy(opts);plan.consumeAt=2;plan.double=2;r.deferred=true
    end
    for n=1,plan.draws do
       s.phase="draw"..n
       if driver and driver.prepare then driver:prepare(s,r,plan,n,data.limit)
       else
          if n==plan.consumeAt then Journey.redeem(s,plan,r)end
          Journey.trim(s,opts,r,data.limit)
       end
       if not Journey.spin(s,plan,r)then break end
    end
    r.calls.spins=drawCountNow()
    s.phase="field"
    if driver and driver.deploy then driver:deploy(s,r,opts,data.limit)
    else
       if s.hold then r.expired=Journey.identity(s,s.hold);s.hold=nil end
       Journey.reserve(s,opts,r)
       if opts.trim then Journey.trim(s,opts,r,opts.trim)end
       if s.hold then
          assert(Journey.identity(s,s.hold)==r.reserve,"Unknown reserved donor")
       else r.reserve=nil end
    end
    r.held=Journey.owned()
    r.sealPre=Journey.seal()
    r.stock=Journey.marketState(s.ui)
    r.calls.ready=drawCountNow()
    if driver then driver:battle(s,opts,r)
    else Journey.battle(s,opts,r)end
    r.calls.battle=drawCountNow()
    r.sealClose=Journey.seal()
    if s.stone then r.closing=Journey.cards(s)end
    if b.gameOver then
       if driver then driver:finish(s,r,data)end
       break
    end
    r.refresh=Journey.transition(s.up,s.ui,true,w,nil,I.offer)
    r.calls.refresh=drawCountNow()
    if b.endless.doorDepth then
       Journey.door(s,opts,r)
    end
    r.after=state(s)
    r.sealNext=Journey.seal()
    r.calls.close=drawCountNow()
    if driver then driver:finish(s,r,data)end
 end
 return data
end
end

do
local families={
   reference={"15","12","07","04","13","19","39","22"},
   freshClover={"15","12","07","04","13","19","22","30"},
   goldOnly={"15","12","07","04","13","19","22","23"},
   tornSeed={"15","12","07","04","13","19","22","14"},
   tornGold={"15","12","07","04","19","22","14","23"},
   tornWild={"15","12","07","04","19","22","14","27"},
   tornClover={"15","12","07","04","19","22","14","30"},
   torchReverse={"15","27","12","07","04","19","39","36"},
   tornCandle={"15","27","12","07","04","19","39","14"},
   hotSecond={"15","45","27","12","07","04","41","22"},
   tornHot={"15","45","27","12","07","04","41","14"},
   value={"30","20","15","07","27","11","31","23"},
   mixed={"15","27","12","07","04","13","19","39"},
}
local function optionsFor(name,map)
 local parent=({frequencyCandle="tornCandle",frequencySeed="tornSeed"})[name]
 local family=families[parent or name]or families.mixed
 local index=(name=="hotSecond"or name=="tornHot")and 2 or 1
 local cfg={map=map,boost={family[1],family[2]},redraw=3,targets=family,
    other={"30","20","23","18","31","11","16","08","29","06","24"},
    quests=true,claim=true,contract=true,waves=90,draws=6,save=true,consumeAt=index,double=index,
    target="W",trim=4,split=31,items={"02","25","16","11","44","28","06","01","52","51","03","50","49","09","04","10","17","07"},keep=0,
    imprints={"majesty","poison","ruin","shadow_clone","revival","lifesteal","relentless","volley","block","brace","pierce"}}
 if name=="control"then
    cfg.from=39;cfg.control=true;cfg.quests=false;cfg.claim=false;cfg.redraw=0;cfg.waves=4
    cfg.draws=3;cfg.firstHand={"15","04","07"}
 elseif name=="empty"then
    cfg.waves=7;cfg.draws=0;cfg.quests=false;cfg.claim=false;cfg.contract=false;cfg.items=nil;cfg.empty=true
 elseif parent then
    cfg.train="frequency"
 elseif name=="growW"or name=="rotateW"or name=="growA"or name=="rotateA"or name=="frequencyW"or name=="frequencyA"then
    cfg.target=name:sub(-1);cfg.train=name:sub(1,-2)
 elseif name=="archer"then
    cfg.target="A"
 elseif name=="duelist"then
    cfg.target="D"
 elseif name=="mage"then
    cfg.target="M"
 elseif name=="noStones"then
    cfg.claim=false
 elseif name=="noShop"then
    cfg.items=nil
 elseif name=="spread"then
    cfg.trim=8;cfg.split=nil
 elseif name=="focus"then
    cfg.trim=4;cfg.split=nil
 elseif name=="noHold"then
    cfg.save=false
 elseif name=="deferLever"then
    cfg.deferLever=true
 elseif name=="noBet"then
    cfg.double=nil
 elseif name=="noMerc"then
    cfg.contract=false
 end
 return cfg
end
Journey.optionsFor=optionsFor
local function sample(name,seed)
 local machine=(name=="hotSecond"or name=="tornHot")and "blast"or "nudge"
 local opts=optionsFor(name,44)
 local data={name=name,machine=machine,mode="full",opts=opts,rows={}}
 local function wrap(build)
   return seeded(seed,Journey.series,data,build,opts)
 end
 Journey.profile(machine,"full",wrap)
 status("series "..name.." "..seed.." "..#data.rows)
 return data
end
suites.road=function(save)
 for _,name in ipairs({"control","empty","reference","tornHot","torchReverse","tornCandle","hotSecond","mixed","deferLever","value","spread","focus","noHold","noMerc","noBet","noStones","noShop","archer","duelist","mage","growW","growA","rotateW","rotateA","frequencyW","frequencyA","frequencyCandle","frequencySeed","freshClover","goldOnly","tornSeed","tornGold","tornWild","tornClover"})do
    for _,seed in ipairs((name=="control"or name=="empty")and{611}or{137,259,431,563,719,821,947,1103,1193,1327,1459,1597,1699,1811,1933,2081})do
       local key=name.."/"..seed
       local ok,row=pcall(sample,name,seed)
       if not ok then
          -- Retain other sequences for diagnosis. The analyzer rejects any
          -- panel containing a failed case, leaving it outside accepted data.
          status("series error "..key.." "..tostring(row):sub(1,240))
          row={error=tostring(row)}
       end
       save(key,row)
    end
 end
end
end
