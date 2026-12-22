"""Slotbound catalog exporter. Only accepts our non-executable table snapshot."""
from pathlib import Path
import argparse, collections, hashlib, json, math, re, shutil, tempfile

HERE = Path(__file__).resolve().parent
def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                               allow_nan=False) + "\n", encoding="utf-8", newline="\n")

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def require(ok, why):
    if not ok:
        raise ValueError(why)

def unescape(s):
    return re.sub(r"%([0-9A-F]{2})", lambda m: chr(int(m[1],16)), s)

def number(s):
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    n = float(s)
    return n if math.isfinite(n) else {"$luaNumber":s}

def parse(path):
    require(0 < path.stat().st_size < 160_000_000, "Invalid file size")
    lines = path.read_bytes().decode("utf-8").split("\n")
    if lines[-1]=="": lines.pop()
    first=lines.pop(0).split("\t")
    require(first[:2]==["slotbound_catalog","1"] and len(first)==4, "Snapshot format changed")
    last=lines.pop().split("\t")
    require(len(last)==3 and last[0]=="end", "Snapshot incomplete")
    n, m = map(int, last[1:])
    require(0<n<=60000 and 0<m<=500000,"Invalid size fields")
    tables=[{} for _ in range(n+1)]
    roots={}; warnings=collections.Counter(); modules={}
    def check(s):
        i=int(s)
        require(1<=i<=n, "Out of range table reference")
        return i
    for row in lines:
        typ,*a=row.split("\t")
        if typ=="root":
            name,i=a
            require(name not in roots, "Duplicate module "+name)
            roots[name]=check(i)
        elif typ=="field":
            i,kt,k,vt,v=a; tab=tables[check(i)]
            require(kt in ("string","number"),"Invalid field type")
            key=unescape(k) if kt=="string" else number(k)
            require(key not in tab, "Duplicate key "+k)
            if vt=="table": item=(check(v),)
            elif vt=="string": item=unescape(v)
            elif vt=="number": item=number(v)
            elif vt=="boolean":
                require(v in ("true","false"), "Bad boolean")
                item=v=="true"
            else:
                item={"$lua":vt}
                if vt!="function":warnings[vt]+=1
            tab[key]=item
        elif typ=="module":modules[a[0]]=a[1]
        elif typ in ("absent","unavailable","skip"):warnings[typ+"."+(".".join(a[1:]) if typ=="skip" else ".".join(a))]+=1
        else:raise ValueError("Unknown row type "+typ)
    require(sum(len(t) for t in tables)==m, "Field count mismatch")
    def expand(i,parents=()):
        if i in parents:return {"$ancestor":len(parents)-parents.index(i)}
        require(len(parents)<64,"Nested too deeply")
        t=tables[i]
        def val(x):return expand(x[0],parents+(i,)) if isinstance(x,tuple) else x
        if t and all(type(k)==int for k in t) and set(t)==set(range(1,len(t)+1)):
            return [val(t[j]) for j in range(1,len(t)+1)]
        # Sparse numeric keys are stringified. Disambiguate colliding types.
        return {(("#n:"+str(k)) if type(k)!=str and str(k) in t else str(k)):val(v) for k,v in t.items()}
    result={k:expand(i) for k,i in roots.items()}
    meta=dict(format=first[1],love=first[2],lua=first[3],tables=n,fields=m,
              warnings=dict(warnings),roots=sorted(roots),module_names=modules)
    return result,meta

def indexed(rows):
    out={}
    for entry in rows:
        key=str(entry["id"])
        require(key and key not in out,"Invalid or duplicate id "+key)
        out[key]=entry
    return out

