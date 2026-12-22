"""Stage 1 entry clocks and isolated enemy attacks, including delayed arrivals."""
from collections import Counter, defaultdict
from itertools import product

from autobound.mechanics.combat import formations

WAVES = (1,5,10,15,25,30,31,35,40,41,45,55,65,100,175,200)
# Source verification on the two non-boss ordinary Endless waves uses map 44.
# The catalog's principal timeline uses a different map.
SEED_44 = {31:24, 41:27}
MODES = ("native","wide","defaults","original","nodef","zero","half","both","slow","wipe")
SPECIAL = {
    ("Howl Orc","other"): (56,False),
    ("Orc Arch Shaman","other"): (48,True),
    ("Orc War Chief","other"): (48,False),
    ("Orc Berserker","other"): (18,True),
    ("Orc Berserker","skill"): (24,False)
}


def design():
    for w, mode in product(WAVES, MODES):
        for hz in ((30,60,120) if mode in ("native","zero","half","slow") else (60,)):
            yield f"{w}/{mode}/{hz}", (w, mode, hz)


def profile(mode):
    if mode in ("defaults","original"):
        return {}
    p = dict(suddenDeathWipeoutDelay=5 if mode=="wipe" else 2.5)
    if mode != "nodef":
        override = dict(zero=0,half=.5,both=1,slow=3).get(mode)
        p.update(enemySpawnDelay=1 if override is None else override,
                 judgementEnemySpawnDelay=0 if override is None else override)
    return p


def geometry(mode):
    rect = dict(x=0, y=0, w=1000, h=400) if mode in ("wide","original") else formations.RECT
    bounds = dict(wide=[29,461,205,348], defaults=[237,394,162,258],
                  original=[32,461,209,346]).get(mode, formations.BOUNDS)
    return dict(rect=rect, bounds=bounds)


def elapsed_ticks(delay, dt):
    """Use accumulated binary64 frame durations, including the tick at equality."""
    if delay<0 or dt<=0:
        raise ValueError("Time step must be positive and delay nonnegative")
    n, elapsed = 0, 0.
    while elapsed < delay:
        elapsed += dt
        n += 1
    return max(n,1)


def entry(w, mode, hz):
    if hz not in (30,60,120) or mode not in MODES or int(w)!=w or w<1:
        raise ValueError("Unknown Stage 1 entry condition")
    cfg = profile(mode)
    judge = w%10 == 5
    initial = elapsed_ticks(2.5, 1/hz)-1 if judge else 0
    delay = cfg.get("judgementEnemySpawnDelay",3) if judge else cfg.get("enemySpawnDelay",0)
    return initial+elapsed_ticks(delay,.95/hz)


