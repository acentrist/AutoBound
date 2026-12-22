-- Check the selected ID independently of the donor ranking. An old
-- reserve request is never authority to consume a current main unit.
function W.checkDonor(team,choice,reserve)
   local id=assert(choice.victim)
   local role=team.keep[id]
   local hero=team.hero
   local primary=hero and hero.id==id and (team.late or hero.grade=="prism"and hero.symbol=="W")
   assert(not primary and not (team.seraph and team.seraph.id==id)
          and not (team.protected and team.protected[id]),"Cannot absorb a protected fighter")
   if choice.reason=="reserve"then
      assert(reserve==id,"Wrong reserve donor")
   end
   if team.late and role then
      assert(role=="seal"and choice.reason=="reserve","Cannot absorb a retained teammate")
   end
end
