-- One paid target attempt under each of two distinct acquisition plans.
-- An ordinary reserve, equipped cores and access to the favorite are inputs.
-- Include setup boards with no useful Blast, and settle each target success.
do
suites.funding=function()
 local out={}
 for _,symbol in ipairs({"A","D","W"})do
    for _,machine in ipairs({"nudge","blast"})do
       local key=machine.."/"..symbol
       local second=machine=="blast"
       local ids=second and "04 07 12 15 22 27 41 45" or "04 07 12 13 15 19 22 39"
       local cfg={funded=true,ids={},trials=4096,machine=machine,target=symbol,offset=0,
                  double=true,second=second,chili=second,reverse=false,cube=false,rebound=false}
       for id in ids:gmatch("%d+")do cfg.ids[#cfg.ids+1]=id end
       status("funding "..key)
       out[key]=seeded(413+string.byte(symbol),fundedGroup,cfg)
    end
 end
 return out
end
end
