"""Shared, offline direction layer. No generation or provider API calls."""
import json
import re

MODELS = ("manual", "higgsfield", "seedance-2.0", "seedance-2.5", "muse-video-2")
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
ANIME_FIELDS = {"art_style", "motion_style", "linework", "shading", "compositing", "effects"}

def validate_fields(obj, allowed, path, err):
    if not isinstance(obj, dict):
        err("E012", path, "Expected an object")
        return {}
    for k, v in obj.items():
        if k not in allowed or not isinstance(v, str) or not v.strip():
            err("E012", path, f"Unknown or empty direction field: {k}")
    return obj

def validate(scene, assets, refs, model, path, err, warn):
    direction = validate_fields(scene.get("direction", {}), SCENE_FIELDS, path+".direction", err)
    medium = direction.get("medium")
    if medium is not None and medium not in ("live_action", "anime"):
        err("E012", path, "medium must be live_action or anime")
    if direction.get("timing") not in (None, "ordered", "timed"):
        err("E012", path, "timing must be ordered or timed")
    for alias, asset in assets.items():
        if medium and asset["type"] == "style":
            declared = scene.get("overrides", {}).get(alias, {}).get("medium", asset.get("attributes", {}).get("medium"))
            if declared in ("live_action", "anime") and declared != medium:
                err("E012", path, f"Scene medium conflicts with style {alias}")
    anime = validate_fields(scene.get("anime", {}), ANIME_FIELDS, path+".anime", err)
    if anime and medium != "anime":
        err("E012", path, "Anime direction requires medium=anime")
    if medium == "anime" and not anime.get("motion_style"):
        warn("W008", path, "Specify animation motion style separately from visual style")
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
            if re.search(r"\b(?:locked|static|fixed)\b", movement, re.I) and re.search(r"\b(?:pan|tilt|dolly|zoom|track|push|pull|orbit)\w*\b", movement, re.I):
                err("E012", q, "Static camera conflicts with moving camera")
            elif len(re.findall(r"\b(?:pan|tilt|dolly|zoom|track|push|pull|orbit)\w*\b", movement, re.I)) > 1:
                warn("W008", q, "Multiple camera motions; prefer one primary motion per shot")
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
    # Seedance UI @ syntax differs from BytePlus API syntax. This is UI handoff.
    return f"@Image{index}" if model in COMMON_MODELS else f"Image {index}"

def board(pack, model):
    """Editable planning record; exact times remain even with ordered prompt output."""
    s = pack["scene"]
    return {"scene_id": s["id"], "duration_ms": s["duration_ms"], "aspect_ratio": s["aspect_ratio"],
            "cut_mode": s["cut_mode"], "direction": s.get("direction", {}), "anime": s.get("anime", {}),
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
    medium = {"anime": "anime", "live_action": "live-action"}.get(direction.get("medium"), "video")
    lines = [f"Create a {s['duration_ms']/1000:g}-second {medium} scene in {s['aspect_ratio']} format.",
             "One continuous shot, no cuts." if s["cut_mode"] == "one_take" else "Follow the shot order and transitions."]
    lines += details(direction, ("intent", "environment", "lighting", "visual_style"))
    for alias, obj in assets.items():
        if obj["type"] in ("storyboard", "script"):
            continue
        attrs = dict(obj.get("attributes", {}), **s.get("overrides", {}).get(alias, {}))
        if attrs:
            lines.append(f"{alias} ({obj['type']}): " + "; ".join(f"{k}: {value(v)}" for k,v in sorted(attrs.items())) + ".")
        if obj.get("lock_paths"):
            lines.append(f"Preserve {alias}'s " + ", ".join(obj["lock_paths"]) + ".")
    if b["references"]:
        lines.append("References:")
        for r in b["references"]:
            lines.append(f"Use {r['label']} for {r['asset']}: {r['purpose']}.")
        lines.append("Keep identities distinct; style and composition references do not define identity.")
    if b["anime"]:
        lines += details(b["anime"], ("art_style", "motion_style", "linework", "shading", "compositing", "effects"))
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
            lines.append(prefix + f"{beat['actor']}: {beat.get('action','')}.")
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