def validate_timing(c, data):
    raw = data["field_timing"]
    c.check("entry_clock", "panel", sorted(raw), sorted(dict(design())))
    for key, (w,mode,hz) in design():
        t, layout = entry(w,mode,hz), geometry(mode)
        r = raw[key]
        source = SEED_44.get(w,data["waves"][w-1]["source"])
        c.fields("entry_clock",key,r,dict(wave=w, mode=mode, hz=hz, seed=779, source=source, entry=t,
                 clock=t*.95/hz, geometry=layout, profile=profile(mode)))
        a,b,x,y = layout["bounds"]
        c.fields("entry_clock",key,r["actor"],dict(sym="W", dmg=9, hp=70, maxhp=70,
                 x=(a+b)//2,y=(x+y)//2,distance=50))
        events = r["calls"]
        c.check("entry_clock",key+"/batch",all(e["tick"]==t for e in events),True)
        c.fields("entry_clock",key+"/first",events[0],dict(key="noteSpawn",kind=r["enemy"]["kind"]))
        c.check("entry_clock",key+"/last",events[-1]["key"],"decorateWave")
        c.check("entry_clock",key+"/initial",r["enemy"]["kind"] in data["enemies"],True)
        times = [r[x] for x in ("taken","damage") if x in r]
        c.check("entry_clock",key+"/window",all(t<=v<=r["stop"]<=hz*18 for v in times),True)
        if mode not in ("native","wide"):
            c.check("entry_clock",key+"/stop",r["stop"],t)


def contacts(c, data):
    raw = data["enemy_contact"]
    enemies = data["enemies"]
    c.check("contact","kinds",sorted(raw),sorted(enemies))
    for enemy, rows in raw.items():
        c.check("contact",enemy+"/gaps",sorted(rows),["100","250","32"])
        base = enemies[enemy]
        for distance,r in rows.items():
            key = enemy+"/"+distance
            adds = 6 if enemy=="Grimwolf Orc" else 0
            c.fields("contact",key,r,dict(gap=int(distance),seed=983,ticks=1200,peak=1+adds,state="battle"))
            c.fields("contact",key+"/stats",r["initial"],{k:base.get(k) for k in (
                         "kind","hp","maxhp","dmg","speed","distance","atkTicks","atkPeriod","isBoss")})
            c.fields("contact",key+"/end",r["finish"],dict(hp=50000-r["loss"],maxhp=50000,_battleTaken=r["loss"]))
            c.check("contact",key+"/summons",len(r["group"]),adds)
            for birth in r["group"]:
                c.fields("contact",key+"/wolf",birth,dict(kind="Wolf",hp=enemies["Wolf"]["hp"],dmg=enemies["Wolf"]["dmg"]))
            c.check("contact",key+"/first",r["first"],r["hits"][0]["tick"])
            c.check("contact",key+"/sources",r["sources"],dict(Counter(x["source"] for x in r["hits"])))
            c.check("contact",key+"/events",r["totals"],dict(Counter(x["kind"] for x in r["hits"])))
            loss = defaultdict(int)
            for i,t in enumerate(r["hits"]):
                src, channel = t["source"], t["kind"]
                allowed = {enemy,"Wolf"} if adds else {enemy}
                c.check("contact",key+f"/{i}/origin",src in allowed,True)
                stats = (enemies[src]["dmg"],src in ("Orc Arch Shaman","Orc Axe Raider")) if channel=="basic" else (
                         SPECIAL.get((src,channel)))
                c.check("contact",key+f"/{i}/amount",(t["n"],t["projectile"]),stats)
                loss[t["tick"]] += t["n"]
            c.check("contact",key+"/timeline",r["changes"],[dict(tick=t,n=m) for t,m in sorted(loss.items())])
            c.check("contact",key+"/total",r["loss"],sum(loss.values()))


def wipe_design():
    for w,kind,t in product((1,5,10,15,25,35,45,55,65,105),("empty","weak","warrior"),("native",0,1,5)):
        for hz in ((30,60,120) if w==5 else (60,)):
            yield f"{w}/{kind}/{t}/{hz}", (w,kind,2.5 if t=="native" else t,hz)


def wipe_frame(row):
    """In the measured sudden-death fixtures a breach can preempt the no-survivor clock."""
    if not row["sudden"]:
        return None
    age = elapsed_ticks(max(.5,row["delay"]),.95/row["hz"])
    timer = row.get("death",1) + age - 1
    return min(row.get("leak",timer),timer)


def validate(c, data):
    validate_timing(c,data)
    contacts(c,data)
    raw = data["wipe"]
    c.check("wipe","cases",sorted(raw),sorted(dict(wipe_design())))
    for key,(w,kind,delay,hz) in wipe_design():
        r = raw[key]
        sudden = w%5==0
        trigger = wipe_frame(r)
        appears = entry(w,"native",hz)
        if sudden and appears>=trigger:
            appears = None
        c.fields("wipe",key,r,dict(wave=w,kind=kind,hz=hz,delay=delay,seed=779,
                 initial=7,sudden=sudden,entry=appears,final=0 if sudden else 7,hit=trigger))
        c.fields("wipe",key+"/result",r["out"],dict(victory=w==1 and kind=="warrior",tick=r["last"]))
        c.check("wipe",key+"/died","death" in r,kind=="weak" or (sudden and kind=="warrior"))
        c.check("wipe",key+"/first",r["changes"][0]["tick"],0)
        c.check("wipe",key+"/final",r["changes"][-1]["hp"],r["final"])
        for field, predicate in (("leak",lambda t:t["breach"]),("death",lambda t:t["dead"]),
                                 ("hit",lambda t:t["hp"]<r["initial"]),("entry",lambda t:t["enemies"]>0)):
            c.check("wipe",key+"/"+field,r.get(field),next((t["tick"] for t in r["changes"] if predicate(t)),None))
