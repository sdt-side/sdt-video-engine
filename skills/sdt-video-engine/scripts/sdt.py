#!/usr/bin/env python3
"""Offline SDT prompt compiler. Standard library only."""
import argparse, hashlib, json, pathlib, re, shutil, sys, uuid
import storyboard, anime_continuity
from image_reference import image_kind
VERSION="0.6.0"
ASSET_DIRS={"character":"assets/characters","costume":"assets/costumes","style":"assets/styles","location":"assets/locations","prop":"assets/props","storyboard":"templates/storyboards","script":"templates/scripts"}
PROJECT_DIRS=tuple(ASSET_DIRS.values())+("assets/media/characters","assets/media/styles","assets/media/locations","assets/media/props","assets/media/audio","assets/media/keyframes","docs","episodes","runs","deliverables","archive")
ROLES=set(storyboard.ROLES)
TYPES=set("character costume style location prop storyboard script".split())
SAFE=re.compile(r"^[a-zA-Z0-9_-]+$")
def dump(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)
def canonical(x):
    """Sort mapping keys recursively; list order remains meaningful."""
    if isinstance(x,dict): return {k:canonical(x[k]) for k in sorted(x)}
    if isinstance(x,list): return [canonical(v) for v in x]
    return x
def read(p): return json.loads(p.read_text(encoding="utf-8"))
def write(p,x): p.write_text(dump(x)+"\n",encoding="utf-8")
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def key(x): return hashlib.sha256(dump(x).encode()).hexdigest()
def contained(root,p):
    p=(root/p).resolve()
    if not p.is_relative_to(root.resolve()): raise ValueError("path escapes project")
    return p
def safe(x): return isinstance(x,str) and bool(SAFE.fullmatch(x))
def integer(x): return type(x) is int
def external_root(root):
    root=root.resolve()
    core=pathlib.Path(__file__).resolve().parents[1]
    if root.is_relative_to(core) or core.is_relative_to(root):
        raise ValueError("Project data must be outside the SDT engine directory")
    return root
def manifest(root):
    p=contained(root,pathlib.Path("project.json"))
    return read(p) if p.is_file() else None
def initialize(root, demo=False, project_id=None, title=None):
    root=external_root(root)
    existing=manifest(root)
    pid=project_id or (existing["id"] if existing else root.name)
    if not safe(pid): raise ValueError("Invalid project ID; use ASCII letters, digits, underscore or hyphen")
    if existing and existing.get("id")!=pid: raise ValueError("Project ID mismatch; cannot reuse a different project folder")
    legacy=(root/"assets").is_dir() and not existing
    root.mkdir(parents=True,exist_ok=True)
    for name in PROJECT_DIRS:
        contained(root,pathlib.Path(name)).mkdir(parents=True,exist_ok=True)
    if not existing and not legacy:
        write(root/"project.json",{"schema_version":"0.4","id":pid,"project_uid":str(uuid.uuid4()),"title":title or pid,"engine_version":VERSION})
    m=manifest(root)
    bible=contained(root,pathlib.Path("docs/Project_Bible.md"))
    if not bible.exists() and m:
        bible.write_text("# "+m["title"]+" — Project Bible\n\n## Characters\n\n## Visual style\n\n## Storyboard rules\n\n## Script rules\n",encoding="utf-8")
    if demo:
        source=pathlib.Path(__file__).resolve().parents[1]/"assets/demo"
        for f in source.rglob("*.json"):
            rel=f.relative_to(source); obj=read(f)
            if rel.parts[0]=="assets":
                dest=contained(root,pathlib.Path(ASSET_DIRS[obj["type"]])/f.name)
            else:
                if m: obj["project_uid"]=m["project_uid"]
                dest=contained(root,pathlib.Path("episodes")/obj["id"]/"episode.json")
            dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists(): write(dest,obj)
    return root
def init(root,demo):
    return initialize(root,demo)
def new_project(workspace,pid,title):
    if not safe(pid): raise ValueError("Invalid project ID")
    workspace=external_root(workspace)
    if any((ancestor/"project.json").exists() for ancestor in (workspace,*workspace.parents)): raise ValueError("Workspace cannot be inside an existing project")
    root=contained(workspace,pathlib.Path("projects")/pid)
    if root.exists(): raise ValueError("Project already exists; choose another ID or open it explicitly")
    return initialize(root,False,pid,title)
