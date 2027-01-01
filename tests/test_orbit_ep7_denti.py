import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
import quality_finish_25d as qf
import orbit_ep7_denti as ep7

class TestEp7(unittest.TestCase):
    def test_native_720_60fps(self):
        self.assertEqual((ep7.W, ep7.H, ep7.FPS), (720, 1280, 60))

    def test_chomps_on_beat_and_scroll(self):
        self.assertGreaterEqual(len(ep7.CHOMPS), 5)
        self.assertGreater(ep7.chomp_offset(ep7.CHOMPS[0]), ep7.chomp_offset(ep7.CHOMPS[0] - 1.0) + 60)
        self.assertGreater(ep7.scroll_at(12.0), ep7.scroll_at(6.0))
        self.assertGreater(ep7.scroll_speed(10.0), 700)  # surf veloce

    def test_two_protagonists_in_frame(self):
        for t in (0.9, 3.4, 7.4, 10.6, 14.0, 17.4, 19.5):
            ax, ay, *_ = ep7.hero_pose(t)
            hx, hy, _ = ep7.ham_pose(t)
            for x, y in [(ax, ay), (hx, hy)]:
                self.assertTrue(-60 < x < ep7.W + 60 and -60 < y < ep7.H + 60)

    def test_painted_sprites_supersampled(self):
        astro = ep7.astronaut_sprite(0, 2, 0)
        ham = ep7.hamster_sprite(0, 0, 0)
        self.assertEqual(astro.size, (390, 390))
        self.assertEqual(ham.size, (306, 306))
        # personaggio riempie lo sprite (niente pupazzo minuscolo)
        bbox = astro.split()[3].getbbox()
        self.assertGreater(bbox[3] - bbox[1], 200)
        self.assertIs(ep7.astronaut_sprite(0, 2, 0), astro)  # cache

    def test_materials_defined(self):
        tooth = qf.enamel_tooth(200, 260, seed=3)
        gum = qf.gum_plate(400, 200, seed=3)
        self.assertEqual(tooth.mode, "RGBA")
        self.assertEqual(gum.mode, "RGBA")
        self.assertIsNotNone(tooth.split()[3].getbbox())

    def test_frame_renders_native(self):
        img = ep7.render_frame(10.6)
        self.assertEqual(img.size, (720, 1280))

    def test_bible_ep7_done_and_library_grew(self):
        root = os.path.join(os.path.dirname(__file__), "..", "studio")
        bible = json.load(open(os.path.join(root, "orbit_bible.json"), encoding="utf-8"))
        planet = next(p for p in bible["planets"] if p["ep"] == 7)
        self.assertEqual(planet["status"], "done")
        self.assertIn("bites back", planet["hook_en"])
        manifest = json.load(open(os.path.join(root, "asset_library", "manifest.json"),
                                  encoding="utf-8"))
        ids = {a["id"] for a in manifest["assets"]}
        for aid in ("env/pianeta-denti-dipinto", "char/astronauta-dipinto-ss",
                    "char/criceto-dipinto-ss", "gag-beat/morso-mascella"):
            self.assertIn(aid, ids)
        self.assertGreaterEqual(len(ids), 492)

if __name__ == "__main__":
    unittest.main()
