-- Compare the machine's eligibility helper with the action method.
-- Special modes are called explicitly to isolate their effects. Requesting
-- a mode here does not test whether its button is enabled by the live UI.
local function inMachine(id,task)
  local before=M.get()
  M.set(id)
  local ok,result=pcall(withCores,task)
  M.set(before)
  if not ok then error(result) end
  return result
end
suites.blast_actions=function()
  return inMachine("blast",function(set)
    local rows={}
    for i=0,9 do
      local code=("W"):rep(i)..("JASADMSHA"):sub(1,9-i)
      local group={};rows[code]=group
      for _,mode in ipairs({"regular","rise","extra","row","burstberry","keg"})do
        local _,ui=set({"41","42","43","44","45","46","47","48"})
        local s=labSlot()
        local c=spinFixture(s,ui,41,1)
        s._coreSpinMods=K.prepareSpin(c)
        s:startSpin()
        for z=1,30 do s:update(.1)end
        s.grid=unpackGrid(code)
        s:evaluateWin()
        s:recordPaidWinningLines(s.result.winningLines)
        c.grid=s.grid
        local t={waveId=41}
        if mode=="extra"then t.extraCell={row=3,col=2}
        elseif mode=="row"then t.row=2
        elseif mode~="regular"then t[mode]=true end
        local row={count=i,can=M.blastable(s.grid,"W"),jackpot=S.isJackpotGrid(s.grid),
                   berry=K.burstberry.canUse(s.grid,"W",41),candidates=K.burstberry.candidates(s.grid,41)}
        row.powder,row.cell=K.powder_keg.target(s.grid,41)
        group[mode]=row
        s.onBlastComplete=function(r,success,h)
          local event=h.blastEvent
          row.event=take(event,"kind removed primaryRemoved selectedCount selectedSymbol symbol rise waveId burstberry keg row resolved")
          row.cart=K.blast_cart.apply(event,c)
          row.repeatCart=K.blast_cart.apply(event,c)
          row.after=gridString(s.grid)
          row.newLines=copy(event.newRewardWinningLines)
        end
        row.started,row.reason=s:startBlast("W",t)
        for z=1,40 do s:update(.1)end
        K.finishSpinModifiers()
        c.grid=s.grid
        row.next=K.prepareSpin(c).sporeSymbol
        K.finishSpinModifiers()
      end
    end
    return rows
  end)
end
