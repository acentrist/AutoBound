-- These helpers only supply detached battles from recorded, versioned inputs.
-- Calibrate the option against the installed probability table.
do
local function option(x)
   for _,d in ipairs(R.catalog)do
      if d.id==x.id then
         local p=0
         for _,v in ipairs(d.variants)do
            if v.value==x.value then
               local o=assert(R.rollForId(x.id,function()return p+v.chance/2 end))
               assert(o.id==x.id and (o.variant or {}).value==x.value,"Unknown trait variant")
               return o
            end
            p=p+v.chance
         end
      end
   end
   error("Missing observed trait "..x.id)
end
Expedition.fixtureOption=option

function Expedition.fixtureChoices(s,case,strict)
   s.rect=StageField.configure(s.b,s.ui)
   s.phase="fixture"
   s.promoteChoice=function(m)
      local id=Journey.identity(s,m.ru)
      for _,x in ipairs(case.promotions)do
         if x.id==id and m.targetRank==x.rank then
            local o=assert(m.options[x.pos])
            assert(not o.locked)
            o.randomOption=option(x.trait)
            return x.pos
         end
      end
      assert(not strict,"Additional promotion")
      for j,o in ipairs(m.options)do if not o.locked then return j end end
      error("Missing promotion")
   end
   s.awakenChoice=function(u,hand)
      local id=Journey.identity(s,u)
      for _,x in ipairs(case.awakenings)do
         if id==x.id and x.slot==A.stage(u)+1 then
            hand[1]=x.choice
            return 1
         end
      end
      assert(not strict,"Additional awakening")
      return 1
   end
end
end
