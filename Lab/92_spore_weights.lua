-- Record active weights where a spin consumes Spore Shroom. The projection
-- shown before prepareSpin is a separate query and can differ from the draw.
do
local function symbolRates()
  local t={}
  for _,sym in ipairs(ordinary)do
    t[sym]=tonumber(("%.14f"):format(assert(C.slot.symbolWeights[sym])))
  end
  return t
end

suites.spore_weights=function()
 return machineTrials(function(machine,set)
   if machine~="blast"then return {} end
   local output={}
   for _,bonus in ipairs({"base","13","22","13 22"})do
     local ids={"45","12","04"}
     for i in bonus:gmatch("%d+")do ids[#ids+1]=i end
     local cases={};output[bonus]=cases
     for _,target in ipairs(ordinary)do
       for _,favor in ipairs({"-","W","A","S","M","H","D"})do
         for _,ban in ipairs({"-","W","A","S","M","H","D"})do
           set(ids)
           local s,b,ui=labSlot()
           s.grid=unpackGrid("WASMDHAWM")
           local ctx=spinFixture(s,ui,41,1)
           local row={};cases[target..favor..ban]=row
           if favor~="-"then row.crown=K.selectOldCrownSymbol(favor,ctx)end
           if ban~="-"then row.ban=K.selectBanStampSymbol(ban,ctx)end
           row.noted=K.spore_shroom.noteBlast(41,target)
           local m=K.prepareSpin(ctx)
           row.joker=m.jokerChance
           row.active=symbolRates()
           K.finishSpinModifiers()
           K.prepareSpin(spinFixture(s,ui,41,2))
           row.following=symbolRates()
           K.finishSpinModifiers()
         end
       end
     end
   end
   return output
 end)
end
end
