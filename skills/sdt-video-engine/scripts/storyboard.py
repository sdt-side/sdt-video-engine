"""Shared, offline direction layer. No generation or provider API calls."""
import json
import re

MODELS = ("manual", "higgsfield", "seedance-2.5", "muse-video-2")
COMMON_MODELS = MODELS[2:]
ROLES = {
    "identity": "character identity only, not the opening frame", "outfit": "clothing only",
    "style": "visual style only", "location_geometry": "location and spatial layout only",
    "prop": "prop appearance only", "composition": "framing and composition only",
    "color_lighting": "color and lighting only", "start_frame": "opening frame",
    "end_frame": "closing frame", "continuity_frame": "continuity reference only, not necessarily the opening frame",
    "storyboard": "shot order and staging only, not the character design or a final composite",
    "motion": "pose and implied movement only, not identity or visual style",
}
SCENE_FIELDS = {"medium", "intent", "environment", "lighting", "visual_style", "continuity", "constraints", "timing"}
SHOT_FIELDS = {"composition", "blocking", "focus", "lighting", "transition", "sound"}
BEAT_FIELDS = {"expression", "gaze", "pose", "delivery"}
# Compatibility boundary only: the independent Anime Engine owns these fields.
RETIRED_ROLES = {"model_sheet", "cast_sheet", "model_front", "model_profile", "model_back", "model_three_quarter", "expression_sheet", "mouth_sheet", "palette_sheet"}

def _legacy_fields(asset):
    # v0.6.0 kept these out of live-action prompts. Preserve that behavior
    # for existing mixed asset libraries instead of leaking stale metadata.
    return {"performance"} if asset["type"]=="character" else {"stage_layout"} if asset["type"]=="location" else set()

def prompt_attributes(asset,patch):
    attrs=dict(asset.get("attributes",{}),**patch)
    return {k:v for k,v in attrs.items() if k not in _legacy_fields(asset)}

def prompt_locks(asset):
    return [k for k in asset.get("lock_paths",[]) if k not in _legacy_fields(asset)]

def validate_fields(obj, allowed, path, err):
    if not isinstance(obj, dict):
        err("E012", path, "Expected an object")
        return {}
    for k, v in obj.items():
        if k not in allowed or not isinstance(v, str) or not v.strip():
            err("E012", path, f"Unknown or empty direction field: {k}")
    return obj

# Check camera instructions by phase, not by co-occurrence anywhere in a shot.
_MOTION = r"(?:pan(?:s|ning)?|tilt(?:s|ing)?|dolly(?:ing)?|zoom(?:s|ing)?|track(?:s|ing)?|push(?:es|ing)?|pull(?:s|ing)?|orbit(?:s|ing)?)"
_STATIC = r"\b(?:locked(?:[- ]off)?|static|fixed|stationary)\b(?!\s+(?:focus|focal length|lens|(?:camera )?position|subject|background|exposure|shutter|aperture|white balance))"
_PHASES = re.compile(r"\b(?:then|followed by|before|after|until|later|subsequently|next)\b|その後|続いて",re.I)

def camera_issues(movement, path, err, warn):
    for phase in _PHASES.split(movement):
        # A negated movement is not a movement. Remove coordinated negatives too.
        phase = re.sub(r"\b(?:no|without|never|not|do not)\s+(?:any\s+)?"+_MOTION+r"(?:\s+(?:or|and)\s+"+_MOTION+r")*", "", phase, flags=re.I)
        motions=re.findall(r"\b"+_MOTION+r"\b",phase,re.I)
        if motions and re.search(_STATIC,phase,re.I):
            err("E012",path,"Static camera conflicts with moving camera in the same phase")
        elif len(motions)>1:
            warn("W008",path,"Multiple camera motions in one phase; prefer one primary motion")

_MUSIC_TERM=r"(?:background music|background score|musical score|bgm|music|score)"
def music_ban(text):
    """Return a conservative scope for an explicit no-music instruction."""
    if not isinstance(text,str): return None
    text=text.casefold()
    scopes=[]
    for m in re.finditer(r"\b(?:no|without|omit|disable)\s+(?:(?:subtitles?|captions?|added text|sound effects?|dialogue)\s+(?:or|and)\s+)*"+r"("+_MUSIC_TERM+r")\b",text):
        scopes.append("all" if m.group(1)=="music" else "background")
    if re.search(r"\bmusic[- ]free\b|(?<!背景)音楽\s*(?:なし|無し|不要|禁止)|(?<!背景)音楽を入れない",text): scopes.append("all")
    if re.search(r"(?:bgm|背景音楽)\s*(?:なし|無し|不要|禁止|オフ)|(?:bgm|背景音楽)を入れない",text): scopes.append("background")
    return "all" if "all" in scopes else "background" if scopes else None

