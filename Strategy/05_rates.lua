-- Independent scale queries only. Fix the body/gear combination when
-- comparing growth at different waves. No late field is fast-forwarded.
suites.rates=function()
 local out={probes={},hosts={},door={},seed=42}
 for _,w in ipairs({31,40,41,150,151,400,500,581,600,800,811,935,991,999,1000,1001,1010,1050,1100,1200,1300,1500,2000})do
    local b=battle(w)
    assert(E.isActive(b))
    local hp,atk=E.enemyScale(b)
    out.probes[#out.probes+1]={w=w,hp=hp,atk=atk,poison=E.poisonScale(b),hosts=copy(E.waveTribes(b,w)),
                           gate=E.isGatekeeperWave(w),source=E.tableWave(b,w)}
 end
 for _,body in ipairs(E.TRIBES)do
    for _,gear in ipairs(E.TRIBES)do
       local b=battle(1001)
       local key=body.."|"..gear
       b.endless.tribes={}
       for i=1,E.depthOf(1001)do b.endless.tribes[i]=key end
       local hp,atk=E.enemyScale(b)
       local v={hp=hp,atk=atk,active=copy(E.waveTribes(b,1001)),aspd=E.traitSum(b,"aspd"),
                dot=E.traitSum(b,"dotTaken"),ranged=E.traitSum(b,"rangedTaken"),melee=E.traitSum(b,"meleeTaken")}
       out.hosts[key]=v
    end
 end
 -- Evaluate the forecasts for every door alternative before committing.
 for _,w in ipairs({970,980,990,1000,1010,1020,1050,1100})do
    local b=battle(w)
    local _,ui=field(w)
    b.endless.doorDepth=E.depthOf(w)+1
    local menu=assert(E.doorOffer(b,ui))
    local row={w=w,depth=b.endless.doorDepth,choices={}}
    for i,card in ipairs(menu.doors)do
       local nextField=battle(w+1)
       nextField.endless=copy(b.endless)
       local selected=assert(E.chooseDoor(nextField,i))
       nextField.endless.wave=w+1
       local hp,atk=E.enemyScale(nextField)
       row.choices[i]={body=card.body,gear=card.gear,reward=selected.reward,
                      hosts=copy(E.waveTribes(nextField,w+1)),hp=hp,atk=atk}
    end
    out.door[#out.door+1]=row
 end
 return out
end
