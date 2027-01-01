import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
import pattern_layout_25d as pl
import spring_sim_25d as spring
import cast3d_toon_25d as c3
import orbit_ep11_calamite as ep11
from PIL import Image


class TestPatternSeason2(unittest.TestCase):
    def test_catalog_grew(self):
        stats = pl.stats()
        self.assertGreater(stats["total"], 36000)  # Ep.10: 21960
        self.assertGreaterEqual(stats["themes"], 16)  # +citta arena
        self.assertGreaterEqual(stats["motifs"], 48)
        cat = pl.get_catalog()
        self.assertEqual(len({c["id"] for c in cat}), len(cat))

    def test_new_motifs_draw(self):
        for motif in ["magnet", "umbrella", "elevator", "popsicle", "drum",
                      "balloon", "clock", "shoe", "remote", "spoon", "key",
                      "gear"]:
            spr = pl.draw_motif(motif, 140, "calamite", seed=1)
            self.assertIsNotNone(spr.split()[3].getbbox(), motif)

    def test_retrieve_first_season2(self):
        self.assertIn("calamite", pl.search("calamite magnet ground")[0]["id"])
        self.assertTrue(pl.search("layout calamite magnet-stick ecu"))


class TestSpringAndCast3D(unittest.TestCase):
    def test_spring_qa(self):
        self.assertTrue(spring.qa()["ok"])

    def test_spring_follow_through(self):
        chain = spring.SpringChain((0, 0), n=7, seg=18)
        for i in range(30):
            chain.step((i * 9, 0), wind=-300)
        # la punta resta indietro rispetto all'ancora (inerzia)
        self.assertLess(chain.pts[-1][0], chain.pts[0][0] + 20)

    def test_cast3d_registry(self):
        self.assertEqual(c3.CAST3D, ["astronauta", "criceto", "alieno",
                                     "robotino", "aion", "carota"])
        self.assertEqual(c3.POSES3D, ["wave", "run", "wow", "dance"])
        # sprite possono mancare in CI: fallback painted deve reggere
        spr = ep11.sprite("criceto", "wave", 300)
        self.assertIsNotNone(spr.split()[3].getbbox())


class TestEp11AndBible(unittest.TestCase):
    def test_frame_size_and_beats(self):
        for t in (1.0, 7.4, 13.8, 15.8):
            img = ep11.render_frame(t)
            self.assertEqual(img.size, (720, 1280), t)

    def test_season2_bible(self):
        path = os.path.join(os.path.dirname(__file__), "..", "studio",
                            "orbit_bible.json")
        bible = json.load(open(path))
        self.assertEqual(len(bible["planets_season2"]), 10)
        self.assertEqual(bible["planets_season2"][0]["id"], "calamite")
        self.assertEqual(bible["planets_season2"][0]["status"], "done")

    def test_manifest_grew(self):
        path = os.path.join(os.path.dirname(__file__), "..", "studio",
                            "asset_library", "manifest.json")
        manifest = json.load(open(path))
        self.assertGreaterEqual(len(manifest["assets"]), 532)
        ids = [a["id"] for a in manifest["assets"]]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
