-- Supply the same public draw stream to every detached contact.
late.register("scaling",function(c)
   local result={}
   local n=0
   local function emit(key,probe,...)
      assert(not result[key],key)
      n=n+1
      if n%5==1 then
         status("scaling "..n.." "..key)
         love.event.pump()
      end
      local ok,item=pcall(seeded,2417,probe,...)
      if not ok then status("contact error "..key.." "..tostring(item))end
      result[key]=ok and item or {error=tostring(item)}
   end
   Scaling.cards(emit,c)
   Scaling.routes(emit,c)
   Scaling.souls(emit,c)
   Scaling.marks(emit,c)
   Scaling.returns(emit)
   Scaling.prisms(emit)
   return {contacts=result,stages=scalingReaders.stages(),gates=scalingReaders.gates()}
end)