def new_episode(root,eid,title=None):
    root=external_root(root)
    m=manifest(root)
    if not m: raise ValueError("New episode requires a project.json; legacy projects can still compile as before")
    if not safe(eid): raise ValueError("Invalid episode ID")
    dest=contained(root,pathlib.Path("episodes")/eid)
    if dest.exists() or contained(root,pathlib.Path("episodes")/(eid+".json")).exists():
        raise ValueError("Episode already exists")
    dest.mkdir(parents=True)
    for name in ("script","storyboard","keyframes","takes","audio","edits","review"):
        (dest/name).mkdir()
    write(dest/"episode.json",{"id":eid,"title":title or eid,"project_uid":m["project_uid"],"scenes":[]})
    return dest
def list_projects(workspace):
    workspace=external_root(workspace)
    results=[]
    base=contained(workspace,pathlib.Path("projects"))
    if base.is_dir():
        for p in sorted(base.iterdir()):
            if p.is_symlink() or not p.is_dir(): continue
            m=manifest(p)
            if m and m.get("id")==p.name: results.append(dict(m,path=str(p)))
    return results
def resolve_asset(root,aid):
    paths=[pathlib.Path("assets")/(aid+".json")]+[pathlib.Path(v)/(aid+".json") for v in ASSET_DIRS.values()]
    found=[]
    for path in paths:
        f=contained(root,path)
        if f.is_file(): found.append((path,read(f)))
    if not found: raise ValueError("Missing asset "+aid)
    if len(found)>1: raise ValueError("Ambiguous asset version "+aid)
    path,a=found[0]
    if path.parent!=pathlib.Path("assets") and ASSET_DIRS.get(a.get("type"))!=str(path.parent):
        raise ValueError("Asset stored in wrong type folder "+aid)
    return canonical(a)
