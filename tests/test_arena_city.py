"""Test integrazione Arena City: benchmark tratti, cast originale, pattern
citta', cockpit reveal, interpolazione pose. Niente IP copiata."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
import arena_city_25d as ac
import pattern_layout_25d as pl


class TestArenaCity(unittest.TestCase):
    def test_qa(self):
        self.assertTrue(ac.qa()["ok"])

    def test_monster_poses(self):
        for pose in ("charge", "roar", "swing", "hit", "dizzy", "sit", "wave"):
            spr = ac.draw_monster(pose, 0.4)
            self.assertIsNotNone(spr.split()[3].getbbox(), pose)

    def test_robot_poses_and_chest(self):
        for pose in ("land", "stance", "dodge", "punch", "hero", "wave"):
            spr = ac.draw_robot(pose, 0.4)
            self.assertIsNotNone(spr.split()[3].getbbox(), pose)
        opened = ac.draw_robot("hero", 0.4, chest_open=1.0)
        closed = ac.draw_robot("hero", 0.4, chest_open=0.0)
        self.assertNotEqual(opened.tobytes(), closed.tobytes())

    def test_hamster_pilot_variants(self):
        for kw in (dict(), dict(wink=True), dict(sunglasses=True)):
            spr = ac.draw_hamster_pilot(220, **kw)
            self.assertIsNotNone(spr.split()[3].getbbox())

    def test_cockpit_scene(self):
        img = ac.cockpit_scene(t=1.0, sunglasses=True)
        self.assertEqual(img.size, (720, 1280))

    def test_morph_pose(self):
        a = ac.draw_monster("charge", 0.2)
        b = ac.draw_monster("roar", 0.2)
        mid = ac.morph_pose(a, b, 0.5)
        self.assertIsNotNone(mid.split()[3].getbbox())
        self.assertIs(ac.morph_pose(a, b, 0.0), a)
        self.assertIs(ac.morph_pose(a, b, 1.0), b)

    def test_city_patterns(self):
        self.assertIn("citta", pl.THEMES)
        for motif in ("tower", "dome", "candy-tree", "plaza-ring", "cockpit",
                      "screen", "lever", "robot-fist", "horn", "dizzy-stars",
                      "energy-orb", "crack"):
            self.assertIn(motif, pl.MOTIFS)
            spr = pl.draw_motif(motif, 200, "citta", seed=1, frame=2)
            self.assertIsNotNone(spr.split()[3].getbbox(), motif)

    def test_catalog_grew_and_search(self):
        stats = pl.stats()
        self.assertGreater(stats["total"], 38256)
        hits = pl.search("citta tower cockpit arena-fight", limit=8)
        self.assertTrue(hits)

    def test_vfx(self):
        self.assertIsNotNone(ac.dust_puff(300, 0.5).split()[3].getbbox())
        self.assertIsNotNone(ac.energy_beam(420, 180, 0.8).split()[3].getbbox())

    def test_godot_city_project(self):
        base = os.path.join(os.path.dirname(__file__), "..", "studio",
                            "godot_arena_city")
        for name in ("project.godot", "main.tscn", "main.gd"):
            self.assertTrue(os.path.exists(os.path.join(base, name)), name)


if __name__ == "__main__":
    unittest.main()


class TestArenaRemake(unittest.TestCase):
    def test_remake_patterns(self):
        self.assertIn("citta-alba", pl.THEMES)
        for motif in ("bridge", "waterfall", "vehicle-ring", "fur-shell",
                      "reflection", "sunglasses", "chest-core", "claw"):
            self.assertIn(motif, pl.MOTIFS)
            spr = pl.draw_motif(motif, 200, "citta-alba", seed=1, frame=2)
            self.assertIsNotNone(spr.split()[3].getbbox(), motif)
        self.assertGreater(pl.stats()["total"], 49722)
        self.assertTrue(pl.search("citta-alba bridge reflection fur-shell"))

    def test_rig_loader_fallback_and_fur(self):
        import arena_sample as sample
        spr = sample.monster("charge", 0.4)
        self.assertIsNotNone(spr.split()[3].getbbox())
        rob = sample.robot("hero", 0.4, chest_open=1.0)
        self.assertIsNotNone(rob.split()[3].getbbox())
        fur = sample.fur_shell(spr)
        self.assertGreater(fur.size[0], spr.size[0])

    def test_rig_blender_script(self):
        base = os.path.join(os.path.dirname(__file__), "..", "studio")
        self.assertTrue(os.path.exists(
            os.path.join(base, "arena_rig_blender.py")))
