suites.note_alignment=function()
  return withCores(function(set)
    local cases={}
    for _,kind in ipairs({"paid","stone","free","automatic"}) do
      local rows={};cases[kind]=rows
      for n=0,12 do
        local b,ui=set({"14","19","15","12","04","13","22","07"})
        for i=1,n do
          local ctx=spinContext(40,i==1,kind=="paid" or kind=="automatic",kind=="stone")
          ctx.isAutomaticCoreRepeat=kind=="automatic"
          ctx.spinIndexInWave=i
          prepare(ctx)
        end
        local s=labSlot()
        s.grid=board("WWWWWWWWA")
        local c=spinFixture(s,ui,41,1)
        local row={n=n}
        row.missing=K.selectBanStampSymbol("S",c)
        row.present=K.selectBanStampSymbol("A",c)
        row.crown=K.selectOldCrownSymbol("M",c)
        absorbCore("W")
        row.mods=modifierSummary(prepare(c))
        row.count=K.exportState()[1]._tornNoteSpinCount
        rows[#rows+1]=row
      end
    end
    return cases
  end)
end
suites.selection_rules=function()
  return withCores(function(set)
    local out={}
    for _,code in ipairs({"WWWWWWWWW","WWWWWWWWA","WASMDHAWM","JJJJJJJJJ","AMHAHHMAM","WJJJJJJJJ"}) do
      local row={};out[code]=row
      for _,sym in ipairs(symbols)do
        local _,ui=set({"04","12"})
        local slot=labSlot()
        slot.grid=unpackGrid(code)
        local c=spinFixture(slot,ui,41,1)
        local rec={};row[sym]=rec
        rec.crown=K.selectOldCrownSymbol(sym,c)
        rec.ban=K.selectBanStampSymbol(sym,c)
        rec.banned=prepare(c).bannedSymbol
        slot.grid=board("WWWWWWWWA")
        local c2=spinFixture(slot,ui,41,2)
        rec.kept=K.getOldCrownState(c2).selectedSymbol
        rec.reselect=K.selectOldCrownSymbol("A",c2)
        rec.newBan=K.selectBanStampSymbol("W",c2)
        rec.banned2=prepare(c2).bannedSymbol
        local c3=spinFixture(slot,ui,42,1)
        rec.third=K.getOldCrownState(c3).selectedSymbol
        rec.nextBan=K.selectBanStampSymbol("W",c3)
      end
    end
    return out
  end)
end