def inspect(root,episode,model):
    episode=canonical(episode)
    issues=[]; compiled=[]
    def issue(code,sev,path,detail): issues.append(dict(code=code,severity=sev,path=path,detail=detail))
    def err(code,path,detail): issue(code,"ERROR",path,detail)
    def warn(code,path,detail): issue(code,"WARNING",path,detail)
    def interval(b,p,lo,hi):
        a,z=b.get("start_ms"),b.get("end_ms")
        if not (integer(a) and integer(z) and lo<=a<z<=hi):
            err("E004",p,"Invalid timed interval"); return None
        return a,z
    m=manifest(root)
    if m and episode.get("project_uid")!=m.get("project_uid"): err("E011","episode.project_uid","Episode does not belong to this project")
    if not safe(episode.get("id")): err("E010","episode.id","Invalid ID")
    scenes=episode.get("scenes")
    if not isinstance(scenes,list) or not scenes: err("E010","scenes","Nonempty scene list required"); return issues,compiled
    if model=="manual": warn("W007","model","Manual handoff: provider capabilities not verified.")
    seen=set(); previous=None; episode_cursor=0
    for i,s in enumerate(scenes):
        p=f"scenes[{i}]"; sid=s.get("id")
        if not safe(sid) or sid in seen: err("E010",p,"Invalid or duplicate scene ID")
        if isinstance(sid,str): seen.add(sid)
        dur=s.get("duration_ms"); valid_dur=integer(dur) and dur>0
        if not valid_dur: err("E004",p,"Positive integer duration required")
        offset=s.get("timeline_start_ms",episode_cursor)
        if not integer(offset) or offset<episode_cursor:
            err("E004",p,"timeline_start_ms must be an integer at or after the previous planned scene end")
            offset=episode_cursor
        if valid_dur: episode_cursor=offset+dur
        if model=="higgsfield" and (not valid_dur or not 3000<=dur<=45000): err("E007",p,"Anime Studio requires 3–45 seconds")
        if model=="higgsfield" and s.get("resolution","1080p") not in ("480p","1080p"): err("E007",p,"Unsupported resolution")
        if not isinstance(s.get("aspect_ratio"),str) or not re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*",s["aspect_ratio"]): err("E010",p,"Aspect ratio required")
        amap={}
        for alias,aid in s.get("assets",{}).items():
            if not safe(alias) or not isinstance(aid,str) or not re.fullmatch(r"[A-Za-z0-9_-]+@[1-9][0-9]*",aid):
                err("E001",p,"Invalid alias or asset version"); continue
            try: a=resolve_asset(root,aid)
            except (OSError,ValueError) as e: err("E001",p,str(e)); continue
            if f"{a.get('id')}@{a.get('revision')}"!=aid or a.get("approved") is not True or a.get("type") not in TYPES:
                err("E001",p,f"Unapproved or invalid asset {aid}"); continue
            amap[alias]=a
        if not any(a["type"]=="character" for a in amap.values()): err("E001",p,"Character asset required")
        for alias,patch in s.get("overrides",{}).items():
            a=amap.get(alias)
            if not a: err("E001",p,f"Unknown override alias {alias}"); continue
            for k,val in patch.items():
                if k in a.get("lock_paths",[]) and val!=a.get("attributes",{}).get(k): err("E002",p,f"Locked {alias}.{k} differs")
        refs=[]; ref_seen=set()
        for r in s.get("references",[]):
            alias,rid=r.get("asset"),r.get("id"); a=amap.get(alias,{})
            if (alias,rid) in ref_seen: err("E009",p,f"Duplicate reference {alias}/{rid}"); continue
            ref_seen.add((alias,rid))
            candidates=[x for x in a.get("references",[]) if x.get("id")==rid]
            if len(candidates)!=1: err("E009",p,f"Unknown/ambiguous reference {alias}/{rid}"); continue
            ref=candidates[0]
            if ref.get("role") not in ROLES: err("E009",p,"Unknown reference role"); continue
            if ref["role"]=="identity" and a.get("type")!="character": err("E009",p,"Identity reference must belong to character")
            try:
                file=contained(root,pathlib.Path(ref["file"]))
                data=file.read_bytes()
                if hashlib.sha256(data).hexdigest()!=ref.get("sha256"): raise ValueError("Hash mismatch")
                if not image_kind(data): raise ValueError("Unsupported or malformed image container; use PNG, JPEG, GIF or WebP")
            except (OSError,ValueError,KeyError) as e: err("E009",p,f"Reference file invalid: {rid}: {e}"); continue
            refs.append(dict(ref,asset=alias,asset_version=s["assets"][alias]))
        if not refs: warn("W001",p,"No image references; visual identity not verified.")
        else: warn("W005",p,"Image container and integrity checked; pixels and visual content not verified.")
        if model=="higgsfield" and len([r for r in refs if r["role"] not in ("start_frame","end_frame")])>10: err("E007",p,"More than 10 reference images")
        if model=="higgsfield" and any(r["role"] in ("start_frame","end_frame") for r in refs): warn("W007",p,"Verify start/end frame compatibility in actual provider.")
        shots=s.get("shots",[]); mode=s.get("cut_mode")
        if mode not in ("one_take","multi_cut"): err("E003",p,"Unknown cut_mode")
        if mode=="one_take" and len(shots)!=1: err("E003",p,"One take requires exactly one shot")
        if mode=="multi_cut" and len(shots)<2: err("E003",p,"Multi-cut requires at least two shots")
        if not shots: err("E004",p,"No shots")
        storyboard_mode=s.get("storyboard_mode","locked")
        if storyboard_mode not in ("locked","adaptive","new"):
            err("E003",p,"Unknown storyboard_mode; expected locked, adaptive or new")
        if storyboard_mode=="locked":
            for a in amap.values():
                if a["type"]!="storyboard": continue
                at=a.get("attributes",{})
                if at.get("cut_mode",mode)!=mode: err("E003",p,"Storyboard cut mode conflict")
                target=at.get("shots")
                if target is not None:
                    if len(target)!=len(shots): err("E003",p,"Locked shot count conflict")
                    for j,(t,sh) in enumerate(zip(target,shots)):
                        for k,v in t.items():
                            if k in {"framing","angle","movement","start_ms","end_ms","direction"} and sh.get(k)!=v: err("E003",p,f"Locked shot {j} {k} conflict")
        dialogue={}; used=set()
        for d in s.get("dialogue",[]):
            did=d.get("id")
            if not safe(did) or did in dialogue or not isinstance(d.get("text"),str) or not d["text"]: err("E008",p,"Invalid or duplicate dialogue"); continue
            dialogue[did]=d
            if amap.get(d.get("speaker"),{}).get("type")!="character": err("E005",p,"Dialogue speaker not registered")
        cursor=0
        for j,sh in enumerate(shots):
            q=f"{p}.shots[{j}]"; bounds=interval(sh,q,0,dur if valid_dur else 0)
            if bounds:
                if bounds[0]!=cursor: err("E004",q,"Shot gap or overlap")
                cursor=bounds[1]
            for field in ("framing","angle","movement"):
                if not isinstance(sh.get(field),str) or not sh[field].strip(): err("E010",q,f"Missing {field}")
            for k,b in enumerate(sh.get("beats",[])):
                z=f"{q}.beats[{k}]"
                if bounds: interval(b,z,*bounds)
                if amap.get(b.get("actor"),{}).get("type")!="character": err("E005",z,"Actor not registered")
                action=b.get("action")
                if action is None or (isinstance(action,str) and not action.strip()):
                    warn("W009",z+".action","No explicit action; confirm whether dialogue-only, performance-only or stillness is intended.")
                elif not isinstance(action,str):
                    err("E010",z+".action","Action must be a string when supplied")
                did=b.get("dialogue")
                if did is not None:
                    if did not in dialogue or did in used: err("E008",z,"Unknown or repeated dialogue")
                    else:
                        used.add(did)
                        if dialogue[did]["speaker"]!=b.get("actor"): err("E005",z,"Actor and speaker differ")
        if valid_dur and cursor!=dur: err("E004",p,"Final shot end != duration")
        if set(dialogue)!=used: err("E008",p,"Unused dialogue")
        for alias,a in amap.items():
            if a["type"]=="style" and a.get("attributes",{}).get("aspect_ratio",s.get("aspect_ratio"))!=s.get("aspect_ratio"): err("E002",p,"Fixed style aspect ratio conflict")
        state=s.get("state_in",{})
        if previous is not None and s.get("transition")!="discontinuous":
            for k,v in previous.items():
                if k in state and state[k]!=v: err("E006",p,f"Continuity mismatch: {k}")
                elif k not in state: warn("W005",p,f"Incoming state unknown: {k}")
        previous=s.get("state_out",{})
        if not isinstance(s.get("audio",{}),dict):
            err("E010",p+".audio","Audio must be an object")
        storyboard.validate(s,amap,refs,model,p,err,warn)
        # Planning-only anime context. Include registered design sheets even if
        # not selected for upload, so re-labeling identical bytes cannot open a clip.
        design_hashes={r.get("sha256") for a in amap.values() for r in a.get("references",[]) if r.get("role") in anime_continuity.SHEET_ROLES}
        context=anime_continuity.resolve(s,amap,refs,offset,p,err,warn,design_hashes)
        pack=dict(scene=s,assets=amap,references=refs,dialogue=dialogue)
        if context is not None: pack["anime_continuity"]=context
        compiled.append(pack)
    # Across anime clips, reuse the same fixed stage text for the same
    # location revision, even if entered just once in scene direction.
    fixed={}; sheet_hashes=set()
    for pack in compiled:
        for asset in pack["assets"].values():
            sheet_hashes.update(r.get("sha256") for r in asset.get("references",[]) if r.get("role") in anime_continuity.SHEET_ROLES)
    for i,pack in enumerate(compiled):
        ctx=pack.get("anime_continuity")
        if ctx is None: continue
        locations=[pack["scene"]["assets"][k] for k,a in pack["assets"].items() if a["type"]=="location"]
        layout=ctx["stage_layout"]
        if len(locations)==1 and layout:
            aid=locations[0]
            if aid in fixed and fixed[aid]["text"]!=layout["text"]:
                err("E002",f"scenes[{i}]","Conflicting stage layout for the same location revision")
            else: fixed[aid]={"asset_version":aid,"text":layout["text"]}
    for i,pack in enumerate(compiled):
        ctx=pack.get("anime_continuity")
        if ctx is None: continue
        locations=[pack["scene"]["assets"][k] for k,a in pack["assets"].items() if a["type"]=="location"]
        if len(locations)==1 and locations[0] in fixed:
            ctx["stage_layout"]=fixed[locations[0]]
        own={r.get("sha256") for a in pack["assets"].values() for r in a.get("references",[]) if r.get("role") in anime_continuity.SHEET_ROLES}
        if any(r["role"]=="start_frame" and r["sha256"] in sheet_hashes-own for r in pack["references"]):
            err("E009",f"scenes[{i}]","A model/cast sheet registered in another episode scene cannot open this clip")
    return issues,compiled
