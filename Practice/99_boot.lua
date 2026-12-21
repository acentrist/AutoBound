local inspection=Run.inspect()
Run.record("inspect",inspection)
if Run.waves==0 then
   Run.finish("inspected")
else
   assert(Run.activate,"Practice adapter is not available")
   Run.activate(inspection)
end
