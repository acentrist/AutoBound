local function scenario(spec,mode)
  local sym,grade,rank,idx=unpack(spec)
  local m=G.getPromotionOptions(spawnForm(sym,grade,1),2)[idx]
  local choice=rank==2 and m or G.getPromotionOptions(spawnForm(sym,grade,2,m),3)[1]
  local b=field(1)
  local function spawn(s,g,r,opt)
    local args={grade=g,rankOverride=r,subclass=opt.id,subclassKey=opt.id,subclassName=opt.name}
    b:spawn(s,1,args)
    local meta=b.rosterSpawnMeta[#b.rosterSymbols]
    meta.randomOptions={}
    if s=="Joker" then meta.rankOverride=r end
    meta.randomOption=nil
  end
  spawn(sym,grade,rank,choice)
  if mode=="assist" or mode=="revival" then
    for _,s in ipairs({"A","W"}) do
      spawn(s,"normal",2,G.getPromotionOptions(spawnForm(s,"normal",1),2)[1])
    end
  end
  assert(b:beginBattle(area(),{}))
  local friends={}
  for _,v in ipairs(b.allies) do
    if v.rosterIndex then friends[v.rosterIndex]=v end
  end
  local a=friends[1]
  combatSetup(b,a,mode=="kill" and 6 or 3)
  local actors={[b]="field",[a]="primary"}
  for i=2,#friends do
    local x=friends[i]
    x.x=mode=="revival" and 455 or 407-i*5
    x.y=282
    x.hp=mode=="revival" and (i==2 and 1 or x.maxhp) or math.floor(x.maxhp/2)
    actors[x]="ally"..i
  end
  if mode=="revival" then a.x=335;friends[3].x=360 end
  for i,e in ipairs(b.enemies) do
    actors[e]="enemy"..i
    if mode=="kill" and i<6 then
      e.maxhp=1;e.hp=1;e._baseMaxHP=1
    end
  end
  if mode=="assist" or mode=="cc" then
    for _,v in ipairs(b.enemies) do v._baseDmg=1;v.dmg=1 end
  end
  local tick=0
  local calls,counts,states={}, {}, {}
  local function install(watch)
    local function add(obj,keys)
      for key in keys:gmatch("%S+") do
        local name=obj.."."..key
        watch(U[obj],key,function(...)
          local n=(counts[name] or 0)+1
          counts[name]=n
          if n<=6 then calls[#calls+1]={tick=tick,call=name,args=parameters(actors,...)} end
        end)
      end
    end
    add("ferret_courier","apply")
    add("trickster_charm","apply release")
    add("spell_echo","arm replay record release")
    add("salvation_arrow","revive release refreshSkill")
    add("victory_signal","activate onKill")
    add("ruin_tremor","stomp onKill")
    add("shadow_harvest","onKill")
    add("call_of_the_dead","begin spawn release")
  end
  local peak=0
  local rises,credits={},{}
  local start=take(a,"hp maxhp dmg")
  observed(install,function()
    for j=1,1140 do
      tick=j
      local life,priorCd={},{}
      for i,v in ipairs(friends) do life[i]=v.hp;priorCd[i]=v.skill and v.skill.cdT end
      b:update(1/60)
      peak=math.max(peak,#b.allies)
      for i,v in ipairs(friends) do
        if i>1 and priorCd[i] and v.skill and v.skill.cdT and v.skill.cdT-priorCd[i]>0.25 and #credits<12 then
          credits[#credits+1]={tick=j,index=i,prior=priorCd[i],after=v.skill.cdT,cap=v.skill.cd}
        end
        if life[i]~=v.hp and (v.hp<=0 or v.hp>life[i]) and #rises<12 then
          rises[#rises+1]={tick=tick,index=i,prior=life[i],hp=v.hp,maxhp=v.maxhp}
        end
      end
      if j%60==0 then
        states[#states+1]={tick=j,hp=a.hp,allies=#b.allies,enemies=#b.enemies,kills=a._battleKills,
          skillDamage=a._battleSkillDamageDealt,shield=a._battleTakenShield,healed=a._battleHealed,
          cooldown=a.skill and a.skill.cdT}
      end
      if a.hp<=0 or b.mode~="battle" or #b.enemies==0 then break end
    end
  end)
  return {id=idOf(a.primarySkillDef),mode=mode,rank=rank,calls=calls,counts=counts,states=states,
          rises=rises,credits=credits,start=start,peakAllies=peak,ticks=tick,
          finish=take(a,"hp _battleKills _battleDamageDealt _battleSkillDamageDealt _battleHealed _battleTakenShield")}
end
suites.conditional_samples=function()
  local out={}
  local tasks={
    {"A","prism",1,"revival"},{"H","rare",2,"kill"},{"W","legendary",2,"kill"},
    {"Joker","special",1,"cc"},{"Joker","special",2,"assist"},
    {"M","prism",1,"assist"},{"M","prism",2,"summon"},{"M","normal",2,"assist"}
  }
  for _,v in ipairs(tasks) do
    for rank=2,3 do
      local row=scenario({v[1],v[2],rank,v[3]},v[4])
      out[row.id]=row
    end
  end
  return out
end