def music_setting(value):
    """Return off, diegetic, on, or unknown; never infer a song from prose."""
    if value is None or value is False: return "off"
    if value is True: return "on"
    if isinstance(value,dict):
        if value.get("enabled") is False: return "off"
        if value.get("enabled") is True: return "on"
        return music_setting(value["description"]) if "description" in value else "unknown"
    if not isinstance(value,str): return "unknown"
    text=value.strip().casefold()
    if not text or text in ("none","off","disabled","silent","なし","無し","不要") or music_ban(text): return "off"
    if re.search(r"\b(?:only diegetic|diegetic only|diegetic music only|in-world music only|on-screen music only)\b",text): return "diegetic"
    return "on"

def validate_music(scene, direction, path, err):
    audio=scene.get("audio",{})
    if not isinstance(audio,dict): return  # schema error emitted by the core
    scope=music_ban(direction.get("constraints"))
    settings={k:music_setting(v) for k,v in audio.items() if k.casefold().replace(" ","_") in ("music","bgm","background_music","score")}
    for k,setting in settings.items():
        if (scope=="all" and setting in ("on","diegetic")) or (scope=="background" and setting=="on"):
            err("E012",path+".audio",f"Music constraint conflicts with audio.{k}")
    if "off" in settings.values() and "on" in settings.values():
        err("E012",path+".audio","Conflicting music settings")

def validate(scene, assets, refs, model, path, err, warn):
    direction = validate_fields(scene.get("direction", {}), SCENE_FIELDS, path+".direction", err)
    medium = direction.get("medium")
    if medium == "anime" or ("anime" in scene and scene["anime"] != {}):
        err("E012", path, "Animation projects belong to SDT Anime Engine; migrate a copy of the source plan, not the compiled run")
    elif medium not in (None,"live_action"):
        err("E012", path, "medium must be live_action")
    if "timeline_start_ms" in scene or "stage_layout" in direction:
        err("E012", path, "Anime continuity extension moved to SDT Anime Engine")
    if direction.get("timing") not in (None, "ordered", "timed"):
        err("E012", path, "timing must be ordered or timed")
    for alias, asset in assets.items():
        attrs=asset.get("attributes",{})
        patch=scene.get("overrides",{}).get(alias,{})
        declared=patch.get("medium",attrs.get("medium"))
        if declared == "anime" or "anime_design" in attrs or "anime_design" in patch:
            err("E012", path, f"Anime asset {alias} belongs to SDT Anime Engine")
        if _legacy_fields(asset) & (set(attrs)|set(patch)):
            warn("W010",path,f"Unused former anime continuity metadata on {alias}; excluded from live-action prompts")
    validate_music(scene,direction,path,err)
    for role in ("start_frame", "end_frame"):
        if sum(r["role"] == role for r in refs) > 1:
            err("E009", path, f"Multiple {role} references")
    shot_ids = set()
    for j, shot in enumerate(scene.get("shots", [])):
        q = f"{path}.shots[{j}]"
        sid = shot.get("id")
        if sid is not None:
            if not isinstance(sid, str) or not sid.strip() or sid in shot_ids:
                err("E012", q, "Invalid or duplicate shot ID")
            else:
                shot_ids.add(sid)
        sd = validate_fields(shot.get("direction", {}), SHOT_FIELDS, q+".direction", err)
        if scene.get("cut_mode") == "one_take" and sd.get("transition") not in (None, "continuous"):
            err("E012", q, "A one-take shot cannot specify a cut/transition")
        if j == 0 and sd.get("transition") not in (None, "continuous"):
            err("E012", q, "The first shot cannot transition from another shot in this scene")
        movement = shot.get("movement", "")
        if isinstance(movement, str):
            camera_issues(movement,q,err,warn)
        if shot.get("end_ms", 0) and isinstance(shot.get("end_ms"), int) and isinstance(shot.get("start_ms"), int) and shot["end_ms"]-shot["start_ms"] < 1000:
            warn("W008", q, "Sub-second shot; verify pacing in rendered footage")
        for k, beat in enumerate(shot.get("beats", [])):
            validate_fields(beat.get("performance", {}), BEAT_FIELDS, f"{q}.beats[{k}].performance", err)
    if model in COMMON_MODELS:
        warn("W007", path, "Offline prompt handoff; verify current service settings and reference compatibility before submission.")
    if model == "muse-video-2":
        duration = scene.get("duration_ms")
        if type(duration) is int and (not 4000 <= duration <= 30000 or duration % 1000):
            err("E007", path, "Muse Video 2 API requires 4–30 whole seconds")
        if scene.get("resolution", "720p") != "720p":
            err("E007", path, "Muse Video 2 supports 720p")
        if scene.get("aspect_ratio") not in ("16:9", "9:16", "4:3", "3:4", "1:1", "21:9"):
            err("E007", path, "Unsupported Muse Video 2 aspect ratio")
        if len(refs) > 20:
            err("E007", path, "Muse Video 2 supports up to 20 image references")
    if model == "seedance-2.5":
        if len(refs) > 30:
            err("E007", path, "Seedance 2.5 guide permits up to 30 image references")
        duration = scene.get("duration_ms")
        if type(duration) is int and duration > 30000:
            err("E007", path, "Standard Seedance 2.5 generation is up to 30 seconds; extension is not implemented")

