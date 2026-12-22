"""Target, damage and cooldown checks under fixed, synthetic contact conditions."""
from __future__ import annotations

from math import floor

WAVES = (1, 5, 10, 15, 20, 30, 31, 35, 40, 45, 100)
MODES = {"11": ("zero", "one", "many"), "19": ("close", "distant", "edge"),
         "20": ("close",), "21": ("close",), "25": ("close", "low"),
         "27": ("clean", "stun", "debuff", "slow")}
RANGES = dict(M=140, A=150, W=50, D=60, S=55, H=55)


def trait_grid():
    for trait, modes in MODES.items():
        for wave in WAVES if trait in {"20", "21"} else (1,):
            for mode in modes:
                for lv in range(2 if trait == "25" else 6):
                    yield f"{trait}/{wave}/{mode}/{lv}", trait, wave, mode, lv


def wave_bonus(trait, wave, bonus):
    if trait == "20" and wave % 10 == 5 or trait == "21" and wave % 10 == 0:
        return 1+bonus
    return 1


def validate_basics(c, cases, catalog):
    name = "trait_target"
    c.check(name, "grid", sorted(cases), sorted(k for k,*_ in trait_grid()))
    for key, trait, wave, mode, level in trait_grid():
        r = cases[key]
        option = catalog["traits"][trait]["variants"][level-1].get("value") if level else None
        bonus = float(option.strip("+%"))/100 if option else 0
        c.fields(name, key, r, dict(id=trait, w=wave, mode=mode, lv=level, option=option,
                                   sudden=wave % 5 == 0, ticks=360, seed=317))
        archer = trait in {"19", "25"}
        sym = "A" if archer else "W"
        attack = (8 if archer else 9) * wave_bonus(trait, wave, bonus)
        c.fields(name, key+"/base", r["starting"], dict(sym=sym, distance=RANGES[sym], dmg=attack))
        total = 1+{"one": 1, "many": 3}.get(mode, 0)
        c.check(name, key+"/seconds", len(r["group"]), 6)
        last = total
        for i, v in enumerate(r["group"]):
            p = key+f"/sample/{i}"
            c.check(name, p+"/survivors", 1 <= v["living"] <= last, True)
            last = v["living"]
            observed = attack*(1+(total-last)*bonus)
            c.check(name, p+"/attack", v["atk"], observed)
        if total>1:
            c.check(name, key+"/casualty", last<total, True)
        c.check(name, key+"/end", r["finish"]["dmg"], observed)
        c.check(name, key+"/account", r["finish"]["_battleDamageDealt"], sum(t["n"] for t in r["hits"]))
        c.check(name, key+"/contact", bool(r["hits"]), not (level>0 and mode=="edge"))
        if trait=="25":
            c.check(name, key+"/selected", "predatory_instinct.choose" in r["calls"], level>0)
        applied = (trait=="19" and mode=="close") or (trait=="27" and mode!="clean")
        target = 2 if trait=="19" and mode=="close" and level else 1
        prev = 0
        for n, hit in enumerate(r["hits"]):
            p = key+f"/contact/{n}"
            c.check(name, p+"/time", prev<hit["tick"]<=r["ticks"], True)
            prev = hit["tick"]
            c.check(name, p+"/attack", any(abs(hit["dmg"]-attack*(1+j*bonus))<1e-8
                                           for j in range(total-last+1)), True)
            damage = floor(hit["dmg"]*(1+bonus if applied else 1)+.5)
            c.fields(name, p, hit, dict(index=target, basic=True, n=damage))


def validate_cloak(c, cases):
    name = "cloak"
    c.check(name, "grid", len(cases), len(RANGES)*2*5)
    for sym, distance in RANGES.items():
        for enemy, dmg in (("Orc Axe Raider",12), ("Goblin",6)):
            for level in range(5):
                key = f"{level}/{sym}/{enemy}"
                r = cases[key]
                c.fields(name, key, r, dict(id="07", lv=level, s=sym, kind=enemy, base=distance, seed=811))
                blocks = level if enemy=="Orc Axe Raider" and sym in "AM" else 0
                c.check(name, key+"/events", len(r["events"]), 6)
                misses = []
                prev = 0
                for i, e in enumerate(r["events"]):
                    p = key+f"/contact/{i}"
                    c.check(name, p+"/time", prev < e["when"] <= 1500, True)
                    prev = e["when"]
                    c.fields(name, p, e, dict(args=["b","a",dmg,"e","table"], out=[i<blocks]))
                    if i>=blocks:
                        misses.append(dict(tick=prev, loss=dmg))
                c.check(name, key+"/delivered", r["hits"], misses)
                loss = (6-blocks)*dmg
                c.fields(name, key, r["actor"], dict(hp=5000-loss, maxhp=5000,
                                                    _battleTaken=loss, _battleTakenShield=0))


