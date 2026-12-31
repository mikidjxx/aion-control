"""Prove del motore 2.5D autonomo: nessuna rete, nessuna chiave."""
import random
import unittest

import autonomous_25d as engine


class Autonomous25dTest(unittest.TestCase):
    def test_params_are_bounded(self):
        p = engine.validate({"duration": 999, "fog": 5, "sparks": 9999, "width": 721})
        self.assertEqual(p["duration"], 60)
        self.assertEqual(p["fog"], 1)
        self.assertEqual(p["sparks"], 300)
        self.assertEqual(p["width"] % 2, 0)
        with self.assertRaises(ValueError):
            engine.validate({"mood": "spazio"})

    def test_scene_spec_has_no_external_services(self):
        spec = engine.scene_spec({"lines": ["Uno", "Due"], "duration": 8})
        self.assertEqual(spec["external_services"], [])
        self.assertEqual([s["action"] for s in spec["scenes"]], ["saluta", "presenta"])
        self.assertEqual(spec["scenes"][-1]["until"], 8)

    def test_frame_renders_cartoon_aion(self):
        p = engine.validate({"width": 360, "height": 640, "duration": 6})
        img = engine.frame(p, engine.scene_spec(p), 1.0, random.Random(7))
        self.assertEqual(img.size, (360, 640))
        colours = img.getcolors(maxcolors=100000)
        self.assertGreater(len(colours), 40)  # scena ricca, non uno sfondo vuoto

    def test_info_declares_no_keys(self):
        info = engine.info()
        self.assertEqual(info["keys"], [])
        self.assertEqual(info["external_services"], [])


if __name__ == "__main__":
    unittest.main()