def normalize(raw,meta):
    data={};warn=meta["warnings"]
    def emit(file,obj):
        require(isinstance(obj,dict) and obj,"No records for "+file)
        data[file]=obj
    def sub(o,keys):return {k:o[k] for k in keys.split() if k in o}
    en=raw["label.en"]
    def tr(k,default=None):return en.get(k,default)
    def group(prefix):
        return {k[len(prefix):]:v for k,v in en.items() if k.startswith(prefix)}
    c=raw["src.data.constants"]; e=raw["src.game.endless"]
    meta["version"]=c["VERSION"];meta["hotfix"]=c.get("HOTFIX")
    emit("constants",sub(c,"economy evolution hiddenLuck imprint power slot unitGrades"))
    emit("machines",sub(raw["src.game.machines"],"BLAST_CORES BLAST_SYMBOLS NUDGE_CORES ORDER defs"))
    emit("endless",{k:v for k,v in e.items() if k.isupper()})
    emit("hosts",{i:dict(parameters=v,en=group("endless_tribe_"+i+"_")) for i,v in e["TRIBE_TRAITS"].items()})
    emit("elites",{i:dict(parameters=v,en=group("endless_elite_"+i+"_")) for i,v in e["ELITES"].items()})
    probe=raw["catalog.waveQueries"];weights=raw["catalog.shopWeights"]
    fields=["isDoorWave","isGatekeeperWave","depthOf","eliteCount","bossStepAt"]
    require(len(weights)==1000 and all(len(probe[k])==len(weights) for k in fields),"Wave sample incomplete")
    require(all(abs(sum(w.values())-100)<1e-6 for w in weights),"Shop weights changed units")
    waves={f"{i+1:04}":dict(wave=i+1,shopWeights=w,**{k:probe[k][i] for k in fields}) for i,w in enumerate(weights)}
    emit("wave_queries",waves)
    unlock=raw["catalog.unlocks"];emit("unlock_links",unlock)
    emit("upgrade_labels",{k[8:-5]:dict(name_en=v,description_en=tr(k[:-4]+"desc"),stat_en=tr(k[:-4]+"stat"))
                           for k,v in en.items() if k.startswith("upgrade_") and k.endswith("_name")})
    shop=indexed(raw["catalog.shop"]);checks=raw["catalog.stage1Check"]
    require(set(shop)==set(checks) and all(type(v)==bool for v in checks.values()), "Item eligibility incomplete")
    for i,t in shop.items():
        t.update(name_en=tr("item.name."+i),effects_en=group("item.effect."+i+"."),
                 stage1=checks[i],unlock_node=unlock.get("item",{}).get(i))
        if checks[i]!=(t.get("stage","all") in ("all",1,"1")):warn["stage_conflict."+i]=1
    emit("items_all",shop)
    emit("items_stage1",{k:v for k,v in shop.items() if v["stage1"]})
    cores=raw["catalog.cores"]
    require(set(cores)==set(raw["catalog.coreIds"]), "Core ID index incomplete")
    for i,t in cores.items():
        require(t['id']==i,"Core key mismatch")
        k=t["key"]
        t.update(name_en=tr("core.name."+k),description_en=tr("core.desc."+k),
                 trigger_en=tr("core.trigger."+k),unlock_node=unlock["core"].get(i))
    emit("cores",cores)
    meta["core_translation_only"]=sorted(set(group("core.name."))-{t["key"] for t in cores.values()})
    stones=indexed(raw["src.game.stone"]["defs"])
    for i,t in stones.items():
        t.update(name_en=tr("stone.name."+t["key"]),description_en=tr("stone.desc."+t["key"]))
        if abs(sum(t["probs"].values())+t.get("special",0)-1)>1e-6:warn["stone_sum."+i]=1
    emit("stones",stones)
    for key,rows,prefix in [("quests",raw["src.game.quest"]["definitions"],"quest"),
                            ("traits",raw["src.data.randomoption"]["catalog"],"random_option")]:
        store=indexed(rows)
        for i,t in store.items():
            t.update(name_en=tr(prefix+".name."+i),description_en=tr(prefix+(".desc." if key=="quests" else ".effect.")+i))
            if key=="traits": t["unlock_node"]=unlock["trait"].get(i)
        emit(key,store)
    marks=c["imprint"]["definitions"]
    for i,t in marks.items():
        t.update(name_en=tr("imprint.name."+i),short_en=tr("imprint.short."+i),effects_en=group("imprint.desc."+i+"_"))
    emit("imprints",marks)
    sig={k:v for k,v in raw.get("catalog.signatures",{}).items() if v}
    if sig:emit("signature_queries",sig)
    else:meta["signature_mapping"]="unresolved"
    factions=raw["catalog.factions"]
    for i,t in factions.items():
        t.update(name_en=tr("faction."+i),synergy_en=group("synergy."+i+"."))
    emit("factions",factions)
    sk=raw["src.data.skill"]
    skills=sk["definitions"]
    for i,t in skills.items():
        t.update(name_en=tr("skill.name."+i),description_en=tr("skill.desc."+i))
    emit("skills",skills)
    aw=raw["src.data.awakening"]
    awakenings=aw["candidates"]
    for i,t in awakenings.items():
        texts=group(f"awakening.{aw['version']}.{i}.")
        t.update(name_en=texts.get("name"),texts_en=texts)
    emit("awakenings",awakenings)
    emit("awakening_owners",aw["units"])
    emit("awakening_rules",sub(aw,"version milestones inactive order"))
    stats=raw["src.game.promotion_stats"]["subclassStats"]
    fact=raw["src.data.faction"]["byClass"]
    owners=sk["byOwner"];aliases=raw["label.unitNameAliasKeys"]
    names=raw["label.unitNameMap"]; display=raw["label.unitNameDisplayMap"]
    chars={};links=[]
    def link(a,rel,b):links.append({"from":a,"relation":rel,"to":b})
    for key,v in sorted(stats.items()):
        ab=owners.get(key,[])
        require(all(k in skills for k in ab),"Unresolved skill "+key)
        label=display.get(key, key)
        if not tr("unit.name."+label) and ab: label=skills[ab[0]].get("owner",label)
        name=tr("unit.name."+label) or tr("unit.display."+label) or tr("unit.name."+key)
        faction=fact.get(key,fact.get(label))
        if faction:require(faction in factions,"Unresolved faction "+faction)
        chars[key]={"name_en":name,"source_key":key,"label_key":label,"base":v,"faction":faction,
                    "skill_ids":ab,"awakening_owner_ids":[]}
        if faction:link("character:"+key,"faction","faction:"+faction)
        for k in ab:link("character:"+key,"skill","skill:"+k)
    for i,t in aw["units"].items():
        candidates={t["key"],t["name"]}
        candidates.update(aliases.get(t.get("english"),[]))
        matches=sorted(candidates.intersection(chars))
        if len(matches)==1:
            key=matches[0];t["character_key"]=key
            chars[key]["awakening_owner_ids"].append(i)
            link("character:"+key,"awakening_pool","owner:"+i)
        else:warn["owner_unmatched."+i]=1
        for k in t["candidates"]:
            require(k in awakenings,"Unknown awakening "+k)
            link("owner:"+i,"candidate","awakening:"+k)
    emit("characters",chars)
    emit("character_aliases",dict(names=names,display=display,aliases=aliases,factions=fact,skills=owners))
    for groupname,objects in [("item",shop),("core",cores),("trait",data["traits"])]:
        for k,v in objects.items():
            if v.get("unlock_node"):link(groupname+":"+k,"unlock","node:"+v["unlock_node"])
    # Preserve observed relations. Missing owners remain distinct from missing skills.
    linked_skills={k for t in chars.values() for k in t["skill_ids"]}
    meta["skills_without_stat_record"]=sorted(set(skills)-linked_skills)
    for sym,by_grade in sig.items():
        for grade,k in by_grade.items():
            require(k in marks,"Unknown signature imprint "+k)
            link("symbol:"+sym+"/"+grade,"signature","imprint:"+k)
    for key,t in aw["units"].items():
        imprint=sig.get(t["sym"],{}).get(t["grade"])
        if imprint:
            t["signature_query"]=imprint
            link("owner:"+key,"signature_query","imprint:"+imprint)
    signatures={k for group in sig.values() for k in group.values()}
    meta["marks_without_signature"]=sorted(set(marks)-signatures)
    meta["signature_pairs"]=sum(len(g) for g in sig.values())
    meta["typed_fields"]="See raw/tables.tsv for source key types and shared references."
    meta["stone_empty_description"]=sorted(k for k,t in stones.items() if not t["description_en"])
    if meta["signature_pairs"]!=31:warn["review_signature_count"]=meta["signature_pairs"]
    emit("index_en",{
        cat:{t["name_en"] or k:{"source_id":k,**sub(t,cols)}
             for k,t in sorted(data[cat].items())}
        for cat,cols in {
            "characters":"base skill_ids faction awakening_owner_ids",
            "cores":"key machine rarity description_en trigger_en",
            "items_stage1":"key rarity prices effects_en",
            "quests":"grade description_en minWave maxWave",
            "stones":"key grade probs special description_en",
            "imprints":"short_en effects_en",
            "traits":"rarity description_en",
            "skills":"cooldown duration category activationType target description_en",
            "awakenings":"weight texts_en",
            "factions":"thresholds values synergy_en"
        }.items()})
    # Name collisions must never overwrite an object in the convenience index.
    for cat,look in data["index_en"].items():
        if len(look)!=len(data[cat]):
            data["index_en"][cat]={f'{v.get("name_en")} [{k}]':{"source_id":k,"name_en":v.get("name_en")} for k,v in data[cat].items()}
            warn["duplicate_name."+cat]=1
    data["relations"]=sorted(links,key=lambda r:(r["from"],r["relation"],r["to"]))
    for key in ("characters","skills","imprints","traits","quests","stones","cores","items_all","awakenings","factions"):
        missing=[k for k,v in data[key].items() if not v.get("name_en")]
        if missing:meta.setdefault("untranslated",{})[key]=missing
    meta["stage1_coverage"]={"stage_filter":"src.game.item.isAvailableForStage(item, 1)",
        "shop_stage_test":len(checks),"wave_range":[1,len(weights)],"wave_context":"single integer argument, title screen",
        "combat_verification":False,"character_source":"src.game.promotion_stats.subclassStats"}
    def functions(obj,pre=()):
        if isinstance(obj,dict):
            if obj.get("$lua")=="function":yield ".".join(pre)
            else:
                for k,v in obj.items():yield from functions(v,pre+(k,))
        elif isinstance(obj,list):
            for j,v in enumerate(obj,1):yield from functions(v,pre+(str(j),))
    emit("function_index",{k:sorted(functions(v)) for k,v in raw.items() if k.startswith("src.")})
    emit("module_tables",{k:v for k,v in raw.items() if k.startswith("src.")})
    return data