def validate(c, data, catalog):
    validate_basics(c, data["trait_trigger"], catalog)
    validate_cloak(c, data["cloak"])
    validate_slots(c, data["slot_cost"])
    validate_counters(c, data["counter_trigger"])
    validate_contact(c, data["contact_triggers"], catalog)

LUCK_MODES = ("nudge","blast","many","summon","miss","zero","other")
KILL_MODES = ("wave","summon","manual","tower","item","skill","safe")
LAYOUT_COST = dict(empty=1,free=0,heavy=2,both=2,opposite=2)


def validate_counters(c,series):
    name = "counter_trigger"
    c.check(name,"paths",len(series),28)
    for trait,modes in (("23",LUCK_MODES),("24",KILL_MODES)):
        for mode in modes:
            for enabled in (False,True):
                key = f"{trait}/{mode}/{str(enabled).lower()}"
                run = series[key]
                c.fields(name,key,run,dict(trait=enabled,mode=mode,seed=331))
                c.check(name,key+"/length",len(run["events"]),12 if trait=="23" else 31)
                for i,v in enumerate(run["events"],1):
                    if trait=="23":
                        n = i if enabled and mode in ("nudge","blast","many") else 0
                        expect = dict(i=i,handled=True if mode not in ("miss","other") else None,
                                      trait="23" if enabled else None,first=n or None,second=n or None,
                                      meta=n or None,opt=n or None,get=[n,n//2,n%2])
                    else:
                        n = i if enabled and mode in ("wave","skill") else 0
                        expect = dict(i=i,credited=mode not in ("safe","item"),counted=True,first=n or None,
                                      second=n or None,meta=n or None,roster=n or None,get=[n//10,n%10,n],
                                      basic=100+n//10,dot=100,skill=100)
                    c.fields(name,key+f"/{i}",v,dict(**expect,other=None,raw=None,saved=None))


def validate_slots(c,series):
    name = "slot_cost"
    c.check(name,"paths",len(series),200)
    for bonus in range(4):
        for layout,cost in LAYOUT_COST.items():
            for n in range(1,11):
                key = f"{bonus}/{layout}/{n}"
                owned = n-1+cost
                room = n+max(0,5+bonus-owned)
                c.fields(name,key,series[key],dict(layout=layout,bonus=bonus,n=n,cost=cost,actual=n,owned=owned,
                          room=room,acquire=layout=="empty" and owned<5+bonus))


CONTACT = dict(shield=("W","legendary",2,2,"shadow_harvest"),
               ruin=("W","legendary",3,2,"ruin_tremor"),
               wings=("H","rare",3,2,"wings_of_victory"),
               signal=("H","rare",2,2,"victory_signal"),
               echo=("M","prism",2,1,"spell_echo"),mirror=("M","prism",3,1,"prophetic_mirror"),
               **{k:("A","normal",3,1,"triple_shot") for k in ("timer","chain","refund","flare")},
               **{k:("A","normal",1,1,None) for k in ("pick","strike","unity")})
CARRIED = dict(timer="30",chain="30",strike="27",pick="25")
ITEMS = dict(timer="28",refund="28",unity="44",flare="57")


def contact_grid():
    for mode,(sym,grade,rank,branch,skill) in CONTACT.items():
        for level in range(dict(timer=2,refund=2,flare=3,unity=2).get(mode,1)+1):
            for variant in range(1,6 if level and mode in ("timer","chain") else 2):
                key = f"{mode}/{level}"+(f"/{variant}" if variant>1 else "")
                yield key,mode,level,variant


def timer_after(progress,duration,refund,cut):
    """Progress at the first qualifying kill. The hourglass applies first."""
    paid = min(duration,progress+duration*refund)
    return paid+(duration-paid)*cut


def callbacks(row,kind):
    return [x for x in row["calls"] if x["key"]==kind]


def validate_contact(c,rows,catalog):
    from autobound.mechanics.combat.zones import level_param
    name = "contact_triggers"
    c.check(name,"keys",sorted(rows),sorted(key for key,*_ in contact_grid()))
    for key,mode,lv,variant in contact_grid():
        t = rows[key]
        sym,grade,rank,branch,skill = CONTACT[mode]
        trait = CARRIED.get(mode) if lv else None
        value = catalog["traits"][trait]["variants"][variant-1].get("value") if trait else None
        weak = (5 if lv else 0) if sym in "WH" else (4 if mode in ("timer","refund","chain","flare") else 0)
        c.fields(name,key,t,dict(seed=379,actor=sym,rank=rank,grade=grade,branch=branch,level=lv,variant=variant,
                                skill=skill,weak=weak,trait=trait,value=value))
        item = catalog["items_stage1"][ITEMS[mode]] if mode in ITEMS and lv else None
        def check(label,a,b):
            c.check(name,key+"/"+label,a,b)
        def hits(handler):
            return t["counts"].get(handler,0)
        check("fired",bool(t["hits"]),True)
        check("duration",t["stats"][-1]["tick"],800)
        check("ordered",all(1<=h["tick"]<=800 for h in t["hits"]),True)
        if mode in ("timer","chain","refund"):
            refund = level_param(item,"refundRatio",lv) if item else 0
            cut = float(value.strip("-%"))/100 if trait else 0
            check("refund",hits("reapers_hourglass/refund"),int(bool(item)))
            check("kills",[r["kills"] for r in t["ev"]],[1,2,3,4])
            check("duration_skill",t["stats"][0]["info"][0]["skill"]["cd"],4)
            for j,r in enumerate(t["ev"]):
                base = r["prior"]+.95/60
                check(f"timer{j}",r["after"],base if j else timer_after(base,4,refund,cut))
        elif mode=="shield":
            check("killed",hits("shadow_harvest/onKill"),weak)
            grants = [r["out"][0] for r in callbacks(t,"shadow_harvest/onKill") if r["out"]]
            check("grants",len(grants),2*lv)
            for j,r in enumerate(grants):
                c.fields(name,key+f"/{j}",r,dict(t=2,hp=36,lastHP=240,by="a1",origin="ShadowHarvest"))
        elif mode=="ruin":
            check("killed",hits("ruin_tremor/onKill"),weak)
            check("quake",hits("ruin_tremor/stomp"),lv)
        elif mode in ("signal","wings"):
            check("cast",hits("victory_signal/activate"),lv)
            if lv:
                events = t["ev"]
                turn = callbacks(t,"victory_signal/activate")[0]["tick"]
                check("kills",[r["kills"] for r in events],[1,2,3,4,5])
                check("after_fourth",events[3]["tick"]<turn<=events[4]["tick"],True)
                for j in (3,4):
                    first = next(r for r in t["stats"] if r["tick"]==events[j]["tick"])["info"][0]
                    c.fields(name,key+f"/{j}",first["skill"],dict(victoryCharge=4 if j==3 else 1,
                             aspdBonus=.15 if mode=="signal" else .25))
                    if j==4:
                        check("remaining",first["unit"]["_victorySignalT"],4-(events[j]["tick"]-turn)*.95/60)
        elif mode in ("echo","mirror"):
            for label,amount in zip(("arm","charge","release","replay"),(1,2,2,0) if mode=="echo" else (3,4,4,3)):
                check(label,hits("spell_echo/"+label),amount*lv)
        elif mode=="flare":
            check("death",hits("crossfire_flare/onDeath"),4)
            check("commit",hits("crossfire_flare/commit"),int(bool(item)))
            if item:
                interval = level_param(item,"triggerInterval",lv)
                confirm = callbacks(t,"crossfire_flare/commit")[0]
                check("commit_success",confirm["out"],[True])
                check("pending",t["stats"][1]["scene"]["_crossfireFlare"]["pending"],"table")
                check("interval",t["stats"][-1]["scene"]["_crossfireFlare"]["interval"],interval)
                check("when",t["stats"][-1]["scene"]["_crossfireFlare"]["readyAt"],
                      (25+confirm["tick"])*.95/60+interval)
        elif mode=="unity":
            boost = 3*level_param(item,"damagePerType",lv) if item else 0
            checks = callbacks(t,"necklace_of_unity/bonus")
            check("tested",len(checks),12)
            for j,r in enumerate(checks):
                check(f"synergy{j}",r["out"][0],boost)
                check(f"members{j}",r["out"][1],4 if item else 0)
            for j,r in enumerate(callbacks(t,"necklace_of_unity/modifyDamage")):
                check(f"adjust{j}",r["out"][0],r["args"][2]*(1+boost))
        elif mode=="strike":
            check("stun",t["hits"][0]["n"],9 if trait else 8)
            for j,r in enumerate(callbacks(t,"opportunity_strikes/basicDamage")):
                check(f"pre_round{j}",r["out"][0],8*1.15 if trait else 8)
        elif mode=="pick":
            pick = callbacks(t,"predatory_instinct/choose")
            check("choose",bool(pick),bool(trait))
            if pick:
                check("chosen",pick[0]["out"],["e7"])
            check("intercepted",t["hits"][0]["target"],"e1")
