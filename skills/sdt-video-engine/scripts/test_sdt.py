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
if __name__=="__main__": unittest.main()
