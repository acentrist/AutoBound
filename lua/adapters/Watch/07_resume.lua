-- Only the Stage 1 save button can load a game. Compare the visible choice
-- with the restored field before issuing the first preparation command.
do
local selected
local function roster(units)
   local rows={}
   for i,u in ipairs(units)do
      rows[i]={symbol=u.sym,grade=u.grade,rank=u.rank,level=u.absorbLV,
               follower=u.isShadowMinion and u.kind,locked=u.absorbLocked==true}
   end
   return W.json(rows)
end
function W.validateResume(menu,save)
   assert(menu.isEndlessWindow(),"Expected the Endless save menu")
   assert(type(save)=="table","No Stage 1 Endless save found")
   local state=save.state
   assert(save.version==1 and save.stage==1 and save.difficulty==3 and state and state.machine=="nudge"
          and type(save.wave)=="number"and save.wave>=1 and save.wave%1==0,
          "A Stage 1 Endless save with Nudge is required")
   assert(W.waves==0 or save.wave<=W.waves,
          ("The save at W%d is past the requested final wave W%d"):format(save.wave,W.waves))
   local field,money=state.battlefield,state.economy
   assert(state.endless and state.endless.seed and field and field.baseHP>0 and field.rosterUnits
          and money and money.coins and money.jungsu,"Incomplete Stage 1 Endless save")
   local choice={wave=save.wave,seed=state.endless.seed,hp=field.baseHP,gold=money.coins,
                 essence=money.jungsu,units=roster(field.rosterUnits)}
   if selected then
      assert(W.json(choice)==W.json(selected),"Stage 1 save changed before selection")
   else
      -- After detecting a save, never fall back to a fresh start if it
      -- disappears or changes while the difficulty panel is open.
      selected=choice
      W.resume=true
      W.status(("Opening Stage 1 Endless save at W%d"):format(save.wave),true)
   end
end
function W.startContinuation()
   local b,s=assert(battlefield),assert(selected)
   assert(W.resumed and not W.started and b.stage==1 and b.endless and (b.endless.stage or 1)==1
          and not b.sandboxMode and not ui._blastEnabled and b.mode=="spin"and not b.gameOver
          and b.wave.id==s.wave-1 and b.endless.seed==s.seed and b.baseHP==s.hp
          and coins==s.gold and jungsu==s.essence and roster(b.rosterUnits)==s.units,
          "The restored field does not match the selected save")
   W.b=b;W.hp=b.baseHP;W.limit=W.profile.paidSlots;W.lastDiscount=W.profile.lastDiscount
   W.closed=b.wave.id;W.wave=s.wave
   W.field()
   -- A native save can include an unsettled roster after a paid spin.
   -- Rebuild the plan without repeating the opening purchases or first bet.
   if (spinsInWave or 0)>0 then
      W.turn={phase="shop",shopped=not ui._shopMode,spins=spinsInWave,stones={},armed={},placed={}}
   end
   selected=nil
   W.started=true;W.waitSince=W.time()
   local count=#b.rosterUnits
   W.status(("Resumed Stage 1 Endless | %d unit%s"):format(count,count==1 and ""or "s"),true)
end
end
