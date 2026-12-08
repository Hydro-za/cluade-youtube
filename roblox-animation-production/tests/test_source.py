"""Static tests that run without Blender installed."""
import ast,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class PipelineSourceTests(unittest.TestCase):
    def test_all_python_files_parse(self):
        files=list(ROOT.rglob("*.py")); self.assertGreaterEqual(len(files),8)
        for path in files:
            with self.subTest(path=str(path)): ast.parse(path.read_text(encoding="utf-8"),filename=str(path))
    def test_demo_story_has_valid_shots(self):
        data=json.loads((ROOT/"examples/demo_story.json").read_text(encoding="utf-8"))
        self.assertTrue(data.get("title")); self.assertGreater(len(data.get("shots",[])),0)
        ids=[s.get("shot_id") for s in data["shots"]]; self.assertEqual(len(ids),len(set(ids)))
        for shot in data["shots"]:
            self.assertGreater(float(shot["duration_seconds"]),0); self.assertTrue(shot.get("action"))
    def test_asset_pipeline_files_exist(self):
        for rel in ("blender/asset_studio/generate_asset_pack.py","blender/asset_studio/rig_characters.py","blender/asset_studio/rig_action_library.py","blender/asset_studio/run_asset_pipeline.py","tools/generate_audio.py"):
            self.assertTrue((ROOT/rel).is_file(),rel)
if __name__=="__main__": unittest.main()