def tag(model, index):
    if model not in MODELS: raise ValueError(f"Unsupported model: {model}")
    # Seedance UI @ syntax differs from BytePlus API syntax. This is UI handoff.
    return f"@Image{index}" if model in COMMON_MODELS else f"Image {index}"

def board(pack, model):
    """Editable planning record; exact times remain even with ordered prompt output."""
    if model not in MODELS: raise ValueError(f"Unsupported model: {model}")
    s = pack["scene"]
    return {"scene_id": s["id"], "duration_ms": s["duration_ms"], "aspect_ratio": s["aspect_ratio"],
            "cut_mode": s["cut_mode"], "direction": s.get("direction", {}),
            "state_in": s.get("state_in", {}), "state_out": s.get("state_out", {}),
            "references": [dict(r, label=tag(model, i), purpose=ROLES[r["role"]]) for i, r in enumerate(pack["references"], 1)],
            "shots": s["shots"], "dialogue": s.get("dialogue", []), "audio": s.get("audio", {})}


def value(v):
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, sort_keys=True)

def details(obj, keys):
    return [f"{k.replace('_', ' ').capitalize()}: {value(obj[k])}." for k in keys if k in obj]

def render(pack, model):
    s, assets, dialogue = pack["scene"], pack["assets"], pack["dialogue"]
    b = board(pack, model)
    direction = b["direction"]
    medium = "live-action" if direction.get("medium") == "live_action" else "video"
    lines = [f"Create a {s['duration_ms']/1000:g}-second {medium} scene in {s['aspect_ratio']} format.",
             "One continuous shot, no cuts." if s["cut_mode"] == "one_take" else "Follow the shot order and transitions."]
    lines += details(direction, ("intent", "environment", "lighting", "visual_style"))
    for alias, obj in assets.items():
        if obj["type"] in ("storyboard", "script"):
            continue
        attrs = prompt_attributes(obj,s.get("overrides", {}).get(alias, {}))
        if attrs:
            lines.append(f"{alias} ({obj['type']}): " + "; ".join(f"{k}: {value(v)}" for k,v in sorted(attrs.items())) + ".")
        if prompt_locks(obj):
            lines.append(f"Preserve {alias}'s " + ", ".join(prompt_locks(obj)) + ".")
    if b["references"]:
        lines.append("References:")
        for r in b["references"]:
            lines.append(f"Use {r['label']} for {r['asset']}: {r['purpose']}.")
        lines.append("Keep identities distinct; style and composition references do not define identity.")
    if b["state_in"]:
        lines.append("Start state: " + "; ".join(f"{k}: {value(v)}" for k,v in b["state_in"].items()) + ".")
    timed = direction.get("timing", "timed" if model == "muse-video-2" else "ordered") == "timed"
    for i, shot in enumerate(b["shots"], 1):
        label = f"Shot {i}"
        if timed:
            label += f" ({shot['start_ms']/1000:g}–{shot['end_ms']/1000:g}s)"
        lines.append(f"{label}: {shot['framing']}, {shot['angle']}; camera {shot['movement']}.")
        sd = shot.get("direction", {})
        if i > 1:
            lines.append("Transition: " + sd.get("transition", "cut") + ".")
        lines += details(sd, ("composition", "blocking", "focus", "lighting"))
        for beat in sorted(shot.get("beats", []), key=lambda x: x["start_ms"]):
            prefix = f"{beat['start_ms']/1000:g}–{beat['end_ms']/1000:g}s: " if timed else ""
            action=beat.get("action")
            line=prefix + beat["actor"]
            if isinstance(action,str) and action.strip(): line+=": "+action
            lines.append(line+".")
            lines += details(beat.get("performance", {}), ("pose", "gaze", "expression", "delivery"))
            if beat.get("dialogue"):
                d = dialogue[beat["dialogue"]]
                lines.append(f'{d["speaker"]} says: “{d["text"]}”')
        lines += details(sd, ("sound",))
    if b["state_out"]:
        lines.append("End state: " + "; ".join(f"{k}: {value(v)}" for k,v in b["state_out"].items()) + ".")
    lines += details(direction, ("continuity", "constraints"))
    if b["audio"]:
        lines.append("Audio: " + "; ".join(f"{k}: {value(v)}" for k,v in b["audio"].items()) + ".")
    return "\n".join(lines) + "\n"
