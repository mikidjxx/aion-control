import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import art_direction_25d as art

class TestArtDirection(unittest.TestCase):
    def test_cast_bible_complete(self):
        self.assertEqual(len(art.CAST), 7)
        for name in art.CAST:
            self.assertIn(name, art.ANATOMY)
            for view in art.VIEWS:
                img = art.draw_character(name, "felice", "idle", view, (180, 230))
                self.assertEqual(img.size, (180, 230))
                self.assertGreater(img.getchannel("A").getextrema()[1], 200)
    def test_expressions_poses_differ(self):
        base = art.draw_character("criceto", "felice", "idle", "front", (180, 230)).tobytes()
        for expr in art.EXPRESSIONS[1:]:
            self.assertNotEqual(base, art.draw_character("criceto", expr, "idle", "front", (180, 230)).tobytes())
        for pose in art.POSES[1:]:
            self.assertNotEqual(base, art.draw_character("criceto", "felice", pose, "front", (180, 230)).tobytes())
    def test_records_retrieve_first(self):
        recs = art.art_records()
        self.assertGreaterEqual(len(recs), 130)
        self.assertEqual(len({r["id"] for r in recs}), len(recs))
        hits = art.search("criceto espressione wow")
        self.assertTrue(any("criceto" in r["id"] for r in hits))
    def test_environment_and_palettes(self):
        img = art.environment((360, 640))
        self.assertEqual(img.size, (360, 640))
        self.assertEqual(len(art.PALETTES), 4)
        self.assertEqual(len(art.MATERIALS), 6)
    def test_proof_frame(self):
        fr = art.proof_frame(4.6)
        self.assertEqual(fr.size, (720, 1280))

if __name__ == "__main__":
    unittest.main()
