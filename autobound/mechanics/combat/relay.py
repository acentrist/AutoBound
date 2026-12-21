"""Repeated contacts with defeated enemies, substitute targets and ground effects."""
from __future__ import annotations

from itertools import product
from math import ceil, floor, hypot

from autobound.mechanics.combat.zones import level_param

GAPS = (1,25,50,69,70,71,75,100,120,140,160,180,200,220,240,300)
EFFECTS = ("plain","none","boss","skip","double","later","both","bleed","bleed2","bleed3",
           "bleed4","rusty","fire","burn","heavy","repeat")
BANNER_TIMES = (0,5.99,6,6.01,6.2,6.3,6.4,7.99,8,8.01,9,10,11.99,12,12.1,17,18,34,36)
SHOTS = (-40,-13,-12,-11,-10,0,20,31,32,33,34,58,90,140)


def relay_grid():
    for level,gap in product(range(5),GAPS):
        for timer in (0,.2,.5,.8) if gap==25 else (0,):
            for kind in EFFECTS if gap==25 else ("plain","vertical"):
                yield f"{level}/{gap}/{timer}/{kind}",level,gap,timer,kind


def shares(values,ratio):
    """Use differences of rounded total damage, including the second transfer."""
    total = last = 0
    result = []
    for value in values:
        total += value
        now = floor(total*ratio+.5)
        result.append(now-last)
        last = now
    return result


def schedule(kind,timer,ratio):
    """Relative deadlines observed for the four synthetic status tables."""
    queue = []

    def add(name,duration,delay,interval,raw):
        n = 1+floor((duration-delay)/interval+1e-8)
        if n<=0:
            return
        points = shares([raw]*n,ratio)
        if kind=="repeat":
            points = shares(points,min(1,ratio))
        queue.append((name,duration,[(delay+i*interval,dmg) for i,dmg in enumerate(points)]))

    if kind not in ("none","burn","fire","rusty") and not kind.startswith("bleed"):
        add("poison",2-timer,max(0,.5-timer),.5,20 if kind=="heavy" else 12)
    if kind in ("rusty","both") or kind.startswith("bleed"):
        duration = {"bleed2":3-timer,"bleed3":timer}.get(kind,4-timer)
        delay = {"bleed2":2,"bleed4":.4}.get(kind,1)
        add("bleed",duration,delay,.4 if kind=="bleed4" else 1,31)
    if kind in ("burn","both"):
        add("burn",3-timer,1-timer,1,25)
    if kind in ("fire","both"):
        add("burn",3-timer,1-timer,1,33)
    return queue


def validate_relay(c,rows,item):
    name = "dot_relay"
    c.check(name,"keys",sorted(rows),sorted(k for k,*_ in relay_grid()))
    for key,lv,gap,timer,kind in relay_grid():
        row = rows[key]
        radius = item["transferRadius"] if lv else None
        ratio = level_param(item,"transferRatio",lv) if lv else None
        c.fields(name,key,row,dict(seed=343,lv=lv,gap=gap,kind=kind,timer=timer,before=72*.95/60,
                                   radius=radius,ratio=ratio,left=[{},{}],
                                   original=int(lv>0) if kind=="repeat" else None))
        recipient = int(kind in ("repeat","skip","later"))
        expected = schedule(kind,timer,ratio) if lv and gap<=radius else []
        c.check(name,key+"/recipients",len(row["delivery"]),2)
        c.check(name,key+"/other",row["delivery"][1-recipient],{})
        c.check(name,key+"/statuses",len(row["delivery"][recipient]),len(expected))
        impacts = []
        for j,(label,life,points) in enumerate(expected):
            k = key+f"/{j}"
            actual = row["delivery"][recipient][j]
            c.fields(name,k,actual,dict(kind=label,passedOn=True,next=1,expiresAt=row["before"]+life))
            c.check(name,k+"/ticks",len(actual["ticks"]),len(points))
            for i,(delay,value) in enumerate(points):
                c.fields(name,k+f"/{i}",actual["ticks"][i],dict(at=row["before"]+delay,damage=value))
                frame = max(1,ceil(delay*60/.95-1e-9))
                impacts.append((frame,-j,value))
        hits = [[frame,["uv"[recipient],dmg,"nil","nil","table"]] for frame,_,dmg in sorted(impacts)]
        c.check(name,key+"/ordered",list(row["hits"]),hits)


