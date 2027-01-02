import copy, pathlib, tempfile, unittest, subprocess, sys
import sdt
# Actual tiny, synthetic raster fixtures; no imaging dependency at runtime.
from base64 import b64decode
IMAGE_FIXTURES = {'PNG': 'iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGM0SpnGwMDAxMDAwMDAAAAN1gEwpPE8dQAAAABJRU5ErkJggg==', 'JPEG': '/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAACAAIDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDmqKKK908U/9k=', 'GIF': 'R0lGODdhAgACAIEAADJklgAAAAAAAAAAACwAAAAAAgACAAAIBgABCAQQEAA7', 'WEBP': 'UklGRjgAAABXRUJQVlA4ICwAAADwAQCdASoCAAIAAUAmJaACdLoB+AAETAAA/vAb3/8btxhvwXf770BvAwAAAA=='}
def image_fixture(fmt): return b64decode(IMAGE_FIXTURES[fmt])
class Test(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name)
    sdt.init(self.root,True); self.e=sdt.read(self.root/"episodes/demo/episode.json")
 def tearDown(self): self.tmp.cleanup()
 def codes(self):
    return {x["code"] for x in sdt.inspect(self.root,self.e,"higgsfield")[0] if x["severity"]=="ERROR"}
 def test_valid(self):
    self.assertEqual(self.codes(),set())
    packs=sdt.inspect(self.root,self.e,"manual")[1]
    self.assertIn("Then we look brilliant.",sdt.prompt(packs[0]))
 def test_camera(self):
    self.e["scenes"][0]["shots"][0]["movement"]="cut"; self.assertIn("E003",self.codes())
 def test_time(self):
    self.e["scenes"][0]["shots"][0]["end_ms"]=14000; self.assertIn("E004",self.codes())
 def test_identity(self):
    self.e["scenes"][0]["overrides"]={"pilot":{"identity":"different"}}; self.assertIn("E002",self.codes())
 def test_dialogue(self):
    self.e["scenes"][0]["shots"][0]["beats"][0]["dialogue"]="d2"; self.assertIn("E008",self.codes())
 def test_ref(self):
    self.e["scenes"][0]["references"]=[{"asset":"lead","id":"invalid"}]; self.assertIn("E009",self.codes())
 def test_state(self):
    s=copy.deepcopy(self.e["scenes"][0]); s["id"]="s02"; s["state_in"]["pilot"]="other"; self.e["scenes"].append(s); self.assertIn("E006",self.codes())
 def test_cli(self):
    args=[sys.executable,str(pathlib.Path(sdt.__file__)),"compile",str(self.root),"episodes/demo/episode.json"]
    self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
    paths=list((self.root/"runs").rglob("prompt.txt")); self.assertEqual(len(paths),1)
    self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
    self.assertEqual(len(list((self.root/"runs").rglob("prompt.txt"))),1)
    self.e["scenes"][0]["duration_ms"]=1; sdt.write(self.root/"episodes/demo/episode.json",self.e)
    self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)
    self.assertEqual(len(list((self.root/"runs").rglob("prompt.txt"))),1)
class ProjectTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name)
 def tearDown(self): self.tmp.cleanup()
 def test_new_project_isolation(self):
    a=sdt.new_project(self.root,"alpha","Alpha"); b=sdt.new_project(self.root,"new_story","New Story")
    self.assertNotEqual(sdt.manifest(a)["project_uid"],sdt.manifest(b)["project_uid"])
    self.assertEqual({x["id"] for x in sdt.list_projects(self.root)},{"alpha","new_story"})
    for p in (a,b):
        for rel in sdt.PROJECT_DIRS: self.assertTrue((p/rel).is_dir())
    sdt.init(a,True)
    ep=sdt.read(a/"episodes/demo/episode.json")
    codes={x["code"] for x in sdt.inspect(b,ep,"manual")[0] if x["severity"]=="ERROR"}
    self.assertIn("E011",codes); self.assertIn("E001",codes)
    self.assertFalse((b/"assets/characters/pilot@1.json").exists())
 def test_duplicate_project(self):
    sdt.new_project(self.root,"one","One")
    with self.assertRaises(ValueError): sdt.new_project(self.root,"one","Different")
 def test_episode_folders(self):
    p=sdt.new_project(self.root,"one","One"); e=sdt.new_episode(p,"ep01")
    for rel in ("script","storyboard","keyframes","takes","audio","edits","review"): self.assertTrue((e/rel).is_dir())
    self.assertEqual(sdt.read(e/"episode.json")["project_uid"],sdt.manifest(p)["project_uid"])
    with self.assertRaises(ValueError): sdt.new_episode(p,"ep01")
 def test_legacy(self):
    p=self.root/"legacy"; (p/"assets").mkdir(parents=True); (p/"episodes").mkdir()
    source=pathlib.Path(sdt.__file__).resolve().parents[1]/"assets/demo"
    import shutil
    for f in (source/"assets").glob("*.json"): shutil.copyfile(f,p/"assets"/f.name)
    shutil.copyfile(source/"episodes/demo.json",p/"episodes/demo.json")
    sdt.init(p,False)
    self.assertIsNone(sdt.manifest(p))
    self.assertFalse(any(x["severity"]=="ERROR" for x in sdt.inspect(p,sdt.read(p/"episodes/demo.json"),"manual")[0]))
 def test_cross_project_symlink(self):
    a=sdt.new_project(self.root,"one","One"); b=sdt.new_project(self.root,"two","Two")
    sdt.init(a,True); sdt.init(b,True)
    target=b/"assets/characters/pilot@1.json"; target.unlink(); target.symlink_to(a/"assets/characters/pilot@1.json")
    issues=sdt.inspect(b,sdt.read(b/"episodes/demo/episode.json"),"manual")[0]
    self.assertIn("E001",{x["code"] for x in issues})
 def test_core_protected(self):
    with self.assertRaises(ValueError): sdt.init(pathlib.Path(sdt.__file__).resolve().parents[1]/"user_project",False)
 def test_duplicate_asset(self):
    p=sdt.new_project(self.root,"one","One"); sdt.init(p,True)
    import shutil
    shutil.copyfile(p/"assets/characters/pilot@1.json",p/"assets/pilot@1.json")
    self.assertIn("E001",{x["code"] for x in sdt.inspect(p,sdt.read(p/"episodes/demo/episode.json"),"manual")[0]})
class StoryboardTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name)
    sdt.init(self.root,True); self.e=sdt.read(self.root/"episodes/demo/episode.json")
    self.scene=self.e["scenes"][0]
 def tearDown(self): self.tmp.cleanup()
 def inspect(self,model="muse-video-2"):
    return sdt.inspect(self.root,self.e,model)
 def errors(self,model="muse-video-2"):
    return {x["code"] for x in self.inspect(model)[0] if x["severity"]=="ERROR"}
 def test_common_legacy_and_timing(self):
    for model in sdt.storyboard.COMMON_MODELS:
        self.assertFalse(self.errors(model))
        pack=self.inspect(model)[1][0]
        prompt=sdt.prompt(pack,model)
        self.assertIn("One continuous shot, no cuts.",prompt)
        self.assertIn("Then we look brilliant.",prompt)
        self.assertEqual("Shot 1 (0–15s)" in prompt, model=="muse-video-2")
        self.assertEqual(sdt.storyboard.board(pack,model)["shots"][0]["end_ms"],15000)
    self.assertIn("FORMAT:",sdt.prompt(self.inspect("manual")[1][0]))
 def test_live_action_and_physical_acting(self):
    self.scene["direction"]={"medium":"live_action","timing":"ordered","lighting":"Warm lamp from the left"}
    b=self.scene["shots"][0]["beats"][0]; b["performance"]={"gaze":"toward window","expression":"eyes widen"}
    self.scene["dialogue"][0]["text"]="「星かな？」"
    self.assertFalse(self.errors())
    prompt=sdt.prompt(self.inspect()[1][0],"muse-video-2")
    for t in ("live-action scene","eyes widen","「星かな？」"):
        self.assertIn(t,prompt)
    self.assertNotIn("Shot 1 (",prompt)
 def test_live_action_anime_conflict(self):
    self.scene["direction"]={"medium":"live_action"}; self.scene["anime"]={"motion_style":"held poses"}
    self.assertIn("E012",self.errors())
 def test_camera_and_transition_conflict(self):
    self.scene["storyboard_mode"]="adaptive"
    self.scene["shots"][0]["movement"]="static pan"
    self.scene["shots"][0]["direction"]={"transition":"hard cut"}
    self.assertIn("E012",self.errors())
 def test_bad_direction_fields(self):
    self.scene["direction"]={"medium":"live_action","timing":"unknown","bad":"text"}
    self.assertIn("E012",self.errors())
 def test_model_limits(self):
    self.scene["resolution"]="1080p"
    self.assertIn("E007",self.errors())
    self.assertNotIn("E007",self.errors("seedance-2.5"))
 def test_reference_labels_and_lock(self):
    p=self.root/"assets/characters/pilot@1.json"; a=sdt.read(p)
    img=self.root/"assets/media/characters/test.png"; img.write_bytes(image_fixture("PNG"))
    a["references"]=[{"id":"face","role":"identity","file":str(img.relative_to(self.root)),"sha256":sdt.sha(img)},
                     {"id":"plan","role":"storyboard","file":str(img.relative_to(self.root)),"sha256":sdt.sha(img)}]
    sdt.write(p,a); self.scene["references"]=[{"asset":"pilot","id":"face"},{"asset":"pilot","id":"plan"}]
    self.assertFalse(self.errors())
    pack=self.inspect()[1][0]; prompt=sdt.prompt(pack,"muse-video-2")
    self.assertIn("@Image1 for pilot: character identity",prompt)
    self.assertIn("@Image2 for pilot: shot order and staging only",prompt)
    self.assertEqual(sdt.storyboard.board(pack,"muse-video-2")["references"][1]["label"],"@Image2")
    img.write_bytes(b"modified")
    self.assertIn("E009",self.errors())
 def test_multicut_and_stable_cli(self):
    self.scene["storyboard_mode"]="adaptive"; self.scene["cut_mode"]="multi_cut"
    shot=self.scene["shots"][0]; other=copy.deepcopy(shot)
    shot["end_ms"]=4000; shot["beats"]=shot["beats"][:1]
    other.update(id="sh02",start_ms=4000,framing="close-up",beats=other["beats"][1:],direction={"transition":"hard cut"})
    self.scene["shots"].append(other)
    self.assertFalse(self.errors())
    sdt.write(self.root/"episodes/demo/episode.json",self.e)
    args=[sys.executable,str(pathlib.Path(sdt.__file__)),"compile",str(self.root),"episodes/demo/episode.json","--model","seedance-2.5"]
    for _ in range(2):
        self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
    paths=list((self.root/"runs").rglob("storyboard.json")); self.assertEqual(len(paths),1)
    self.assertEqual(len(sdt.read(paths[0])["shots"]),2)
    prompt=(paths[0].parent/"prompt.txt").read_text()
    self.assertIn("Shot 2: close-up",prompt)
    self.assertIn("Transition: hard cut",prompt)
class StabilityTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name)
    sdt.init(self.root,True); self.path=self.root/"episodes/demo/episode.json"
    self.e=sdt.read(self.path)
 def tearDown(self): self.tmp.cleanup()
 def cli(self,e,command,model="muse-video-2"):
    import json
    self.path.write_text(json.dumps(e,ensure_ascii=False),encoding="utf-8")
    return subprocess.run([sys.executable,str(pathlib.Path(sdt.__file__)),command,str(self.root),"episodes/demo/episode.json","--model",model],capture_output=True,text=True)
 def test_invalid_storyboard_modes_block(self):
    for mode in ("lokced", "", None, 5, ["locked"]):
        e=copy.deepcopy(self.e); scene=e["scenes"][0]
        scene["storyboard_mode"]=mode; scene["shots"][0]["movement"]="slow pan"
        for command in ("check","compile"):
            with self.subTest(mode=mode,command=command):
                p=self.cli(e,command)
                self.assertEqual(p.returncode,2); self.assertIn("E003",p.stdout)
    self.assertFalse(list((self.root/"runs").rglob("prompt.txt")))
 def test_valid_storyboard_modes(self):
    for mode in ("locked","adaptive","new"):
        e=copy.deepcopy(self.e); e["scenes"][0]["storyboard_mode"]=mode
        self.assertEqual(self.cli(e,"check").returncode,0)
    e=copy.deepcopy(self.e); e["scenes"][0].pop("storyboard_mode")
    self.assertEqual(self.cli(e,"check").returncode,0)
    e["scenes"][0]["shots"][0]["movement"]="slow pan"
    self.assertEqual(self.cli(e,"check").returncode,2)
 def test_malformed_audio_blocks_both_commands(self):
    for value in ("invalid", [], None, 42, False):
        e=copy.deepcopy(self.e); e["scenes"][0]["audio"]=value
        for command in ("check","compile"):
            with self.subTest(value=value,command=command):
                p=self.cli(e,command)
                self.assertEqual(p.returncode,2); self.assertIn("Audio must be an object",p.stdout)
    self.assertFalse(list((self.root/"runs").rglob("prompt.txt")))
 def test_malformed_later_scene_leaves_no_run(self):
    e=copy.deepcopy(self.e); scene=copy.deepcopy(e["scenes"][0])
    scene.update(id="s02",audio="bad"); e["scenes"].append(scene)
    self.assertEqual(self.cli(e,"compile").returncode,2)
    self.assertEqual(list((self.root/"runs").iterdir()),[])
 def test_mapping_order_stable_all_profiles(self):
    def reverse(v):
        if isinstance(v,dict): return {k:reverse(x) for k,x in reversed(list(v.items()))}
        if isinstance(v,list): return [reverse(x) for x in v]
        return v
    def outputs():
        return {str(p.relative_to(self.root)):p.read_bytes() for p in (self.root/"runs").rglob("*") if p.is_file()}
    for model in sdt.storyboard.MODELS:
        e=copy.deepcopy(self.e)
        if model in sdt.storyboard.COMMON_MODELS:
            e["scenes"][0]["direction"]={"medium":"live_action","lighting":"Soft window light"}
        self.assertEqual(self.cli(e,"compile",model).returncode,0)
        first=outputs()
        self.assertEqual(self.cli(reverse(e),"compile",model).returncode,0)
        self.assertEqual(first,outputs(),model)
 def test_validation_change_gets_distinct_run(self):
    e=copy.deepcopy(self.e)
    self.assertEqual(self.cli(e,"compile").returncode,0)
    first=list((self.root/"runs/demo/s01").glob("*/validation.json"))
    self.assertEqual(len(first),1)
    saved=first[0].read_bytes()
    scene=copy.deepcopy(e["scenes"][0]); scene.update(id="s02",state_in={}); e["scenes"].append(scene)
    self.assertEqual(self.cli(e,"compile").returncode,0)
    self.assertEqual(len(list((self.root/"runs/demo/s01").glob("*/validation.json"))),2)
    self.assertEqual(first[0].read_bytes(),saved)
class MediumStabilityTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name)
    sdt.init(self.root,True); self.e=sdt.read(self.root/"episodes/demo/episode.json")
    self.scene=self.e["scenes"][0]
 def tearDown(self): self.tmp.cleanup()
 def errors(self):
    return [x for x in sdt.inspect(self.root,self.e,"muse-video-2")[0] if x["severity"]=="ERROR"]
 def test_sequential_and_negated_camera_motion(self):
    self.scene["storyboard_mode"]="adaptive"
    for movement in ("locked at first, then slow pan","static camera followed by a slow push-in","pan then locked-off","locked-off, no pan or zoom","locked focus while panning","fixed camera position, slow pan"):
        self.scene["shots"][0]["movement"]=movement
        with self.subTest(movement=movement): self.assertEqual(self.errors(),[])
 def test_simultaneous_camera_conflicts(self):
    self.scene["storyboard_mode"]="adaptive"
    for movement in ("static pan","locked camera and slow zoom","locked-off while panning"):
        self.scene["shots"][0]["movement"]=movement
        with self.subTest(movement=movement): self.assertTrue(any(x["code"]=="E012" for x in self.errors()))
 def reference(self,data):
    alias,aid=next((alias,aid) for alias,aid in self.scene["assets"].items() if sdt.resolve_asset(self.root,aid)["type"]=="character")
    p=self.root/"assets/characters"/(aid+".json"); a=sdt.read(p)
    f=self.root/"assets/media/characters/test.png"; f.write_bytes(data)
    a["references"]=[{"id":"test","role":"identity","file":str(f.relative_to(self.root)),"sha256":sdt.sha(f)}]
    sdt.write(p,a); self.scene["references"]=[{"asset":alias,"id":"test"}]
 def test_real_image_containers(self):
    for fmt in IMAGE_FIXTURES:
        self.reference(image_fixture(fmt))
        with self.subTest(fmt=fmt): self.assertEqual(self.errors(),[])
 def test_invalid_image_matching_hash(self):
    for data in (b"not an image",b"\x89PNG\r\n\x1a\n",b"\xff\xd8\xff\xd9",b"GIF89a"+b"x"*30,b"RIFF"+b"x"*4+b"WEBP"+b"x"*20,image_fixture("PNG")[:-5],image_fixture("WEBP")[:-2]):
        self.reference(data)
        with self.subTest(data=data[:15]): self.assertTrue(any(x["code"]=="E009" for x in self.errors()))
 def test_music_conflict(self):
    for constraint in ("No background music","No music","No subtitles or background music","Without BGM","BGM無し","背景音楽なし"):
        self.scene["direction"]={"constraints":constraint}
        self.scene["audio"]={"music":"Upbeat orchestral score"}
        with self.subTest(constraint=constraint): self.assertTrue(any(x["code"]=="E012" for x in self.errors()))
    self.scene["direction"]={}; self.scene["audio"]={"music":"none","bgm":"soft piano"}
    self.assertTrue(any(x["code"]=="E012" for x in self.errors()))
 def test_music_compatible(self):
    for constraint,music in (("No background music","none"),("No subtitles or background music","off"),("No BGM","diegetic music only"),("No subtitles","gentle original score"),("BGM無し",False)):
        self.scene["direction"]={"constraints":constraint}; self.scene["audio"]={"music":music,"ambience":"Train wheels"}
        with self.subTest(constraint=constraint,music=music): self.assertEqual(self.errors(),[])
    self.scene["direction"]={"constraints":"No music"}; self.scene["audio"]={"music":"diegetic music only"}
    self.assertTrue(any(x["code"]=="E012" for x in self.errors()))
 def test_cli_rejects_middle_conflicts_without_outputs(self):
    path=self.root/"episodes/demo/episode.json"
    for scenario in ("camera","image","music"):
        self.e=sdt.read(path); self.scene=self.e["scenes"][0]
        if scenario=="camera":
            self.scene["storyboard_mode"]="adaptive"; self.scene["shots"][0]["movement"]="locked pan"
        elif scenario=="image": self.reference(b"not an image")
        else:
            self.scene["direction"]={"constraints":"No BGM"}; self.scene["audio"]={"music":"Piano score"}
        temp=self.root/"episodes/demo/test.json"; sdt.write(temp,self.e)
        for command in ("check","compile"):
            p=subprocess.run([sys.executable,str(pathlib.Path(sdt.__file__)),command,str(self.root),"episodes/demo/test.json","--model","muse-video-2"],capture_output=True,text=True)
            with self.subTest(scenario=scenario,command=command): self.assertEqual(p.returncode,2)
        self.assertEqual(list((self.root/"runs").iterdir()),[])
class FinalStabilityTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name)
    sdt.init(self.root,True); self.path=self.root/"episodes/demo/episode.json"
    self.e=sdt.read(self.path)
 def tearDown(self): self.tmp.cleanup()
 def cli(self,e,command,model):
    sdt.write(self.path,e)
    return subprocess.run([sys.executable,str(pathlib.Path(sdt.__file__)),command,str(self.root),"episodes/demo/episode.json","--model",model],capture_output=True,text=True)
 def test_single_shot_multi_cut_blocks_all_profiles(self):
    s=self.e["scenes"][0]; s.update(storyboard_mode="adaptive",cut_mode="multi_cut")
    for model in sdt.storyboard.MODELS:
        for command in ("check","compile"):
            p=self.cli(self.e,command,model)
            with self.subTest(model=model,command=command):
                self.assertEqual(p.returncode,2); self.assertIn("Multi-cut requires at least two shots",p.stdout)
    self.assertEqual(list((self.root/"runs").iterdir()),[])
 def test_valid_one_take_and_multi_cut(self):
    for model in sdt.storyboard.MODELS:
        self.assertFalse(any(x["severity"]=="ERROR" for x in sdt.inspect(self.root,self.e,model)[0]))
    s=self.e["scenes"][0]; s.update(storyboard_mode="adaptive",cut_mode="multi_cut")
    first=s["shots"][0]; second=copy.deepcopy(first)
    split=first["beats"][0]["end_ms"]
    first.update(end_ms=split,beats=first["beats"][:1])
    second.update(id="sh02",start_ms=split,beats=second["beats"][1:])
    s["shots"].append(second)
    for model in sdt.storyboard.MODELS:
        self.assertEqual(self.cli(self.e,"compile",model).returncode,0,model)
 def test_missing_action_warning_preserves_dialogue(self):
    for value in ("absent",None,"","   "):
        e=copy.deepcopy(self.e); beat=e["scenes"][0]["shots"][0]["beats"][0]
        if value=="absent": beat.pop("action",None)
        else: beat["action"]=value
        original=next(d["text"] for d in e["scenes"][0]["dialogue"] if d["id"]==beat["dialogue"])
        for model in sdt.storyboard.MODELS:
            issues,packs=sdt.inspect(self.root,e,model)
            with self.subTest(value=value,model=model):
                self.assertFalse(any(x["severity"]=="ERROR" for x in issues))
                self.assertTrue(any(x["code"]=="W009" and x["severity"]=="WARNING" for x in issues))
                prompt=sdt.prompt(packs[0],model)
                self.assertIn(original,prompt); self.assertNotIn(": .",prompt); self.assertNotIn(": None",prompt)
    e=copy.deepcopy(self.e); e["scenes"][0]["shots"][0]["beats"][0].pop("action")
    for model in sdt.storyboard.MODELS:
        p=self.cli(e,"compile",model); self.assertEqual(p.returncode,0); self.assertIn("W009",p.stdout)
        run=pathlib.Path(p.stdout.split("Compiled: ")[-1].strip())
        self.assertTrue(any(x["code"]=="W009" for x in sdt.read(run/"validation.json")))
 def test_explicit_stillness_and_invalid_action(self):
    beat=self.e["scenes"][0]["shots"][0]["beats"][0]
    beat["action"]="Holds still and listens"
    self.assertFalse(any(x["code"]=="W009" for x in sdt.inspect(self.root,self.e,"manual")[0]))
    for value in (0,False,[],{"pose":"sitting"}):
        beat["action"]=value
        for model in ("manual","muse-video-2"):
            with self.subTest(value=value,model=model):
                issues,_=sdt.inspect(self.root,self.e,model)
                self.assertTrue(any(x["code"]=="E010" and x["severity"]=="ERROR" and x["path"].endswith(".action") for x in issues))
class ArchitectureSeparationTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name)
    sdt.init(self.root,True); self.path=self.root/"episodes/demo/episode.json"; self.e=sdt.read(self.path)
    self.s=self.e["scenes"][0]; self.s["direction"]={"medium":"live_action"}
    self.actor=self.s["dialogue"][0]["speaker"]
    self.loc=next(k for k,v in self.s["assets"].items() if sdt.resolve_asset(self.root,v)["type"]=="location")
 def tearDown(self): self.tmp.cleanup()
 def inspect(self,model): return sdt.inspect(self.root,self.e,model)
 def codes(self,model): return {x["code"] for x in self.inspect(model)[0] if x["severity"]=="ERROR"}
 def cli(self,model,cmd="compile"):
    sdt.write(self.path,self.e)
    return subprocess.run([sys.executable,sdt.__file__,cmd,str(self.root),str(self.path),"--model",model],capture_output=True,text=True)
 def asset(self,alias):
    a=sdt.resolve_asset(self.root,self.s["assets"][alias]); p=self.root/sdt.ASSET_DIRS[a["type"]]/(self.s["assets"][alias]+".json")
    if not p.exists(): p=self.root/"assets"/(self.s["assets"][alias]+".json")
    return p,a
 def set_attr(self,alias,key,val):
    p,a=self.asset(alias); a["attributes"][key]=val; sdt.write(p,a)
 def test_anime_routed_not_silently_ignored(self):
    for direction,anime in (({"medium":"anime"},None),({"medium":"live_action"},{"motion_style":"Held poses"}),({},{"fps":24})):
        self.s["direction"]=direction
        if anime is None: self.s.pop("anime",None)
        else: self.s["anime"]=anime
        for model in sdt.storyboard.MODELS:
            self.assertIn("E012",self.codes(model))
            for cmd in ("check","compile"):
                result=self.cli(model,cmd); self.assertEqual(result.returncode,2); self.assertIn("SDT Anime Engine",result.stdout)
    self.assertEqual(list((self.root/"runs").iterdir()),[])
 def test_stale_anime_metadata_is_not_rendered(self):
    self.set_attr(self.actor,"performance",{"voice_register":"PRIVATE-VOICE-INFO"})
    self.set_attr(self.loc,"stage_layout","OLD-STAGE-LAYOUT")
    for model in sdt.storyboard.MODELS:
        self.assertFalse(self.codes(model))
        issues,packs=self.inspect(model); prompt=sdt.prompt(packs[0],model)
        self.assertTrue(any(i["code"]=="W010" for i in issues))
        self.assertNotIn("PRIVATE-VOICE-INFO",prompt); self.assertNotIn("OLD-STAGE-LAYOUT",prompt)
        self.assertNotIn("anime",sdt.storyboard.board(packs[0],model))
 def test_old_anime_only_fields_rejected(self):
    for key,value in (("stage_layout","Door left"),("timeline_start_ms",1000)):
        if key=="stage_layout": self.s["direction"][key]=value
        else: self.s[key]=value
        self.assertIn("E012",self.codes("manual"))
        self.s.pop(key,None); self.s["direction"].pop(key,None)
 def test_anime_assets_rejected_even_without_direction(self):
    self.s.pop("direction")
    self.set_attr(self.actor,"anime_design",{"linework":"Ink"})
    self.assertIn("E012",self.codes("manual"))
 def test_model_and_cast_sheet_routed_storyboard_stays(self):
    p,a=self.asset(self.actor); img=self.root/"assets/media/characters/fixture.png"; img.write_bytes(image_fixture("PNG"))
    for role in ("model_sheet","cast_sheet","model_front","storyboard"):
        a["references"]=[{"id":"r","role":role,"file":str(img.relative_to(self.root)),"sha256":sdt.sha(img)}]
        sdt.write(p,a); self.s["references"]=[{"asset":self.actor,"id":"r"}]
        if role=="storyboard":
            self.assertFalse(self.codes("manual"))
            self.assertIn("shot order and staging",sdt.prompt(self.inspect("manual")[1][0]))
        else:
            self.assertIn("E009",self.codes("manual")); self.assertIn("SDT Anime Engine",self.cli("manual","check").stdout)
 def test_live_outputs_all_profiles(self):
    self.s["shots"][0]["beats"][0]["performance"]={"delivery":"Quietly","gaze":"To the right"}
    self.s["dialogue"][0]["text"]="「待って」"
    for model in sdt.storyboard.MODELS:
        self.assertEqual(self.cli(model).returncode,0)
        pack=self.inspect(model)[1][0]; prompt=sdt.prompt(pack,model)
        self.assertIn("Quietly",prompt); self.assertIn("「待って」",prompt)
    self.assertFalse(list((self.root/"runs").rglob("dialogue_guide.*")))
    self.assertEqual(len(list((self.root/"runs").rglob("storyboard.json"))),len(sdt.storyboard.MODELS))
 def test_higgsfield_legacy_alias_no_anime_limits(self):
    self.s["resolution"]="720p"
    self.assertFalse(self.codes("higgsfield"))
    self.assertTrue(any("legacy manual alias" in i["detail"] for i in self.inspect("higgsfield")[0]))
    self.assertEqual(sdt.prompt(self.inspect("higgsfield")[1][0],"higgsfield"),sdt.prompt(self.inspect("manual")[1][0],"manual"))
 def test_anime_later_scene_does_not_write_partial_run(self):
    b=copy.deepcopy(self.s); b["id"]="s02"; b["state_in"]=copy.deepcopy(self.s.get("state_out",{})); b["direction"]={"medium":"anime"}
    self.e["scenes"].append(b)
    self.assertEqual(self.cli("seedance-2.5").returncode,2)
    self.assertEqual(list((self.root/"runs").iterdir()),[])

