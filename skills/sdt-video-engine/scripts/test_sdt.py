import copy, pathlib, tempfile, unittest, subprocess, sys
import sdt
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
    for model in ("seedance-2.0","seedance-2.5","muse-video-2"):
        self.assertFalse(self.errors(model))
        pack=self.inspect(model)[1][0]
        prompt=sdt.prompt(pack,model)
        self.assertIn("One continuous shot, no cuts.",prompt)
        self.assertIn("Then we look brilliant.",prompt)
        self.assertEqual("Shot 1 (0–15s)" in prompt, model=="muse-video-2")
        self.assertEqual(sdt.storyboard.board(pack,model)["shots"][0]["end_ms"],15000)
    self.assertIn("FORMAT:",sdt.prompt(self.inspect("manual")[1][0]))
 def test_anime_and_physical_acting(self):
    self.scene["direction"]={"medium":"anime","timing":"ordered","lighting":"Warm lamp from the left"}
    self.scene["anime"]={"art_style":"Hand-drawn ink","motion_style":"Limited animation with held poses"}
    b=self.scene["shots"][0]["beats"][0]; b["performance"]={"gaze":"toward window","expression":"eyes widen"}
    self.scene["dialogue"][0]["text"]="「星かな？」"
    self.assertFalse(self.errors())
    prompt=sdt.prompt(self.inspect()[1][0],"muse-video-2")
    for t in ("anime scene","Hand-drawn ink","Limited animation","eyes widen","「星かな？」"):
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
    self.scene["direction"]={"medium":"anime","timing":"unknown","bad":"text"}
    self.assertIn("E012",self.errors())
 def test_model_limits(self):
    self.scene["resolution"]="1080p"
    self.assertIn("E007",self.errors())
    self.assertNotIn("E007",self.errors("seedance-2.5"))
 def test_reference_labels_and_lock(self):
    p=self.root/"assets/characters/pilot@1.json"; a=sdt.read(p)
    img=self.root/"assets/media/characters/test.png"; img.write_bytes(b"fictional fixture, not visually verified")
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
if __name__=="__main__": unittest.main()
