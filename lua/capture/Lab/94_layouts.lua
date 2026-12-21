-- Keep the joint layout of guaranteed cells. A flat one-cell histogram
-- alone cannot exclude dependencies between the seal and the notes.
do
suites.forced_layouts=function()
  return withCores(function(set)
    local out={}
    for _,notes in ipairs({0,1,2})do
      local n=notes==0 and 8400 or (notes==1 and 25200 or 50400)
      local row={trials=n,layouts={}};out[tostring(notes)]=row
      for j=1,n do
        set(notes==0 and {"15"} or (notes==1 and {"15","19"} or {"15","19","14"}))
        if notes==2 then
          for i=1,5 do
            K.prepareSpin(spinContext(40,i==1,true,false))
            K.finishSpinModifiers()
          end
        end
        absorbCore("W")
        local m=K.prepareSpin(spinContext(41,true,true,false))
        local layout={".",".",".",".",".",".",".",".","."}
        local function mark(list,sym)
          for _,cell in ipairs(list)do
            local index=(cell.row-1)*3+cell.col
            assert(layout[index]==".","Duplicate forced cell")
            layout[index]=sym
          end
        end
        mark(m.forceCells,"W")
        mark(m.forceJokerCells,"J")
        addCount(row.layouts,table.concat(layout))
        K.finishSpinModifiers()
      end
    end
    return out
  end)
end
end
