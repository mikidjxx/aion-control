import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
import painted_cast_25d as cast
import interp_upscale_25d as iu
import orbit_ep8_eco as ep8

class TestEp8(unittest.TestCase):
    def test_native_720_60fps(self):
        self.assertEqual((ep8.W, ep8.H, ep8.FPS), (720, 1280, 60))

    def test_cast_complete_painted(self):
        self.assertEqual(set(cast.CAST), {"astronauta", "criceto", "alieno",
                                          "robotino", "aion", "carota"})
        for name, fn in cast.CAST.items():
            for expr in range(4):
                sp = fn(3, expr, 0)
                self.assertEqual(sp.mode, "RGBA", name)
                bbox = sp.split()[3].getbbox()
                self.assertGreater(bbox[3] - bbox[1], 150, name)

    def test_echo_strength_curve(self):
        self.assertEqual(ep8.echo_strength(6.0), 1.0)
        self.assertLess(ep8.echo_strength(19.5), 0.05)
        self.assertGreater(len(ep8.ECHO_HUES), 4)

    def test_two_protagonists_in_frame(self):
        for t in (0.9, 3.4, 6.4, 9.8, 12.6, 15.4, 18.2):
            ax, ay, *_ = ep8.hero_pose(t)
            hx, hy, *_ = ep8.ham_pose(t)
            for x, y in [(ax, ay), (hx, hy)]:
                self.assertTrue(-80 < x < ep8.W + 80 and -80 < y < ep8.H + 80)

    def test_godot_env_project(self):
        root = os.path.join(os.path.dirname(__file__), "..", "studio", "godot_echo_env")
        for f in ("project.godot", "main.gd", "main.tscn"):
            self.assertTrue(os.path.exists(os.path.join(root, f)), f)
        gd = open(os.path.join(root, "main.gd"), encoding="utf-8").read()
        for token in ("TorusMesh", "PrismMesh", "fog_enabled", "shadow_enabled"):
            self.assertIn(token, gd)

    def test_interp_upscale_honest_status(self):
        st = iu.status()
        self.assertIn("minterpolate", st["interp_equivalente"])
        self.assertIn("lanczos", st["upscale_equivalente"])
        if not st["torch"]:
            self.assertIn("bloccato", st["rife_realesrgan"])

    def test_bible_ep8_done_and_library_grew(self):
        root = os.path.join(os.path.dirname(__file__), "..", "studio")
        bible = json.load(open(os.path.join(root, "orbit_bible.json"), encoding="utf-8"))
        planet = next(p for p in bible["planets"] if p["ep"] == 8)
        self.assertEqual(planet["status"], "done")
        self.assertIn("echoes back", planet["hook_en"])
        manifest = json.load(open(os.path.join(root, "asset_library", "manifest.json"),
                                  encoding="utf-8"))
        ids = {a["id"] for a in manifest["assets"]}
        for aid in ("env/canyon-eco-godot", "char/alieno-dipinto",
                    "char/robotino-dipinto", "char/aion-dipinto",
                    "char/carota-dipinta", "gag-beat/eco-visiva-cascata",
                    "fx/interp-upscale-selettivo"):
            self.assertIn(aid, ids)
        self.assertGreaterEqual(len(ids), 506)

if __name__ == "__main__":
    unittest.main()
