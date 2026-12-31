import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fluid_25d as fl
from PIL import Image


class FluidTest(unittest.TestCase):
    def test_presets(self):
        self.assertEqual(fl.validate_fluid({"fluid_preset": "cinema"})["fps"], 24)
        self.assertEqual(fl.validate_fluid({})["fps"], 30)
        self.assertEqual(fl.validate_fluid({"fluid_preset": "fluido60"})["fps"], 60)
        self.assertEqual(fl.validate_fluid(
            {"fluid_preset": "interpolato60"})["interpolation"], "ottica60")
        with self.assertRaises(ValueError):
            fl.validate_fluid({"fluid_preset": "turbo"})

    def test_fps_snap_and_clamps(self):
        self.assertEqual(fl.validate_fluid({"fps": 59})["fps"], 60)
        self.assertEqual(fl.validate_fluid({"blur_samples": 99})["blur_samples"], 6)
        self.assertEqual(fl.validate_fluid({"temporal_aa": 0.9})["temporal_aa"], 0.45)
        with self.assertRaises(ValueError):
            fl.validate_fluid({"interpolation": "magica"})

    def test_shutter_times(self):
        ts = fl.shutter_times(1.0, 30, 3, 180)
        self.assertEqual(len(ts), 3)
        self.assertAlmostEqual(ts[1], 1.0)
        self.assertAlmostEqual(ts[2] - ts[0], 0.5 / 30)
        self.assertEqual(fl.shutter_times(1.0, 30, 1), [1.0])

    def test_accumulate_and_taa(self):
        a = Image.new("RGB", (8, 8), (0, 0, 0))
        b = Image.new("RGB", (8, 8), (200, 100, 50))
        mid = fl.accumulate([a, b])
        self.assertEqual(mid.getpixel((0, 0)), (100, 50, 25))
        out, prev = fl.temporal_aa(b, None, 0.2)
        out2, _ = fl.temporal_aa(a, prev, 0.25)
        self.assertEqual(out2.getpixel((0, 0)), (50, 25, 12))

    def test_easing_and_camera(self):
        self.assertEqual(fl.smootherstep(0), 0)
        self.assertEqual(fl.smootherstep(1), 1)
        self.assertAlmostEqual(fl.smootherstep(0.5), 0.5)
        cam = fl.DampedCamera()
        pos = None
        for _ in range(240):  # 8s a 30fps verso il target
            pos = cam.step((100.0, 50.0, 1.2), 1 / 30)
        self.assertAlmostEqual(pos[0], 100.0, places=1)
        cam2 = fl.DampedCamera()
        xs = [cam2.step((100.0, 0.0, 1.0), 1 / 30)[0] for _ in range(60)]
        self.assertTrue(all(x <= 100.0 + 1e-6 for x in xs))  # niente overshoot

    def test_engine_defaults_fluid(self):
        import autonomous_25d as eng
        p = eng.validate({"mode": "arena"})
        self.assertEqual((p["fps"], p["fluid_preset"]), (30, "fluido"))
        self.assertEqual(eng.validate(
            {"mode": "arena", "fluid_preset": "fluido60"})["fps"], 60)
        self.assertEqual(eng.validate(
            {"mode": "arena", "fluid_preset": "cinema"})["fps"], 24)


if __name__ == "__main__":
    unittest.main()
