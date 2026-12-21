-- Keep the local funded-spin harness from Lab/87 before Strategy resets
-- registrations. These are functions from this repository, scoped to one capture.
local fundedGroup
do
 for i=1,20 do
    local name,fn=debug.getupvalue(suites.funded_trials,i)
    if not name then break end
    if name=="trialGroup"then fundedGroup=fn;break end
 end
 assert(type(fundedGroup)=="function","Lab/87 trialGroup not available")
end
