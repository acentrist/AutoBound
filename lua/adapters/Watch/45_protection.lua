-- Apply the same eligibility rules before scoring and again on the
-- original field before any input. A reserve only authorizes its own ID.
do
local F,V,T=Expedition.pilot,Expedition.vanguard,Expedition.transfer
local function blocked(team,id,reason,reserve)
   local role=team.keep[id]
   local hero=team.hero
   local primary=hero and hero.id==id and (team.late or hero.grade=="prism"and hero.symbol=="W")
   if primary or team.seraph and team.seraph.id==id or team.protected and team.protected[id]then
      return "Cannot absorb a protected fighter"
   end
   if reason=="reserve"and reserve~=id then return "Wrong reserve donor"end
   if team.late and role and not (role=="seal"and reason=="reserve")then
      return "Cannot absorb a retained teammate"
   end
end
function W.checkDonor(team,choice,reserve)
   local why=blocked(team,assert(choice.victim),choice.reason,reserve)
   assert(not why,why)
end
function W.reserveDonor(team,raw,plan)
   local function available(id)
      local u=raw[id]
      if u and not u.absorbLocked and not u.isShadowMinion and u.sym==plan.target
         and u.absorbLV==1 and u.grade~="prism"and u.rank==1
         and not blocked(team,id,"reserve",id)then return id end
   end
   local requested=V.redeem(team,plan)
   if not requested then return end
   local current=team.saved[plan.target]
   return available(requested)or current and available(current.id)
end
function W.rankIntake(v,team,raw,deploy)
   -- Keep all receivers and their contribution to the formation. Both
   -- steps of the opening search consult the same exclusion table.
   local pool=T.copy(team)
   local key=team.late and "keep"or "protected"
   local excluded=T.copy(team[key])
   pool[key]=excluded
   for _,u in ipairs(team.paid)do
      local id=u.id
      if not excluded[id]and (blocked(team,id)or raw[id].absorbLocked
         or v.used>v.limit and T.cost(u)==0)then excluded[id]=true end
   end
   return F.absorb(v,pool,nil,deploy)
end
end