def changes(before,after,where=""):
    if isinstance(before,dict) and isinstance(after,dict):
        for k in sorted(before.keys()|after.keys()):
            p=where+"/"+k.replace("~","~0").replace("/","~1")
            if k not in before:yield {"op":"add","path":p,"value":after[k]}
            elif k not in after:yield {"op":"remove","path":p,"old":before[k]}
            else:yield from changes(before[k],after[k],p)
    elif before!=after or type(before)!=type(after):
        yield {"op":"change","path":where,"old":before,"value":after}

def split_variations(old_aw,new_aw,delta):
    # Runtime value caches can show one of several unchanged named parameters.
    # Keep the evidence separate without losing either observation.
    variations=[]; regular=[]
    for ch in delta:
        match=re.fullmatch(r"/src\.game\.awakening/values(?:V\d+)?/([A-Za-z0-9_]+)",ch["path"])
        if match and ch["op"]=="change":
            key=match[1]
            params=new_aw.get(key,{}).get("params")
            if isinstance(params,dict) and params==old_aw.get(key,{}).get("params"):
                def labels(value):
                    return sorted(k for k,v in params.items() if isinstance(v,list) and v==value)
                old,new=labels(ch["old"]),labels(ch["value"])
                if old and new:
                    variations.append(dict(ch,old_matching_parameters=old,new_matching_parameters=new))
                    continue
        regular.append(ch)
    return regular,variations