def prompt(pack, model="manual"):
    pack=canonical(pack)
    s=pack["scene"]
    if model in storyboard.COMMON_MODELS or any(k in s for k in ("direction","anime")) or any("direction" in sh or any("performance" in b for b in sh.get("beats",[])) for sh in s["shots"]):
        return storyboard.render(pack,model)
    s=pack["scene"]; a=pack["assets"]; d=pack["dialogue"]; refs=pack["references"]
    lines=[f"FORMAT: {s['aspect_ratio']}, {s['duration_ms']/1000:g} seconds. "+("One uninterrupted shot; no cuts." if s["cut_mode"]=="one_take" else "Follow the stated cuts."),"ASSET BINDINGS:"]
    for alias,obj in a.items():
        attrs=anime_continuity.prompt_attributes(obj,s.get("overrides",{}).get(alias,{}))
        lines.append(f"{alias} ({obj['type']}, {obj['id']}@{obj['revision']}): "+json.dumps(attrs,ensure_ascii=False,sort_keys=True))
        if anime_continuity.prompt_locks(obj): lines.append("Preserve "+alias+" properties: "+", ".join(anime_continuity.prompt_locks(obj))+".")
    if refs:
        lines.append("REFERENCE BINDINGS:")
        for i,r in enumerate(refs,1): lines.append(f"Image {i}: {r['asset']} — {r['role']} only.")
    lines.append("Do not copy identities from style-only or composition references. Keep characters distinct.")
    lines.append("START STATE: "+json.dumps(s.get("state_in",{}),ensure_ascii=False))
    lines.append("TIMELINE:")
    for sh in s["shots"]:
        lines.append(f"{sh['start_ms']/1000:g}–{sh['end_ms']/1000:g}s: {sh['framing']}; {sh['angle']}; camera {sh['movement']}.")
        for b in sh.get("beats",[]):
            line=f"  {b['start_ms']/1000:g}–{b['end_ms']/1000:g}s: {b['actor']}"
            action=b.get("action")
            if isinstance(action,str) and action.strip(): line+=": "+action
            if b.get("dialogue"): line+=" Dialogue (verbatim): "+d[b["dialogue"]]["text"]
            lines.append(line)
    lines.append("END STATE: "+json.dumps(s.get("state_out",{}),ensure_ascii=False))
    lines.append("AUDIO: "+json.dumps(s.get("audio",{}),ensure_ascii=False))
    return "\n".join(lines)+"\n"