def validate_banner(c,rows,item):
    c.check("banner","levels",len(rows),4)
    for level,row in enumerate(rows):
        key = str(level)
        duration = level_param(item,"focusDuration",level) if level else None
        c.fields("banner",key,row,dict(lv=level,seed=343))
        c.check("banner",key+"/samples",len(row["seq"]),len(BANNER_TIMES))
        ready = 6 if level else None
        until = None
        for i,t in enumerate(BANNER_TIMES):
            tag = {6.2:"swap",6.3:"reject",6.4:"dead"}.get(t,"ordinary")
            if level and t>=ready:
                ready = t+6
                until = t+duration
            choice = 0
            if until and t<until and tag!="reject":
                choice = 1 if t<6.2 or tag=="dead" else 3
            c.fields("banner",key+f"/{i}",row["seq"][i],dict(t=t,tag=tag,choice=choice,readyAt=ready,
                     interval=6 if level else None,duration=duration,untilTime=until))


def lens_grid():
    for lv,d in product(range(5),SHOTS):
        for mode in ("turn","empty","keep","same") if d==20 else ("turn",):
            for late in (0,12):
                yield f"{lv}/{d}/{mode}/{late}",lv,d,mode,late


def intercept(row):
    """Displacement from projectile before its update to the moved enemy's collision center."""
    origin,updated = row["states"]
    box = updated["enemy"]
    dx,dy = (box["colX"]+.5*box["colW"]-origin["x"],box["colY"]+.5*box["colH"]-origin["y"])
    return dx,dy,hypot(dx,dy)


def validate_lens(c,rows,item):
    name = "follow"
    c.check(name,"keys",sorted(rows),sorted(k for k,*_ in lens_grid()))
    for key,lv,d,mode,late in lens_grid():
        t = rows[key]
        c.fields(name,key,t,dict(lv=lv,d=d,mode=mode,late=late,seed=811,id="05",first=39,
                                  removed="dead" if mode!="keep" else None))
        c.fields(name,key+"/shot",t["projectile"],dict(basicAttack=True,dmg=40))
        bonus = level_param(item,"retargetDamageBonus",lv) if lv else 0
        radius = item["retargetRadius"]
        check = dict(radius=radius,target="dead",bonus=bonus) if lv else {}
        c.check(name,key+"/lens",t["lens"],check)
        a,b = t["states"]
        c.fields(name,key+"/prior",a,dict(tick=39+late,dmg=40,by="actor",lens=check))
        dx,dy,distance = intercept(t)
        redirect = bool(lv and mode!="keep" and distance<=radius)
        after = dict(check)
        if lv and mode!="keep":
            after.update(searched=True)
        if redirect:
            after.update(target="near",redirected=True)
            c.fields(name,key+"/aim",b["velocity"],dict(vx=240*dx/distance,vy=240*dy/distance))
        c.fields(name,key+"/next",b,dict(tick=40+late,dmg=40,by="actor",lens=after,
                 x=a["x"]+b["velocity"]["vx"]*.95/60,y=a["y"]+b["velocity"]["vy"]*.95/60))
        c.check(name,key+"/count",len(t["hits"])<=1,True)
        if redirect or mode in ("keep","same"):
            c.check(name,key+"/contact",bool(t["hits"]),True)
        if t["hits"]:
            # A late, normal hit may belong to a subsequent arrow.
            c.fields(name,key+"/hit",t["hits"][0],dict(amount=floor(40*(1+bonus*redirect)+.5),
                     who="dead" if mode=="keep" else "near",by="actor",tick=t["stop"]))


def validate(c,data,catalog):
    items = catalog["items_stage1"]
    validate_banner(c,data["banner"],items["20"])
    validate_lens(c,data["follow"],items["05"])
    validate_relay(c,data["dot_relay"],items["08"])
