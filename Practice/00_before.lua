-- Installed once in the dedicated practice process before love.run.
-- Loading the normal settings stays available. Do not save during quit.
local practiceWrites={}
local function mutePractice(group,result)
   return function()
      practiceWrites[group]=(practiceWrites[group] or 0)+1
      return result
   end
end
do
   local f=assert(love.filesystem)
   for _,k in ipairs({"write","append","remove","createDirectory"})do
      f[k]=mutePractice("filesystem",true)
   end
   local save=package.loaded["src.save"]
   if type(save)=="table" and type(save.save)=="function"then
      save.save=mutePractice("save",true)
   end
end
