-- Intake from rank 1 through the private class application and each awakening.
-- One fresh donor at a time, no extra class traits, no assumed prior level.
-- The donor types, trait variants and choice indices are explicit inputs.
local function promotionEngine(env,b,ui,row)
  env.battlefield=b;env.ui=ui
  local f=dependencyOf(b.handleClick,"classSelect ru pendingChoice choiceAllowed")
  local orig=env.require
  env.require=function(k)
      if k=="src.game.achievements"then return {onPromote=function()row.promoted=row.promoted+1 end}end
      if k=="src.game.combat"then return Z end
      if k=="src.game.awakening"then return A end
      if k=="src.game.unit_abilities"then return U end
      if k=="src.data.faction"then return F end
      if k=="src.game.projectiles"then return module("game.projectiles")end
      return orig(k)
  end
  local function bind(val,has)
     if has then return privateHandler(val,env,bind)end
     if type(val)=="table"then
        assert(val==R or val==C or val==P or val==H or val==D,"Unknown class dependency")
     end
     return val
  end
  env.__slotApplyUnitFaction=privateHandler(_G.__slotApplyUnitFaction,env,bind)
  env.__slotIsUniqueAllyFamily=privateHandler(_G.__slotIsUniqueAllyFamily,env,bind)
  env.__slotGetSkillCooldownMul=privateHandler(_G.__slotGetSkillCooldownMul,env,bind)
  env.__slotApplySkillCooldownOption=privateHandler(_G.__slotApplySkillCooldownOption,env,bind)
  env.notifySymbolsChange=nothing
  env.__slotStoneRaiseRank=privateHandler(_G.__slotStoneRaiseRank,env,bind)
  env.__slotSetAwakeningLevel=privateHandler(_G.__slotSetAwakeningLevel,env,bind)
  return privateHandler(f,env,bind)
end
do
local function snapshot(a)
 local s=take(a,"absorbLV rank subclassKey sym grade pendingRank needsClassSelect maxImprintSlots")
 s.awake=A.stage(a);s.eligible=A.eligible(a)==true;s.owner=A.identity(a)
 s.stats=copy(a.stats)
 s.imprints={}
 for i,j in ipairs(a.imprints or {})do s.imprints[i]={id=j.id,level=j.level}end
 return s
end
local function tryPath(reset,env,sym,branch,pass)
 reset({},0,1)
 local b,ui=lineup({{sym,"prism"}})
 local a=assert(b.rosterUnits[1])
 local row={promoted=0,branch=branch,initial=snapshot(a),steps={},picks={},mode=pass}
 local act=promotionEngine(env,b,ui,row)
 for i=1,100 do
    local donor=i<=25 and ({"A","W","S","M","D"})[math.ceil(i/5)] or "A"
    local grade="normal"
    local lunch=pass:match("^lunch(%d)$")
    if i>25 and pass~="default" and pass~="convert" and not lunch then
      grade=pass;donor=grade=="special"and "Joker"or "H"
    end
    local add=lineup({{"W","prism"},{donor,grade}})
    local v=add.rosterUnits[2]
    if lunch then
       local pick=R.rollForId("12",function()return (lunch=="1"and .1 or lunch=="3"and .7 or .99)end)
       assert(pick.variant.value=="+"..lunch,"bad variant")
       v.randomOption=pick;v.randomOptions={pick}
    end
    b.rosterUnits[2]=v;b.rosterSymbols[2]=donor;b.rosterSpawnMeta[2]=add.rosterSpawnMeta[2]
    a.x=135;a.y=225
    local request=i>25 and pass~="default" and "convert"or nil
    local r=resolveVictim(b,a,v,request)
    local before=snapshot(a)
    local step={i=i,recipient=before.rank,donor=donor,grade=grade,bonus=r.convertBonus,lunch=r.bonusFromRandomOptions,action=r.action.kind,level=a.absorbLV,request=request,
                pending=a.pendingRank,eligible=before.eligible,stats=copy(a.stats),preview=r.totalAbsorbLvGain}
    row.steps[#row.steps+1]=step
    if a.needsClassSelect then
       local target=a.classSelectTargetRank
       local opts=G.getPromotionOptions(a,target)
       local index=target==2 and branch or 1
       local chosen=assert(opts[index],"Missing promotion")
       b.classSelect={ru=a,targetRank=target,index=1,options=opts,prevRank=a.rank,baseStats=copy(a.classSelectBaseStats)}
       local ids={};for pos,opt in ipairs(opts)do ids[pos]=opt.id end
       local pick=copy(chosen);pick.choiceIndex=index
       act(b,pick)
       row.picks[#row.picks+1]={at=i,before=before,after=snapshot(a),offer=ids,choice=chosen.id,applied=b.classSelect.applied}
       b.classSelect=nil
    end
    if i==25 then row.five=snapshot(a)end
    if A.eligible(a)then
       local before=snapshot(a)
       local hand=assert(A.offer(a,firstDraw))
       local choice=hand[1]
       assert(A.choose(a,choice))
       row.picks[#row.picks+1]={at=i,before=before,after=snapshot(a),offer=copy(hand),choice=choice,levels=copy(a.awakening.levels)}
    end
    if A.stage(a)==3 and i>=25 then break end
 end
 row.last=snapshot(a)
 row.enter=b:beginBattle(area(),{})
 if row.enter then
    local actor=b.allies[1]
    row.actor=take(actor,"absorbLV rank sym grade subclassKey hp maxhp dmg atkPeriod speed")
    row.actor.owner=A.identity(actor);row.actor.awake=A.stage(actor)
    row.actor.levels=copy((actor.awakening or {}).levels)
    row.actor.slots=#(actor.imprints or {})
    row.actor.imprints={}
    for i,x in ipairs(actor.imprints or {})do row.actor.imprints[i]={id=x.id,level=x.level}end
 end
 return row
end
suites.prism_routes=function()
  return withSession("nudge",function(reset,env)
     local rows={}
     for _,sym in ipairs({"W","D","A","H","M","S"})do
       status("Prism progression "..sym)
       for i=1,2 do
         for _,mode in ipairs({"default","convert","normal","advanced","rare","legendary","prism","special","lunch1","lunch3","lunch5"})do
           rows[sym..i.."/"..mode]=tryPath(reset,env,sym,i,mode)
         end
       end
     end
     return rows
  end)
end
end
