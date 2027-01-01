import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
import benchmark_finish_25d as bf
import pattern_layout_25d as pl
import orbit_ep10_domanda as ep10
from PIL import Image


class TestBenchmarkFinish(unittest.TestCase):
    def test_hand_poses_articulated(self):
        for pose in bf.HAND_POSES:
            spr = bf.hand_pose(pose, 180, "criceto", phase=0.4)
            self.assertEqual(spr.mode, "RGBA", pose)
            self.assertIsNotNone(spr.split()[3].getbbox(), pose)
        # esitazione cambia col phase (tremolio/dita)
        a = bf.hand_pose("hesitate", 180, "criceto", phase=0.1)
        b = bf.hand_pose("hesitate", 180, "criceto", phase=0.6)
        self.assertNotEqual(a.tobytes(), b.tobytes())

    def test_materials_defined_and_distinct(self):
        tex = {m: bf.material_texture(m, 240, 160, seed=2)
               for m in bf.MATERIALS}
        for m, img in tex.items():
            self.assertEqual(img.size, (240, 160), m)
        self.assertNotEqual(tex["stone"].tobytes(), tex["sand"].tobytes())
        self.assertNotEqual(tex["fabric"].tobytes(), tex["metal"].tobytes())

    def test_portal_rack_pushin(self):
        self.assertIsNotNone(bf.portal_vortex(240, 0.5).split()[3].getbbox())
        base = Image.new("RGBA", (360, 640), (80, 50, 150, 255))
        self.assertEqual(bf.rack_focus(base).size, (360, 640))
        self.assertEqual(bf.held_push_in(base, 0.5).size, (360, 640))
        self.assertTrue(bf.qa()["ok"])


class TestPatternExpansion(unittest.TestCase):
    def test_catalog_grew(self):
        stats = pl.stats()
        self.assertGreater(stats["total"], 20000)  # Ep.9: 14880, Ep.11: 38256
        self.assertGreaterEqual(stats["themes"], 12)
        self.assertGreaterEqual(stats["motifs"], 36)
        cat = pl.get_catalog()
        self.assertEqual(len({c["id"] for c in cat}), len(cat))

    def test_new_motifs_parts_draw(self):
        for motif in ["question", "stone-block", "pedestal", "button",
                      "portal-ring", "banner", "dune", "obelisk"]:
            spr = pl.draw_motif(motif, 160, "domanda", seed=1)
            self.assertIsNotNone(spr.split()[3].getbbox(), motif)
        for part in ["mano-esita", "mano-preme", "mano-pollice",
                     "sopracciglio"]:
            spr = pl.draw_part(part, 160, seed=1)
            self.assertIsNotNone(spr.split()[3].getbbox(), part)

    def test_retrieve_first_new(self):
        self.assertIn("domanda", pl.search("domanda question ground")[0]["id"])
        self.assertTrue(pl.search("criceto mano-esita"))
        self.assertTrue(pl.search("layout domanda hesitation-ecu ecu"))


class TestEp10(unittest.TestCase):
    def test_native_720_60fps(self):
        self.assertEqual((ep10.W, ep10.H, ep10.FPS), (720, 1280, 60))
        self.assertEqual(ep10.DUR, 20.0)

    def test_hamster_prominent_and_hesitation(self):
        for t in [3.0, 6.0, 9.0, 12.6, 15.6]:
            _hx, _hy, _hr, _he, hs, _hc = ep10.hero_pose(t)
            _mx, _my, _mr, _me, ms, _mc = ep10.ham_pose(t)
            self.assertGreater(ms, hs, t)
        # esitazione: criceto quasi fermo prima del pulsante
        x1 = ep10.ham_pose(12.0)[0]
        x2 = ep10.ham_pose(13.5)[0]
        self.assertLess(abs(x2 - x1), 30)

    def test_frames_render(self):
        for t in [0.9, 6.4, 12.6, 15.6, 19.5]:
            img = ep10.render_frame(t)
            self.assertEqual(img.size, (720, 1280), t)

    def test_bible_ep10_done(self):
        path = os.path.join(os.path.dirname(__file__), "..", "studio",
                            "orbit_bible.json")
        bible = json.load(open(path, encoding="utf-8"))
        ep = [p for p in bible["planets"] if p["ep"] == 10][0]
        self.assertEqual(ep["status"], "done")


if __name__ == "__main__":
    unittest.main()
