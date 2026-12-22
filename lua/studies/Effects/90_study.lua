late.register("effects",function(c)
   local out={contacts={},followers={},relay={}}
   local function add(group,key,fn,...)
      assert(not out[group][key])
      status("effects "..group.." "..key)
      love.event.pump()
      local ok,value=pcall(seeded,2417,fn,c,...)
      out[group][key]=ok and value or {error=tostring(value)}
   end
   for _,w in ipairs({1,1000})do
      for _,owner in ipairs({"W06","S02","S07","A04","A03","D05","D06","D07","M03","H09","J01","A05"})do
         add("contacts",w.."/"..owner,FX.contact,w,owner,nil,1000,1e8)
      end
      for _,mark in ipairs({"poison","ruin","shrink","chill","fear","bash","blind","earthquake"})do
         add("contacts",w.."/"..mark,FX.contact,w,"W09",mark,1000,1e8)
      end
      for _,tag in ipairs({"W06","S02","S07","ruin","poison"})do
         local owner,mark=tag,nil
         if tag=="ruin"or tag=="poison"then owner="W09";mark=tag end
         add("contacts",w.."/"..tag.."/hp",FX.contact,w,owner,mark,1000,1e10)
         add("contacts",w.."/"..tag.."/atk",FX.contact,w,owner,mark,2000,1e8)
      end
   end
   for _,owner in ipairs({"A04","A03","D05","D06"})do
      for _,mode in ipairs({"out","in"})do add("followers",owner.."/"..mode,FX.follow,owner,mode)end
   end
   for _,item in ipairs({"none","44","48","53"})do add("followers","gear/"..item,FX.follow,"A03","in",item)end
   for _,w in ipairs({101,151,301,1001})do add("relay",tostring(w),FX.mushroom,w)end
   return out
end)
