"""Anime-only planning extension; no rendering, synthesis or provider calls."""
PERFORMANCE_FIELDS=("voice_register","speech_style","acting_notes")
SHEET_ROLES={"model_sheet","cast_sheet"}

def nonempty(value):
    return isinstance(value,str) and bool(value.strip())

def enabled(scene):
    return isinstance(scene.get("direction"),dict) and scene["direction"].get("medium")=="anime"

def reserved(asset):
    return {"performance"} if asset["type"]=="character" else {"stage_layout"} if asset["type"]=="location" else set()

def prompt_attributes(asset,patch):
    attrs=dict(asset.get("attributes",{}),**patch)
    return {k:v for k,v in attrs.items() if k not in reserved(asset)}

def prompt_locks(asset):
    return [k for k in asset.get("lock_paths",[]) if k not in reserved(asset)]

def resolve(scene,assets,refs,start_ms,path,err,warn,design_hashes=()):
    """Validate the optional anime-only data; preserve strings verbatim."""
    direction=scene.get("direction",{})
    if not isinstance(direction,dict): direction={}
    anime=enabled(scene)
    sheets=[r for r in refs if r["role"] in SHEET_ROLES]
    if not anime:
        if "stage_layout" in direction or "timeline_start_ms" in scene or sheets:
            err("E012",path,"Anime-only stage layout, timeline offset or model/cast sheet requires medium=anime")
        return None
    cast={}; layouts=[]
    for alias,asset in assets.items():
        attrs=asset.get("attributes",{}); patch=scene.get("overrides",{}).get(alias,{})
        for field in reserved(asset):
            if field in patch and patch[field]!=attrs.get(field):
                err("E002",path,f"Canonical anime {alias}.{field} differs; register an approved revision")
        if asset["type"]=="character" and "performance" in attrs:
            v=attrs["performance"]
            if not isinstance(v,dict) or any(k not in PERFORMANCE_FIELDS or not nonempty(x) for k,x in v.items()):
                err("E012",path,f"Invalid canonical performance for {alias}")
            elif v:
                cast[alias]={"asset_version":scene["assets"][alias],"performance":v}
        if asset["type"]=="location" and "stage_layout" in attrs:
            v=attrs["stage_layout"]
            if not nonempty(v): err("E012",path,f"Invalid canonical stage_layout for {alias}")
            else: layouts.append({"asset_version":scene["assets"][alias],"text":v})
    explicit=direction.get("stage_layout")
    if "stage_layout" in direction and not nonempty(explicit):
        err("E012",path,"stage_layout must be a nonempty string")
    texts={v["text"] for v in layouts}
    if len(texts)>1: err("E012",path,"Multiple conflicting canonical stage layouts; split locations into scenes")
    if layouts and nonempty(explicit) and explicit not in texts:
        err("E002",path,"Scene stage_layout conflicts with canonical location revision")
    layout=layouts[0] if layouts else {"text":explicit} if nonempty(explicit) else None
    for r in sheets:
        if r["role"]=="model_sheet" and assets[r["asset"]]["type"]!="character":
            err("E009",path,"model_sheet must belong to a character")
    hashes=set(design_hashes)|{r["sha256"] for r in sheets}
    if any(r["role"]=="start_frame" and r["sha256"] in hashes for r in refs):
        err("E009",path,"A registered model/cast sheet cannot also be the opening frame")
    if sheets:
        warn("W010",path,"Model/cast sheets are design references only; verify actual start-frame content before handoff")
    return {"planned_episode_start_ms":start_ms,"cast":cast,"stage_layout":layout}

def clock(ms):
    h,rest=divmod(ms,3600000); m,rest=divmod(rest,60000); s,ms=divmod(rest,1000)
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"

def dialogue_guide(pack):
    context=pack["anime_continuity"]; scene=pack["scene"]; offset=context["planned_episode_start_ms"]
    rows=[]
    for i,shot in enumerate(scene["shots"],1):
        for beat in sorted(shot.get("beats",[]),key=lambda b:b["start_ms"]):
            if not beat.get("dialogue"): continue
            d=pack["dialogue"][beat["dialogue"]]; actor=d["speaker"]; a,z=beat["start_ms"],beat["end_ms"]
            rows.append({"shot":shot.get("id",str(i)),"dialogue_id":d["id"],"speaker":actor,"text":d["text"],
                         "clip_start_ms":a,"clip_end_ms":z,"episode_start_ms":offset+a,"episode_end_ms":offset+z,
                         "canonical_performance":context["cast"].get(actor,{}).get("performance",{}),
                         "delivery":beat.get("performance",{}).get("delivery")})
    return {"scene_id":scene["id"],"clock":"planned_episode_not_final_edit","episode_offset_ms":offset,
            "duration_ms":scene["duration_ms"],"cast":context["cast"],"lines":rows}

def markdown(guide):
    def cell(x):
        return str(x).replace("\\","\\\\").replace("|","\\|").replace("\r","\\r").replace("\n","\\n")
    lines=["# Dialogue guide — "+guide["scene_id"],"",
           "Planned episode clock, not final edit timing. Exact dialogue is retained in dialogue_guide.json.","",
           "| Clip time | Planned episode time | Speaker | Dialogue | Canonical voice / speech / acting | Beat delivery |",
           "|---|---|---|---|---|---|"]
    for r in guide["lines"]:
        perf=r["canonical_performance"]
        columns=[clock(r["clip_start_ms"])+"–"+clock(r["clip_end_ms"]),clock(r["episode_start_ms"])+"–"+clock(r["episode_end_ms"]),
                 r["speaker"],r["text"],"; ".join(k+": "+perf[k] for k in PERFORMANCE_FIELDS if k in perf),r["delivery"] or ""]
        lines.append("| "+" | ".join(cell(x) for x in columns)+" |")
    return "\n".join(lines)+"\n"
