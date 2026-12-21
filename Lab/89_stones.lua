-- Detached Stage 1 card market, stock and quest redemption tests.
local stoneFixture={}
do
-- Use fresh stand, purchase and upgrade objects. The profile has no reference
-- to the original carry, purchase or credit state.
local function privateStones(profile,env,enabled)
 local nodes,up,_,_,_,set=unpack(profile)
 set(enabled)
 local original=module("ui.upgrade")
 local state={_standRoll=0,_standSold=false,_standCarry={}}
 for k in ("getStandCarry setStandCarry getStandRoll bumpStandRoll isStandSold setStandSold"):gmatch("%S+")do
   up[k]=privateHandler(assert(original[k]),env,function(v)assert(v==original);return state end)
 end
 local st={defs=copy(T.defs)}
 local function bind(v,has)
    if v==T then return st end
    if has then return privateHandler(v,env,bind)end
    if type(v)=="table"then return copy(v)end
    return v
 end
 for key,v in pairs(T)do
   if type(v)=="function"then
     st[key]=privateHandler(v,env,bind)
   elseif type(key)=="string"and key:match("^[A-Z]")then st[key]=copy(v)end
 end
 env._G=env;env.GameEditionMode="full"
 env.unpack=unpack;env.next=next;env.select=select
 env.playStoneSlotModSound=nothing;env.stopStoneSlotModSound=nothing
 env.setmetatable=setmetatable;env.rawset=rawset;env.error=error
 env.package={loaded={["src.ui.upgrade"]=up,["src.game.stone"]=st}}
 local wallet={balance=1000,charges={}}
 env.package.loaded["src.ui.mainmenu"]={spendOriginite=function(n)
    assert(type(n)=="number"and n>=0)
    wallet.charges[#wallet.charges+1]=n
    if n>wallet.balance then return false end
    wallet.balance=wallet.balance-n
    return true
 end}
 local req=env.require
 local stub={onStone=nothing,note=nothing,clearCapacityJitter=nothing,onSlotWin=nothing,onClutchWin=nothing}
 local allowed={["src.ui.upgrade"]=up,["src.game.stone"]=st,["src.game.quest"]=Q,
    ["src.game.cores"]=setmetatable({takePickups=function()return {}end},{__index=K}),["src.game.endless"]=E,["src.game.achievements"]=stub,
    ["src.game.run_report"]=stub,["src.ui.effects"]={stone_slot_aura=stub},["src.data.constants"]=C,
    ["src.data.randomoption"]=R}
 env.require=function(k)
    if allowed[k]then return allowed[k]end
    if req then return req(k) end
    error("Unknown stone dependency "..k)
 end
 return st,up,nodes,wallet
end

local function initStone(st,env,first)
 local ui,b=env.ui,env.battlefield
 return st.initializeRun(ui,b,{initial=first,endless=true,machine="nudge"})
end
local function idOrder(t)
 local result={}
 for i,d in ipairs(t)do result[i]=d and d.id or false end
 return result
end
-- Bind the game's contextual coin, machine and Endless queries to the
-- test battlefield. Nested assignment calls pass only {initial=false}.
local function inPanel(env,task)
 local function link(v,has)assert(v==M,"New quest context dependency");return M end
 env.__slotQuestContext=privateHandler(_G.__slotQuestContext,env,link)
 local ctx=privateHandler(Q.context,env,link)
 return substituted(function(set)set(Q,"context",ctx)end,task)
end

stoneFixture.setup=privateStones
stoneFixture.context=inPanel

suites.quest_pairs=function()
 local out={}
 for id,q in pairs(Q.byId)do
    local block={}
    for other,d in pairs(Q.byId)do
       if not Q.compatible(q,d)then block[#block+1]=other end
    end
    table.sort(block)
    out[id]={restricted=not not Q.restricted(q),conflicts=block}
 end
 return out
end

-- In a fresh hand, inputs to the supplied random function follow a
-- binary choice, an expanding reservoir, then the three stone pools.
local function cardDraw(st,b,ui,w,grade,chosen,offset)
 Q.bind(nil,nil);Q.importState({})
 ui._stoneQuests={};ui._stoneQuestSeen={};ui._ownedStones={0,0,0};ui._stoneInitialized=true
 Q.bind(ui,b)
 local r={pools={},quests={},stones={}}
 local n=0
 local function draw(limit,extra)
    assert(type(limit)=="number"and not extra and limit>=1)
    if not r.bound then
       r.bound=limit
       return grade=="S"and 1 or 2
    end
    if limit==n+1 and #r.pools==0 then
       n=n+1
       if n==chosen or not chosen then return 1 end
       return n
    end
    r.pools[#r.pools+1]=limit
    return math.min(offset or 1,limit)
 end
 r.dealt=st.assignCards(ui,b,{1,2,3},{initial=w==1},draw)
 r.combinations=n
 for i=1,3 do
    local d=st.cardStone(ui,i)
    r.stones[i]=d and d.id or false
    r.quests[i]=d and ui._stoneQuests[d.key] or false
 end
 return r
end
suites.quest_hands=function()
 local profile={detachedProfile()}
 local out={}
 for _,machine in ipairs({"nudge","blast"})do
    out[machine]=withSession(machine,function(reset,env)
       local s,b,ui=reset({},1000,1)
       b.sandboxMode=false
       local st,up=privateStones(profile,env,true)
       return inPanel(env,function()
          local rows={}
          for w=1,1000 do
             if w%200==0 then status("Quest deals "..machine.." "..w)end
             b.wave.id=w-1;b.endless.wave=w
             local pair={}
             rows[w]=pair
             for _,grade in ipairs({"S","A"})do
                local row=cardDraw(st,b,ui,w,grade,1)
                pair[grade]=row
                if w==1 or w==41 or w==121 or w==1000 then
                   row.checks={}
                   for _,n in ipairs({2,math.floor(row.combinations/2),row.combinations})do
                      local v=cardDraw(st,b,ui,w,grade,n,9)
                      v.index=n;row.checks[#row.checks+1]=v
                   end
                end
             end
          end
          return rows
       end)
    end)
 end
 return out
end

-- Hold selected quests fixed and vary seen history. Record every random
-- bound in ascending runs, e.g. [1,4] represents 1, 2, 3, 4.
suites.quest_history=function()
 local profile={detachedProfile()}
 return withSession("nudge",function(reset,env)
    local s,b,ui=reset({},1000,41)
    b.sandboxMode=false
    local st=privateStones(profile,env,true)
    return inPanel(env,function()
       local out={}
       for _,wave in ipairs({1,10,41,121,1000})do
       b.wave.id=wave-1;b.endless.wave=wave
       for _,tag in ipairs({"none","seen","all","frozen","notA","notS","mixed","tiny","clash","even","part","conflict"})do
       for _,slots in ipairs({{1},{2},{3},{1,2},{1,3},{2,3},{1,2,3}})do
       for _,start in ipairs({1,2})do
          Q.bind(nil,nil);Q.importState({})
          ui._stoneQuests={};ui._stoneQuestSeen={};ui._ownedStones={0,0,0};ui._stoneInitialized=true
          Q.bind(ui,b)
          local ctx=Q.context(ui,b,{initial=false})
          local a=ui._stoneQuestSeen
          for id in pairs(Q.byId)do
             local tier,num=id:sub(1,1),id:sub(2)
             if tag=="all"or tag=="mixed"and tier=="C"
                or tag=="notA"and tier=="A"or tag=="notS"and tier=="S"
                or tag=="even"and tonumber(num)%2==0
                or tag=="tiny"and not num:match("[24]$")
                or tag=="clash"and num~="01"
                or tag=="part"and (tier=="C"or num=="05")
                or tag=="conflict"and (tier=="B"and id~="B01"or num=="05")then a[id]=true end
          end
          if tag=="seen"then a.C02=true;a.B03=true;a.S05=true;a.A03=true end
          local old={OriginStone="C01",MileStone="B02",BlessingStone="A03"}
          if tag=="frozen"then old={OriginStone="C07",MileStone="B01",BlessingStone="A03"}end
          for k,id in pairs(old)do
             local keep=true
             for _,slot in ipairs(slots)do if ({"OriginStone","MileStone","BlessingStone"})[slot]==k then keep=false end end
             if keep then ui._stoneQuests[k]=id;a[id]=true;Q.assign(Q.get(id),ctx)end
          end
          local x={seen=sortedKeys(a),log={},before=copy(ui._stoneQuests),wave=wave,mode=tag,slots=slots,order=start}
          out[wave.."/"..tag.."/"..table.concat(slots).."/"..start]=x
          local function draw(limit)
             local old=x.log[#x.log]
             local n=start==1 and limit or 1
             if not old and slots[#slots]==3 then n=math.min(start,limit)end
             if old and old[2]+1==limit and old[1]==1 then old[2]=limit else table.insert(x.log,{limit,limit})end
             return n
          end
          x.n=st.assignCards(ui,b,slots,{initial=false},draw)
          x.result=copy(ui._stoneQuests);x.after=sortedKeys(ui._stoneQuestSeen)
       end end end
       end
       return out
    end)
 end)
end

local function drawCards(st,ui)
   -- Logical regions consumed by rerollAt, no rendering or event dispatch.
   ui._stoneMode=true
   ui._stoneQuestCardHitAreas={}
   for i=1,3 do
      ui._stoneQuestCardHitAreas[i]={x=(i-1)*20,y=0,w=20,h=20,stoneDef=st.cardStone(ui,i),canClaim=false}
   end
end
local function cardsNow(st,ui)
 local t={cards={},seen=sortedKeys(ui._stoneQuestSeen or{}),recover=ui._stoneReopenWave,spent=not not ui._stoneRerollUsed,ready=st.readyCount(ui)}
 for i=1,3 do
    local d=st.cardStone(ui,i)
    local q=d and ui._stoneQuests[d.key]
    local x={id=d and d.id or false,can=not not st.canReroll(ui,i),bought=not not st.isBoughtCard(ui,i),
       owned=ui._ownedStones[i]}
    if q then x.quest=take(Q.get(q),"id assignedWave completedWave completed failed")end
    t.cards[i]=x
 end
 return t
end
local function newPanel(reset,env,profile,w)
 local s,b,ui=reset({},550,w)
 b.sandboxMode=false;env.freeSpinCredits=0
 local st,up,nodes=privateStones(profile,env,true)
 return s,b,ui,st,nodes
end
local function panelCase(reset,env,profile,w,i,mode)
 local s,b,ui,st,nodes=newPanel(reset,env,profile,w)
 return inPanel(env,function()
    if mode=="locked"then nodes.questreroll.maxed=false end
    if mode=="stand"then st.setPurchase(({"OriginStone","MileStone","BlessingStone"})[i],b,ui)end
    local ctx=Q.context(ui,b,{initial=w==1})
    local r={context=take(ctx,"endless wave machine coins"),wave=w,slot=i,cycle=Q.cycleEnd(ctx),mode=mode,
       dealt=initStone(st,env,w==1)}
    local d=st.cardStone(ui,i)
    local q=Q.get(ui._stoneQuests[d.key])
    if mode=="complete"or mode=="spent"then q:setProgress(q.target)end
    if mode=="failed"then q.failed=true end
    if mode=="spent"then r.use=st.useCard(i,d)end
    r.blind=not not st.canReroll(ui,i)
    drawCards(st,ui)
    if mode=="closed"then ui._stoneMode=false end
    if mode=="claim"then ui._stoneQuestCardHitAreas[i].canClaim=true end
    r.before=cardsNow(st,ui)
    r.outside=st.rerollAt(ui,b,75,5)
    r.hit=st.rerollAt(ui,b,i*20-10,5)
    drawCards(st,ui)
    r.after=cardsNow(st,ui)
    if r.hit then
       r.same=st.rerollAt(ui,b,i*20-10,5)
       r.other=st.rerollAt(ui,b,(i%3)*20+10,5)
    end
    b.wave.id=w;b.endless.wave=w+1
    local function reopen(win)return st.reopenAfterBoss(ui,b,{victory=win,waveId=w},{})end
    r.lost=reopen(false)
    r.reopen=reopen(true)
    r.twice=reopen(true)
    drawCards(st,ui)
    r.next=cardsNow(st,ui)
    if mode=="complete"or mode=="stand"then
       r.late=st.useCard(i,d)
       drawCards(st,ui)
       r.afterUse=cardsNow(st,ui)
    end
    return r
 end)
end
suites.card_cycle=function()
 local profile={detachedProfile()}
 return withSession("nudge",function(reset,env)
    local rows={}
    for _,w in ipairs({1,9,10,11,20,30,31,40,41,60,120,121,150,151,1000})do
       for i=1,3 do
          for _,mode in ipairs({"active","locked","claim","closed","complete","failed","spent","stand"})do
             if w==40 or w==41 or mode=="active"or mode=="complete"or mode=="spent"or mode=="failed"then
                local key=w.."/"..i.."/"..mode
                rows[key]=seeded(2166+w,panelCase,reset,env,profile,w,i,mode)
             end
          end
       end
    end
    return rows
 end)
end

suites.stand_catalog=function()
 local profile={detachedProfile()}
 return withSession("nudge",function(reset,env)
    local out={}
    local menu=module("ui.flow").machine_select
    for _,p in ipairs({"off","one","two","full"})do
       local s,b,ui=reset({},450,1)
       b.sandboxMode=false
       local st,up,nodes=privateStones(profile,env,p=="full")
       nodes.fatestone.maxed=p~="off"
       nodes.stoneshop.maxed=p~="off"
       nodes.stoneshop2.maxed=p=="two"or p=="full"
       local function simple()error("Unbound stand helper")end
       local roll=privateHandler(menu.rollOffer,env,simple)
       local show=privateHandler(menu.showsStones,env,simple)
       local row={slots=up.getStoneStandSlots(),show=show(),offers={},eligible={}}
       out[p]=row
       for _,d in ipairs(st.getAll())do
          row.eligible[d.id]={unlocked=not not st.isUnlocked(d),display=not not st.sellsOnStand(d),
              price=st.standPrice(d,b,ui),grade=d.grade}
       end
       for i=1,256 do
          local n=up.getStandRoll()
          local full=idOrder(st.standOffer(8,n))
          row.offers[i]={roll=n,offer=idOrder(roll()),all=full}
          up.bumpStandRoll()
       end
    end
    return out
 end)
end
suites.stand_receipts=function()
 local profile={detachedProfile()}
 return withSession("nudge",function(reset,env)
    local out={}
    for _,d in ipairs(T.getAll())do
       local cases={};out[d.id]=cases
       for _,mode in ipairs({"poor","exact","carry","reserve","replay","unused"})do
          local s,b,ui=reset({},550,1)
          b.sandboxMode=false;env.freeSpinCredits=0
          local st,up,_,wallet=privateStones(profile,env,true)
          local price=st.standPrice(d,b,ui)
          local r={wallet=wallet,price=price}
          cases[mode]=r
          if mode=="poor"then wallet.balance=math.max(0,price-1)
          elseif mode=="exact"then wallet.balance=price end
          r.before=wallet.balance
          if mode=="carry"then up.setStandCarry({d.key})
          else st.setPurchase(d.key,b,ui)end
          r.reserved=copy(st.purchase())
          r.start=st.standState()
          r.dealt=initStone(st,env,true)
          r.ready=st.readyCount(ui)
          r.bought=copy(ui._boughtStone)
          r.after=st.standState()
          r.pending=not not st.purchase()
          r.again=initStone(st,env,true)
          if mode=="replay"or mode=="unused"then
             r.kept=st.carryUnused(ui)
             r.remaining=up.getStandCarry()
             r.stand=st.standState()
             if mode=="replay"then
                local nb,nu=field(1);nb.sandboxMode=false
                env.battlefield=nb;env.ui=nu
                r.second=initStone(st,env,true)
                r.restored=copy(nu._boughtStone)
                r.final=st.standState()
             end
          end
          r.gold=env.coins
       end
    end
    return out
 end)
end
local function fixtureStone(st,env,d,mode)
 local ui,b=env.ui,env.battlefield
 local idx=({C=1,B=2,A=3,S=3})[d.grade]
 local def=({C="C19",B="B02",A="A02",S="S01"})[d.grade]
 local q=assert(Q.get(def))
 ui._stoneInitialized=true;ui._stoneQuestSeen={[def]=true};ui._ownedStones={0,0,0}
 ui._stoneQuests={[d.key]=def}
 Q.bind(ui,b)
 local ctx=Q.context(ui,b,{initial=false,endless=true,machine="nudge",coins=env.coins})
 Q.assign(q,ctx)
 if mode=="complete"or mode=="owned"then q:setProgress(q.target)end
 if mode=="owned"then ui._ownedStones[idx]=1 end
 if mode=="failed"then q.failed=true end
 return idx,q
end
local function costState(env)
 local r=take(env,"coins jungsu spinsInWave freeSpinCredits paidSpinsInWave spinsLeft spinCost spinCount")
 local a=env.ui._stoneActivated
 r.phase=a and a.phase
 return r
end
local function stageStone(s,b,ui,env,profile,cfg,start,price)
 b.sandboxMode=false
 local st=privateStones(profile,env,true)
 local d=st.get(cfg.key)
 env.freeSpinCredits=cfg.credits or 0
 local r={cfg=cfg,initial=costState(env),id=d.id}
 if cfg.prior then
   plannedBoard(start,s,"WWAAMWHDW")
   if s.result.winSeq then s.result.winSeq.active=false end
 end
 if cfg.empty then env.spinsLeft=0 end
 local index,q
 if cfg.source=="stand"then
    st.setPurchase(d.key,b,ui)
    r.dealt=initStone(st,env,false)
    index=assert(ui._boughtStone).index
 else
    index,q=fixtureStone(st,env,d,cfg.source)
 end
 r.before=costState(env)
 r.prePrice=price();r.ready=st.readyCount(ui)
 if cfg.source=="fate"then
     b.endless.doorDepth=1
     local offer=E.doorOffer(b,ui)
     for i,a in ipairs(offer.doors)do if a.reward=="fate"then
        local selected=assert(E.chooseDoor(b,i))
        local reward=privateHandler(_G.__slotEndlessDoorReward,env,function(v)assert(v==Q);return Q end)
        r.fate=copy(selected);r.granted=reward(selected);r.afterReward=st.readyCount(ui)
     end end
 end
 r.allow=st.canActivate(ui,b,s) and true or false
 r.index=index;r.quest=q and take(q,"id completed current target failed assignedWave completedWave")
 r.used=st.useCard(index,d)
 r.active=costState(env)
 r.count=st.readyCount(ui)
 r.reopen=copy(ui._stoneReopenWave)
 r.owned=copy(ui._ownedStones)
 r.repeatUse=st.useCard(index,d)
 if not r.used then return r end
 local drain,tick=payoutDriver(env,s,b,ui,st)
 for i=1,150 do
    tick(1/60)
    if ui._stoneActivated.phase=="active"then
       r.wait=costState(env);r.started=start(false);r.tick=i;break
    end
 end
 r.charged=costState(env)
 assert(r.started,"Stone start declined")
 for j=1,35 do s:update(.1)end
 local result=assert(s.result)
 r.post=costState(env)
 r.postPrice=price();r.grid=gridString(s.grid)
 r.byLine=copy(result.stoneUnitsByLine)
 r.spin=take(result,"checked won isStoneSpin winningLines stoneSpinWave")
 r.pack=copy(result.stonePack)
 r.seq=not not(result.winSeq and result.winSeq.active)
 return r,s,b,ui,st,drain
end

local function updateRoster(env,b,ui,row)
  b.area=area()
  row.promoted=0;row.choices={}
  local act=promotionEngine(env,b,ui,row)
  for i=1,90 do
     b:update(1/60)
     local m=b.classSelect
     if m and m.ru and m.targetRank then
       local u=m.ru
       local pos=1;local rec={before=take(u,"absorbLV rank pendingRank _stoneRankTarget"),rank=m.targetRank,options={}}
       table.insert(row.choices,rec)
       for j,v in ipairs(m.options)do
          local opt=take(v,"id name grade locked")
          opt.trait=v.randomOption and v.randomOption.id or nil
          rec.options[j]=opt
          if v.locked~=true and (m.options[pos].locked or not m.options[pos].id)then pos=j end
       end
       local pick=copy(m.options[pos]);pick.choiceIndex=pos
       act(b,pick)
       rec.selected=pos;rec.applied=m.applied
       rec.after=take(u,"absorbLV rank pendingRank _stoneRankTarget subclassKey")
       b.classSelect=nil
     end
  end
end
local function stoneReceipt(reset,env,profile,cfg,start,price)
 local slot,field,layout=reset(cfg.ids or{},cfg.gold or 550,41)
 return inPanel(env,function()
 local r,s,b,ui,st,drain=stageStone(slot,field,layout,env,profile,cfg,start,price)
 if not s then return r end
 r.payment=drain()
 r.received=costState(env)
 r.overlay=st.isActive(ui)
 if r.pack.pick then
    local m=assert(b.classSelect)
    assert(m.stonePick)
    local ix=cfg.pick or 1
    r.options={}
    for i,v in ipairs(m.options)do
       local d=v.mercCandidate
       local opt=take(d,"sym grade rank gradeChance")
       opt.trait=d.randomOption and d.randomOption.id or nil
       r.options[i]=opt
    end
    r.picked=ix
    r.applied=m.onMercContractSelect(m.options[ix].mercCandidate)
    b.classSelect=nil
 end
 updateRoster(env,b,ui,r)
 r.actors={}
 for i,u in ipairs(b.rosterUnits)do
    local a=take(u,"sym rank grade subclassKey absorbLV needsClassSelect pendingRank _stoneRankTarget")
    a.traits={}
    for j,v in ipairs(u.randomOptions or{})do a.traits[j]=v.id end
    a.meta=take(b.rosterSpawnMeta[i],"grade rankOverride stoneRankTarget")
    r.actors[i]=a
 end
 r.settled=costState(env)
 r.again=st.useCard(r.index,st.get(cfg.key))
 r.follow=start(false)
 r.after=costState(env)
 if r.follow then
    for i=1,35 do s:update(.1)end
    r.endState=costState(env)
    r.nextStone=not not st.isSpin(s.result)
 end
 return r
 end)
end
suites.stone_receipts=function()
 local profile={detachedProfile()}
 return withSession("nudge",function(reset,env,start,price)
    local rows={}
    local function run(d,name,spec)
       local cfg=spec or {}
       cfg.key=d.key;cfg.source=cfg.source or "complete"
       local tag=d.id.."/"..name
       rows[tag]=seeded(1057,stoneReceipt,reset,env,profile,cfg,start,price)
    end
    return substituted(function(set)
       local upgrade=module("ui.upgrade")
       for _,k in ipairs({"getPromotionTraitChoiceUnlocked","isUnlockNodeOwned","isPrismOpen"})do
          set(upgrade,k,profile[2][k])
       end
    end,function()
       for _,d in ipairs(T.getAll())do
          run(d,"first")
          run(d,"spent",{empty=true,gold=0})
          run(d,"paid",{prior=true})
          run(d,"credit",{credits=2})
          run(d,"failed",{source="failed"})
          run(d,"owned",{source="owned"})
          run(d,"pending",{source="pending"})
          if d.grade~="C"then run(d,"fate",{source="fate"})end
          if d.grade~="S"and T.sellsOnStand(d)then run(d,"stand",{source="stand"})end
       end
       local d=T.get("EclipseStone")
       run(d,"reference",{ids={"04","07","12","13","15","19","22","39"}})
       run(d,"empty",{empty=true})
       run(d,"broke",{gold=0})
       for i=2,3 do run(T.get("OmenStone"),"pick"..i,{pick=i})end
       return rows
    end)
 end)
end
end
