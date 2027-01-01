import unittest
from PIL import Image
import cygames_anime_25d as c

class TestCygames(unittest.TestCase):
    def setUp(self):
        self.img = Image.new("RGB", (360, 640), (180, 160, 140))
    def test_lighting_plan(self):
        p = c.lighting_director("dusk-drama")
        self.assertIn("concept-art", p.describe_it())
    def test_shadow_mask(self):
        out, mask = c.shadow_mask_painter(self.img, c.lighting_director())
        self.assertEqual(out.size, self.img.size)
        self.assertGreater(max(mask.getdata()), 50)
    def test_perspective_cheat_keeps_frame(self):
        for cam in ("heroic-low", "tele-compress", "wide-dynamic"):
            self.assertEqual(c.perspective_cheat(self.img, cam).size, self.img.size)
    def test_adaptation_review(self):
        good = c.adaptation_review({"silhouette": 90, "views": 3, "detail_density": 0.5,
                                    "colour_separation": 85, "hands_face": 80})
        bad = c.adaptation_review({"silhouette": 30, "views": 1, "detail_density": 0.95,
                                   "colour_separation": 30, "hands_face": 30})
        self.assertGreater(good["score"], bad["score"])
        self.assertIn("PROMOSSO", good["verdict_it"])
    def test_mocap_cleanup_holds_and_exaggerates(self):
        frames = [(float(i), float(i * 2)) for i in range(8)]
        out = c.mocap_anime_cleanup(frames, hold_every=2, exaggerate=1.2)
        self.assertEqual(len(out), 8)
        self.assertEqual(out[0], out[1])  # held pose on twos
    def test_direct_shot_and_restyle(self):
        after, mask, plan = c.direct_shot(self.img)
        self.assertEqual(after.size, self.img.size)
        self.assertEqual(c.photogrammetry_restyle(self.img).size, self.img.size)
        self.assertNotEqual(list(c.flatten_before(self.img).getdata())[:10],
                            list(after.getdata())[:10])

if __name__ == "__main__":
    unittest.main()