def main():
    ap=argparse.ArgumentParser(description="Analyze a complete Slotbound catalog snapshot")
    ap.add_argument("snapshot",type=Path)
    ap.add_argument("--build",required=True)
    ap.add_argument("--out",type=Path,default=HERE/"output")
    ap.add_argument("--previous",type=Path)
    ap.add_argument("--fingerprint",type=Path)
    args=ap.parse_args()
    require(args.build.isdecimal(),"Build must be numeric")
    raw,meta=parse(args.snapshot)
    data=normalize(raw,meta)
    sha=digest(args.snapshot)
    meta.update(app_id=4459590,steam_build=args.build,sha256=sha,schema_version=1,
                source="Slotbound / LÖVE / Lovely read-only module snapshot",stage=1,
                counts={k:len(v) for k,v in data.items()},parser_sha256=digest(Path(__file__)))
    if args.fingerprint:meta["files"]=read(args.fingerprint)
    args.out=args.out.resolve()
    args.out.mkdir(parents=True,exist_ok=True)
    name=f"build-{args.build}-{sha[:12]}"
    d=args.out/name
    prev=args.previous
    if not prev:
        choices=[f for f in args.out.glob("build-*/manifest.json") if f.parent!=d]
        if choices:prev=max(choices,key=lambda p:p.stat().st_mtime_ns).parent
    if d.exists():
        require(read(d/"manifest.json")==meta,"Immutable snapshot exists; choose another --out for a new parser")
        require(digest(d/"raw/tables.tsv")==sha and all(read(d/(k+".json"))==v for k,v in data.items()),"Existing output has been changed")
        print("Verified existing snapshot",d);return
    diff={"previous":None,"files":{},"runtime_observations":[]}
    if prev:
        prior=read(prev/"manifest.json")
        require(prior["app_id"]==4459590 and prior["schema_version"]==1,"Incompatible previous snapshot")
        diff["previous"]=prev.name
        for k in sorted(set(prior["counts"])|set(data)):
            require(re.fullmatch(r"[a-z0-9_]+",k),"Invalid previous file name")
            previous=read(prev/(k+".json")) if k in prior["counts"] else {}
            delta=list(changes(previous,data.get(k,{})))
            if k=="module_tables" and (prev/"awakenings.json").is_file():
                delta,diff["runtime_observations"]=split_variations(read(prev/"awakenings.json"),data["awakenings"],delta)
            if delta:diff["files"][k]=delta
        if set(meta["roots"])!=set(prior["roots"]):diff["module_change"]=True
    tmp=Path(tempfile.mkdtemp(prefix=".building-",dir=args.out))
    try:
        (tmp/"raw").mkdir()
        shutil.copyfile(args.snapshot,tmp/"raw"/"tables.tsv")
        require(digest(tmp/"raw"/"tables.tsv")==sha,"Snapshot changed while copying")
        for k,v in data.items():write(tmp/(k+".json"),v)
        write(tmp/"changes.json",diff)
        write(tmp/"manifest.json",meta)
        tmp.rename(d)
    finally:
        if tmp.exists():shutil.rmtree(tmp)
    print(d)
    print("Counts",meta["counts"])
    print("Warnings",meta["warnings"],"Missing translations",meta.get("untranslated"))
    print("Changed categories",sorted(diff["files"]),"Runtime observations",len(diff["runtime_observations"]))

if __name__=="__main__":main()