class RemovedModelTests(unittest.TestCase):
 def test_retired_model_is_rejected_without_output(self):
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d); sdt.init(root,True)
        episode="episodes/demo/episode.json"; plan=sdt.read(root/episode)
        self.assertEqual(sdt.storyboard.MODELS,("manual","higgsfield","seedance-2.5","muse-video-2"))
        issues,packs=sdt.inspect(root,plan,"seedance-2.0")
        self.assertTrue(any(i["severity"]=="ERROR" and i["path"]=="model" for i in issues))
        self.assertEqual(packs,[])
        pack=sdt.inspect(root,plan,"manual")[1][0]
        for f in (sdt.prompt,sdt.storyboard.board,sdt.storyboard.render):
            with self.assertRaises(ValueError): f(pack,"seedance-2.0")
        for cmd in ("check","compile"):
            proc=subprocess.run([sys.executable,sdt.__file__,cmd,str(root),episode,"--model","seedance-2.0"],capture_output=True,text=True)
            self.assertEqual(proc.returncode,2)
            self.assertIn("invalid choice",proc.stderr)
        self.assertEqual(list((root/"runs").iterdir()),[])

class StandaloneTests(unittest.TestCase):
 def test_isolated_install_all_commands_and_profiles(self):
    import ast, json, os, shutil
    source=pathlib.Path(sdt.__file__).resolve().parents[1]
    local_modules={"sdt","storyboard","image_reference"}
    with tempfile.TemporaryDirectory(prefix="sdt-standalone-") as d:
        root=pathlib.Path(d); engine=root/"engine"; scripts=engine/"scripts"; scripts.mkdir(parents=True)
        for mod in local_modules:
            src=source/"scripts"/(mod+".py")
            shutil.copy2(src,scripts/src.name)
            # Catch accidental imports of another engine or third-party packages.
            for node in ast.walk(ast.parse(src.read_text())):
                if isinstance(node,ast.Import): names=[a.name.split(".")[0] for a in node.names]
                elif isinstance(node,ast.ImportFrom): names=[(node.module or "").split(".")[0]]
                else: continue
                self.assertTrue(set(names)<=sys.stdlib_module_names|local_modules,(src,names))
        shutil.copytree(source/"assets/demo",engine/"assets/demo")
        home=root/"empty-home"; home.mkdir()
        env={k:v for k,v in os.environ.items() if not k.startswith("PYTHON")}
        env.update(HOME=str(home),PYTHONNOUSERSITE="1")
        def run(*args, expected=0):
            p=subprocess.run([sys.executable,"-E","-s","-S",str(scripts/"sdt.py"),*map(str,args)],cwd=root,env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(p.returncode,expected,p.stdout+p.stderr)
            return p.stdout
        self.assertIn(sdt.VERSION,run("--version"))
        workspace=root/"workspace"; project=workspace/"projects"/"test"
        run("new-project",workspace,"test","--title","Standalone")
        self.assertIn("test",run("list-projects",workspace))
        run("new-episode",project,"ep02")
        run("init",project,"--demo")
        episode="episodes/demo/episode.json"
        for model in sdt.storyboard.MODELS:
            with self.subTest(model=model):
                run("check",project,episode,"--model",model)
                output=run("compile",project,episode,"--model",model)
                pack=pathlib.Path(output.split("Compiled: ")[-1].strip())
                self.assertEqual({f.name for f in pack.iterdir()},{"prompt.txt","storyboard.json","references.json","request.json","validation.json"})
                request=json.loads((pack/"request.json").read_text())
                self.assertEqual(request["compiler_version"],sdt.VERSION)
                self.assertEqual(request["model"],model)
        scene_file=project/episode
        original=json.loads(scene_file.read_text())
        original["scenes"][0]["direction"]={"medium":"anime"}
        scene_file.write_text(json.dumps(original))
        out=run("check",project,episode,expected=2)
        self.assertIn("E012",out)

if __name__=="__main__": unittest.main()