def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest="cmd",required=True)
    x=sub.add_parser("init"); x.add_argument("project",type=pathlib.Path); x.add_argument("--demo",action="store_true")
    x=sub.add_parser("new-project"); x.add_argument("workspace",type=pathlib.Path); x.add_argument("id"); x.add_argument("--title")
    x=sub.add_parser("new-episode"); x.add_argument("project",type=pathlib.Path); x.add_argument("id"); x.add_argument("--title")
    x=sub.add_parser("list-projects"); x.add_argument("workspace",type=pathlib.Path)
    for cmd in ("check","compile"):
        x=sub.add_parser(cmd); x.add_argument("project",type=pathlib.Path); x.add_argument("episode",type=pathlib.Path); x.add_argument("--model",choices=storyboard.MODELS,default="manual")
    args=p.parse_args()
    try:
        if args.cmd=="new-project": print(new_project(args.workspace,args.id,args.title)); return 0
        if args.cmd=="list-projects": print(dump(list_projects(args.workspace))); return 0
        root=external_root(args.project)
        if args.cmd=="new-episode": print(new_episode(root,args.id,args.title)); return 0
        if args.cmd=="init": init(root,args.demo); print(root); return 0
        episode=read(contained(root,args.episode)); issues,packs=inspect(root,episode,args.model)
        if any(x["severity"]=="ERROR" for x in issues):
            print(dump(issues)); return 2
        # Both commands preflight the same render path for every scene before
        # creating any run directory. Content keys cover every written output.
        prepared=[]
        for pack in packs:
            request=dict(compiler_version=VERSION,model=args.model,episode=episode["id"],project_uid=episode.get("project_uid"),**pack)
            payload=dict(request=request,validation=issues,storyboard=storyboard.board(pack,args.model),prompt=prompt(pack,args.model),references=pack["references"])
            if "anime_continuity" in pack:
                payload["dialogue_guide"]=anime_continuity.dialogue_guide(pack)
                payload["dialogue_guide_md"]=anime_continuity.markdown(payload["dialogue_guide"])
            run=contained(root,pathlib.Path("runs")/episode["id"]/pack["scene"]["id"]/key(payload)[:24])
            prepared.append((run,payload))
        print(dump(issues))
        if args.cmd=="compile":
            for run,payload in prepared:
                run.mkdir(parents=True,exist_ok=True)
                (run/"prompt.txt").write_text(payload["prompt"],encoding="utf-8")
                for name in ("storyboard","references","request","validation"): write(run/(name+".json"),payload[name])
                if "dialogue_guide" in payload:
                    write(run/"dialogue_guide.json",payload["dialogue_guide"])
                    (run/"dialogue_guide.md").write_text(payload["dialogue_guide_md"],encoding="utf-8")
                print(f"Compiled: {run}")
        return 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError) as e:
        print(dump([dict(code="E010",severity="ERROR",detail=str(e))])); return 2
if __name__=="__main__": sys.exit(main())
